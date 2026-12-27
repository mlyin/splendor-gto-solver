//! Pure-Rust inference engine for trained PyTorch Splendor Policy + 4p Value + Regret networks.
//! Zero external dependencies; loads JSON weight snapshots exported by `training/export_weights.py`.

use crate::eval::{encode_features, FEATURE_DIM};
use crate::json::Json;
use crate::state::GameState;
use crate::types::{Action, NUM_PLAYERS, POLICY_SIZE};
use std::fs;
use std::path::Path;

#[derive(Clone, Debug)]
pub struct LinearLayer {
    pub in_dim: usize,
    pub out_dim: usize,
    /// Row-major weights [out_dim * in_dim]
    pub weight: Vec<f32>,
    pub bias: Vec<f32>,
}

impl LinearLayer {
    pub fn forward(&self, input: &[f32], output: &mut [f32]) {
        debug_assert_eq!(input.len(), self.in_dim);
        debug_assert_eq!(output.len(), self.out_dim);
        for o in 0..self.out_dim {
            let row = &self.weight[o * self.in_dim..(o + 1) * self.in_dim];
            let mut acc = self.bias[o];
            for i in 0..self.in_dim {
                acc += row[i] * input[i];
            }
            output[o] = acc;
        }
    }

    fn from_json(j: &Json) -> Result<Self, String> {
        let in_dim = j
            .get("in_dim")
            .and_then(|v| v.as_usize())
            .ok_or("Missing in_dim")?;
        let out_dim = j
            .get("out_dim")
            .and_then(|v| v.as_usize())
            .ok_or("Missing out_dim")?;
        let w_arr = j
            .get("weight")
            .and_then(|v| v.as_arr())
            .ok_or("Missing weight")?;
        let b_arr = j
            .get("bias")
            .and_then(|v| v.as_arr())
            .ok_or("Missing bias")?;
        if w_arr.len() != in_dim * out_dim || b_arr.len() != out_dim {
            return Err("Layer weight/bias dimension mismatch".into());
        }
        let weight = w_arr
            .iter()
            .map(|v| v.as_f64().unwrap_or(0.0) as f32)
            .collect();
        let bias = b_arr
            .iter()
            .map(|v| v.as_f64().unwrap_or(0.0) as f32)
            .collect();
        Ok(Self {
            in_dim,
            out_dim,
            weight,
            bias,
        })
    }
}

#[derive(Clone, Debug)]
pub struct ResBlock {
    pub fc1: LinearLayer,
    pub fc2: LinearLayer,
}

impl ResBlock {
    pub fn forward_buf(&self, x: &mut [f32], h: &mut [f32], out: &mut [f32]) {
        self.fc1.forward(x, h);
        for v in h.iter_mut() {
            *v = relu(*v);
        }
        self.fc2.forward(h, out);
        for i in 0..x.len() {
            x[i] = relu(x[i] + out[i]);
        }
    }
}

#[derive(Clone, Debug)]
pub struct NeuralModel {
    pub name: String,
    pub hidden_dim: usize,
    pub input_layer: LinearLayer,
    pub blocks: Vec<ResBlock>,
    pub policy_head: LinearLayer,
    pub value_head: LinearLayer,
    pub regret_head: Option<LinearLayer>,
}

#[derive(Clone, Debug)]
pub struct NeuralEval {
    /// 4-player win probabilities in ABSOLUTE seat indices [0, 1, 2, 3]
    pub values: [f64; NUM_PLAYERS],
    /// Policy probabilities over the provided legal actions
    pub action_priors: Vec<f64>,
    /// Optional Deep CFR regret prediction over legal actions
    pub action_regrets: Option<Vec<f64>>,
}

impl NeuralModel {
    pub fn load_from_path<P: AsRef<Path>>(path: P) -> Result<Self, String> {
        let raw = fs::read_to_string(path).map_err(|e| format!("Failed to read model: {}", e))?;
        let j = Json::parse(&raw)?;
        let name = j
            .get("name")
            .and_then(|v| v.as_str())
            .unwrap_or("splendor-net")
            .to_string();
        let hidden_dim = j
            .get("hidden_dim")
            .and_then(|v| v.as_usize())
            .ok_or("Missing hidden_dim")?;
        let input_layer = LinearLayer::from_json(j.get("input_layer").ok_or("Missing input_layer")?)?;
        if input_layer.in_dim != FEATURE_DIM || input_layer.out_dim != hidden_dim {
            return Err(format!(
                "Input layer shape mismatch: expected ({}, {}), got ({}, {})",
                FEATURE_DIM, hidden_dim, input_layer.in_dim, input_layer.out_dim
            ));
        }
        let mut blocks = Vec::new();
        if let Some(b_arr) = j.get("blocks").and_then(|v| v.as_arr()) {
            for bj in b_arr {
                let fc1 = LinearLayer::from_json(bj.get("fc1").ok_or("Missing fc1")?)?;
                let fc2 = LinearLayer::from_json(bj.get("fc2").ok_or("Missing fc2")?)?;
                if fc1.in_dim != hidden_dim
                    || fc1.out_dim != hidden_dim
                    || fc2.in_dim != hidden_dim
                    || fc2.out_dim != hidden_dim
                {
                    return Err("ResBlock dimension mismatch".into());
                }
                blocks.push(ResBlock { fc1, fc2 });
            }
        }
        let policy_head =
            LinearLayer::from_json(j.get("policy_head").ok_or("Missing policy_head")?)?;
        if policy_head.in_dim != hidden_dim || policy_head.out_dim != POLICY_SIZE {
            return Err("policy_head dimension mismatch".into());
        }
        let value_head = LinearLayer::from_json(j.get("value_head").ok_or("Missing value_head")?)?;
        if value_head.in_dim != hidden_dim || value_head.out_dim != NUM_PLAYERS {
            return Err("value_head dimension mismatch".into());
        }
        let regret_head = match j.get("regret_head") {
            Some(Json::Null) | None => None,
            Some(rj) => {
                let rh = LinearLayer::from_json(rj)?;
                if rh.in_dim != hidden_dim || rh.out_dim != POLICY_SIZE {
                    return Err("regret_head dimension mismatch".into());
                }
                Some(rh)
            }
        };
        Ok(Self {
            name,
            hidden_dim,
            input_layer,
            blocks,
            policy_head,
            value_head,
            regret_head,
        })
    }

    #[inline]
    fn forward_trunk(&self, feats: &[f32; FEATURE_DIM]) -> Vec<f32> {
        let mut h = vec![0.0f32; self.hidden_dim];
        let mut tmp1 = vec![0.0f32; self.hidden_dim];
        let mut tmp2 = vec![0.0f32; self.hidden_dim];
        self.input_layer.forward(feats, &mut h);
        for v in &mut h {
            *v = relu(*v);
        }
        for block in &self.blocks {
            block.forward_buf(&mut h, &mut tmp1, &mut tmp2);
        }
        h
    }

    #[inline]
    fn decode_values(&self, h: &[f32], cp: usize) -> [f64; NUM_PLAYERS] {
        let mut v_logits = [0.0f32; NUM_PLAYERS];
        self.value_head.forward(h, &mut v_logits);
        let max_v = v_logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        let mut v_rel = [0.0f64; NUM_PLAYERS];
        let mut v_sum = 0.0;
        for i in 0..NUM_PLAYERS {
            let e = ((v_logits[i] - max_v) as f64).exp();
            v_rel[i] = e;
            v_sum += e;
        }
        let mut values = [0.25f64; NUM_PLAYERS];
        if v_sum > 0.0 {
            for rel in 0..NUM_PLAYERS {
                let abs_seat = (cp + rel) % NUM_PLAYERS;
                values[abs_seat] = v_rel[rel] / v_sum;
            }
        }
        values
    }

    /// Fast value-only inference for IS-MCTS & CFR leaves (skips 256-row policy & regret heads!).
    pub fn evaluate_value_only(&self, state: &GameState) -> [f64; NUM_PLAYERS] {
        let feats = encode_features(state);
        let h = self.forward_trunk(&feats);
        self.decode_values(&h, state.current_player)
    }

    /// Fast legal-action-only prior evaluation for IS-MCTS node expansion (evaluates ONLY legal policy rows!).
    pub fn evaluate_priors_only(&self, state: &GameState, legal_actions: &[Action]) -> Vec<f64> {
        if legal_actions.is_empty() {
            return Vec::new();
        }
        let feats = encode_features(state);
        let h = self.forward_trunk(&feats);
        let mut logits = Vec::with_capacity(legal_actions.len());
        let mut max_p = f32::NEG_INFINITY;
        for a in legal_actions {
            let row_idx = a.policy_index();
            let row = &self.policy_head.weight
                [row_idx * self.hidden_dim..(row_idx + 1) * self.hidden_dim];
            let mut acc = self.policy_head.bias[row_idx];
            for i in 0..self.hidden_dim {
                acc += row[i] * h[i];
            }
            if acc > max_p {
                max_p = acc;
            }
            logits.push(acc);
        }
        let mut action_priors = vec![0.0f64; legal_actions.len()];
        let mut p_sum = 0.0;
        for (i, &l) in logits.iter().enumerate() {
            let e = ((l - max_p) as f64).exp();
            action_priors[i] = e;
            p_sum += e;
        }
        if p_sum > 0.0 {
            for p in &mut action_priors {
                *p /= p_sum;
            }
        }
        action_priors
    }

    /// Raw forward pass from a precomputed 224-float feature vector (for exact Rust<->PyTorch parity checks!).
    pub fn forward_raw_logits(
        &self,
        feats: &[f32; FEATURE_DIM],
    ) -> ([f32; POLICY_SIZE], [f32; NUM_PLAYERS], Option<[f32; POLICY_SIZE]>) {
        let h = self.forward_trunk(feats);
        let mut p_logits = [0.0f32; POLICY_SIZE];
        self.policy_head.forward(&h, &mut p_logits);
        let mut v_logits = [0.0f32; NUM_PLAYERS];
        self.value_head.forward(&h, &mut v_logits);
        let r_out = self.regret_head.as_ref().map(|rh| {
            let mut r = [0.0f32; POLICY_SIZE];
            rh.forward(&h, &mut r);
            r
        });
        (p_logits, v_logits, r_out)
    }

    pub fn evaluate(&self, state: &GameState, legal_actions: &[Action]) -> NeuralEval {
        let feats = encode_features(state);
        let h = self.forward_trunk(&feats);
        let values = self.decode_values(&h, state.current_player);

        // Policy head masked onto legal actions (only computing legal rows)
        let mut action_priors = vec![0.0f64; legal_actions.len()];
        if !legal_actions.is_empty() {
            let mut logits = Vec::with_capacity(legal_actions.len());
            let mut max_p = f32::NEG_INFINITY;
            for a in legal_actions {
                let row_idx = a.policy_index();
                let row = &self.policy_head.weight
                    [row_idx * self.hidden_dim..(row_idx + 1) * self.hidden_dim];
                let mut acc = self.policy_head.bias[row_idx];
                for i in 0..self.hidden_dim {
                    acc += row[i] * h[i];
                }
                if acc > max_p {
                    max_p = acc;
                }
                logits.push(acc);
            }
            let mut p_sum = 0.0;
            for (i, &l) in logits.iter().enumerate() {
                let e = ((l - max_p) as f64).exp();
                action_priors[i] = e;
                p_sum += e;
            }
            if p_sum > 0.0 {
                for p in &mut action_priors {
                    *p /= p_sum;
                }
            }
        }

        let action_regrets = self.regret_head.as_ref().map(|rh| {
            let mut r_out = [0.0f32; POLICY_SIZE];
            rh.forward(&h, &mut r_out);
            legal_actions
                .iter()
                .map(|a| r_out[a.policy_index()] as f64)
                .collect()
        });

        NeuralEval {
            values,
            action_priors,
            action_regrets,
        }
    }
}

#[inline]
fn relu(x: f32) -> f32 {
    if x > 0.0 {
        x
    } else {
        0.0
    }
}
