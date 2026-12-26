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
    pub fn forward(&self, x: &mut [f32]) {
        let h_dim = self.fc1.out_dim;
        let mut h = vec![0.0f32; h_dim];
        let mut out = vec![0.0f32; h_dim];
        self.fc1.forward(x, &mut h);
        for v in &mut h {
            *v = relu(*v);
        }
        self.fc2.forward(&h, &mut out);
        for i in 0..h_dim {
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
        if input_layer.in_dim != FEATURE_DIM {
            return Err(format!(
                "Expected feature dim {}, got {}",
                FEATURE_DIM, input_layer.in_dim
            ));
        }
        let mut blocks = Vec::new();
        if let Some(b_arr) = j.get("blocks").and_then(|v| v.as_arr()) {
            for bj in b_arr {
                let fc1 = LinearLayer::from_json(bj.get("fc1").ok_or("Missing fc1")?)?;
                let fc2 = LinearLayer::from_json(bj.get("fc2").ok_or("Missing fc2")?)?;
                blocks.push(ResBlock { fc1, fc2 });
            }
        }
        let policy_head =
            LinearLayer::from_json(j.get("policy_head").ok_or("Missing policy_head")?)?;
        let value_head = LinearLayer::from_json(j.get("value_head").ok_or("Missing value_head")?)?;
        let regret_head = match j.get("regret_head") {
            Some(Json::Null) | None => None,
            Some(rj) => Some(LinearLayer::from_json(rj)?),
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

    pub fn evaluate(&self, state: &GameState, legal_actions: &[Action]) -> NeuralEval {
        let feats = encode_features(state);
        let mut h = vec![0.0f32; self.hidden_dim];
        self.input_layer.forward(&feats, &mut h);
        for v in &mut h {
            *v = relu(*v);
        }
        for block in &self.blocks {
            block.forward(&mut h);
        }

        // Value head (seat-rotated -> rotate back to absolute seats)
        let mut v_logits = [0.0f32; NUM_PLAYERS];
        self.value_head.forward(&h, &mut v_logits);
        let max_v = v_logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        let mut v_rel = [0.0f64; NUM_PLAYERS];
        let mut v_sum = 0.0;
        for i in 0..NUM_PLAYERS {
            let e = ((v_logits[i] - max_v) as f64).exp();
            v_rel[i] = e;
            v_sum += e;
        }
        let mut values = [0.25f64; NUM_PLAYERS];
        let cp = state.current_player;
        if v_sum > 0.0 {
            for rel in 0..NUM_PLAYERS {
                let abs_seat = (cp + rel) % NUM_PLAYERS;
                values[abs_seat] = v_rel[rel] / v_sum;
            }
        }

        // Policy head masked onto legal actions
        let mut p_logits = [0.0f32; POLICY_SIZE];
        self.policy_head.forward(&h, &mut p_logits);
        let mut action_priors = vec![0.0f64; legal_actions.len()];
        if !legal_actions.is_empty() {
            let mut max_p = f32::NEG_INFINITY;
            for a in legal_actions {
                let l = p_logits[a.policy_index()];
                if l > max_p {
                    max_p = l;
                }
            }
            let mut p_sum = 0.0;
            for (i, a) in legal_actions.iter().enumerate() {
                let e = ((p_logits[a.policy_index()] - max_p) as f64).exp();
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
