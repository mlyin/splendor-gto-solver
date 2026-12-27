//! Multi-threaded Single-Observer Information-Set MCTS (SO-ISMCTS) with 4-Player Vector Values
//! and PUCT selection guided by either Neural Network weights or domain-tuned heuristics.

use crate::eval::{evaluate_heuristic_4p, heuristic_action_priors};
use crate::rng::Rng;
use crate::rules::{apply_action, legal_actions};
use crate::solver::nn_bridge::NeuralModel;
use crate::state::GameState;
use crate::types::{Action, NUM_PLAYERS};
use std::collections::HashMap;
use std::thread;

#[derive(Clone, Debug)]
pub struct IsMctsConfig {
    pub simulations: usize,
    pub c_puct: f64,
    pub rollout_depth: usize,
    pub rollout_weight: f64,
    pub threads: usize,
    pub seed: u64,
}

impl Default for IsMctsConfig {
    fn default() -> Self {
        Self {
            simulations: 1600,
            c_puct: 1.45,
            rollout_depth: 10,
            rollout_weight: 0.35,
            threads: 4,
            seed: 42,
        }
    }
}

#[derive(Clone, Debug)]
pub struct ActionStats {
    pub action: Action,
    pub visits: usize,
    pub q_values: [f64; NUM_PLAYERS],
    pub prior: f64,
}

#[derive(Clone, Debug)]
pub struct IsMctsResult {
    pub total_simulations: usize,
    pub root_values: [f64; NUM_PLAYERS],
    pub actions: Vec<ActionStats>,
    pub principal_variation: Vec<Action>,
}

struct Edge {
    action: Action,
    visits: usize,
    avail: usize,
    total_values: [f64; NUM_PLAYERS],
    prior: f64,
    child: Option<usize>,
}

struct Node {
    edges: Vec<Edge>,
}

struct Tree {
    nodes: Vec<Node>,
}

impl Tree {
    fn new(_root_player: usize) -> Self {
        Self {
            nodes: vec![Node {
                edges: Vec::new(),
            }],
        }
    }
}

pub fn run_ismcts(
    state: &GameState,
    model: Option<&NeuralModel>,
    config: &IsMctsConfig,
) -> IsMctsResult {
    let root_actions = legal_actions(state);
    if root_actions.is_empty() {
        return IsMctsResult {
            total_simulations: 0,
            root_values: state.terminal_payoffs(),
            actions: Vec::new(),
            principal_variation: Vec::new(),
        };
    }

    let threads = config.threads.max(1).min(8);
    let sims_per_thread = (config.simulations / threads).max(1);

    let partials: Vec<(Vec<ActionStats>, Vec<Action>, usize)> = if threads == 1 {
        vec![run_single_worker(state, model, config, sims_per_thread, config.seed)]
    } else {
        thread::scope(|s| {
            let mut handles = Vec::with_capacity(threads);
            for t in 0..threads {
                let worker_seed = config.seed.wrapping_add((t as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15));
                handles.push(s.spawn(move || {
                    run_single_worker(state, model, config, sims_per_thread, worker_seed)
                }));
            }
            handles.into_iter().map(|h| h.join().unwrap()).collect()
        })
    };

    // Aggregate statistics across worker trees
    let mut merged: HashMap<Action, (usize, [f64; NUM_PLAYERS], f64, usize)> = HashMap::new();
    let mut total_sims = 0usize;
    let mut best_pv = Vec::new();
    let mut best_pv_len = 0usize;

    for (stats_vec, pv, sims) in partials {
        total_sims += sims;
        if pv.len() >= best_pv_len {
            best_pv_len = pv.len();
            best_pv = pv;
        }
        for st in stats_vec {
            let entry = merged
                .entry(st.action)
                .or_insert((0, [0.0; NUM_PLAYERS], 0.0, 0));
            entry.0 += st.visits;
            for p in 0..NUM_PLAYERS {
                entry.1[p] += st.q_values[p] * (st.visits as f64);
            }
            entry.2 += st.prior;
            entry.3 += 1;
        }
    }

    let cp = state.current_player;
    let mut fb_rng = Rng::from_seed(config.seed ^ 0x55AA_33CC);
    let mut action_stats: Vec<ActionStats> = root_actions
        .iter()
        .map(|&a| {
            let mut fallback_eval = || {
                // Determinize before evaluating unvisited root edges so unseen deck order never leaks!
                let mut ns = state.determinize_for_player(cp, &mut fb_rng);
                if apply_action(&mut ns, a).is_ok() {
                    evaluate_leaf(&ns, model, config, &mut fb_rng)
                } else {
                    evaluate_heuristic_4p(&ns)
                }
            };
            if let Some(&(visits, sum_v, sum_p, cnt)) = merged.get(&a) {
                let q = if visits > 0 {
                    let mut arr = [0.0; NUM_PLAYERS];
                    for p in 0..NUM_PLAYERS {
                        arr[p] = sum_v[p] / (visits as f64);
                    }
                    arr
                } else {
                    fallback_eval()
                };
                ActionStats {
                    action: a,
                    visits,
                    q_values: q,
                    prior: if cnt > 0 { sum_p / cnt as f64 } else { 0.0 },
                }
            } else {
                ActionStats {
                    action: a,
                    visits: 0,
                    q_values: fallback_eval(),
                    prior: 0.0,
                }
            }
        })
        .collect();

    let cp = state.current_player;
    action_stats.sort_by(|a, b| {
        b.visits.cmp(&a.visits).then_with(|| {
            b.q_values[cp]
                .partial_cmp(&a.q_values[cp])
                .unwrap_or(std::cmp::Ordering::Equal)
        })
    });

    // Root values weighted by visit distribution
    let mut root_values = [0.0; NUM_PLAYERS];
    let total_visits: usize = action_stats.iter().map(|s| s.visits).sum();
    if total_visits > 0 {
        for st in &action_stats {
            let w = (st.visits as f64) / (total_visits as f64);
            for p in 0..NUM_PLAYERS {
                root_values[p] += st.q_values[p] * w;
            }
        }
    } else {
        root_values = evaluate_heuristic_4p(state);
    }

    IsMctsResult {
        total_simulations: total_sims,
        root_values,
        actions: action_stats,
        principal_variation: best_pv,
    }
}

fn run_single_worker(
    root_state: &GameState,
    model: Option<&NeuralModel>,
    config: &IsMctsConfig,
    simulations: usize,
    seed: u64,
) -> (Vec<ActionStats>, Vec<Action>, usize) {
    let observer = root_state.current_player;
    let mut rng = Rng::from_seed(seed);
    let mut tree = Tree::new(observer);

    for _ in 0..simulations {
        let mut sim_state = root_state.determinize_for_player(observer, &mut rng);
        let mut node_idx = 0usize;
        let mut path: Vec<(usize, usize)> = Vec::with_capacity(24);

        // 1. Selection & Expansion (SO-ISMCTS with availability tracking)
        loop {
            if sim_state.is_terminal() {
                break;
            }
            let legal = legal_actions(&sim_state);
            if legal.is_empty() {
                break;
            }

            // Ensure all currently legal actions exist as edges on this infoset node
            let mut missing: Vec<Action> = Vec::new();
            for &a in &legal {
                if !tree.nodes[node_idx].edges.iter().any(|e| e.action == a) {
                    missing.push(a);
                }
            }

            if !missing.is_empty() {
                let priors = compute_priors(&sim_state, &legal, model);
                for (i, &a) in legal.iter().enumerate() {
                    if !tree.nodes[node_idx].edges.iter().any(|e| e.action == a) {
                        tree.nodes[node_idx].edges.push(Edge {
                            action: a,
                            visits: 0,
                            avail: 0,
                            total_values: [0.0; NUM_PLAYERS],
                            prior: priors[i],
                            child: None,
                        });
                    }
                }
            }

            // Increment availability count for edges legal in this determinization and choose via PUCT
            let player = sim_state.current_player;
            let mut best_edge_idx = None;
            let mut best_score = f64::NEG_INFINITY;
            let mut sum_avail_visits = 0usize;

            for (ei, edge) in tree.nodes[node_idx].edges.iter_mut().enumerate() {
                if legal.contains(&edge.action) {
                    edge.avail += 1;
                    sum_avail_visits += edge.visits;
                }
                let _ = ei;
            }
            let sqrt_n = ((sum_avail_visits as f64) + 1.0).sqrt();

            for (ei, edge) in tree.nodes[node_idx].edges.iter().enumerate() {
                if !legal.contains(&edge.action) {
                    continue;
                }
                let q = if edge.visits > 0 {
                    edge.total_values[player] / (edge.visits as f64)
                } else {
                    0.25
                };
                // Mild availability damping for SO-ISMCTS
                let avail_scale = ((edge.avail as f64).sqrt() / sqrt_n.max(1.0)).clamp(0.4, 1.0);
                let u = config.c_puct * edge.prior * avail_scale * sqrt_n / (1.0 + edge.visits as f64);
                let score = q + u;
                if score > best_score {
                    best_score = score;
                    best_edge_idx = Some(ei);
                }
            }

            let ei = match best_edge_idx {
                Some(i) => i,
                None => break,
            };
            let chosen_action = tree.nodes[node_idx].edges[ei].action;
            path.push((node_idx, ei));

            if apply_action(&mut sim_state, chosen_action).is_err() {
                break;
            }

            if let Some(child_idx) = tree.nodes[node_idx].edges[ei].child {
                node_idx = child_idx;
            } else {
                // Expand one new leaf node
                let new_idx = tree.nodes.len();
                tree.nodes.push(Node { edges: Vec::new() });
                tree.nodes[node_idx].edges[ei].child = Some(new_idx);
                break;
            }
        }

        // 2. Evaluation (blends Neural/Heuristic value + guided depth-bounded rollout!)
        let values = evaluate_leaf(&sim_state, model, config, &mut rng);

        // 3. Backpropagation of 4-player vector values
        for &(ni, ei) in &path {
            let edge = &mut tree.nodes[ni].edges[ei];
            edge.visits += 1;
            for p in 0..NUM_PLAYERS {
                edge.total_values[p] += values[p];
            }
        }
    }

    // Extract root stats & principal variation
    let stats: Vec<ActionStats> = tree.nodes[0]
        .edges
        .iter()
        .map(|e| {
            let mut q = [0.25; NUM_PLAYERS];
            if e.visits > 0 {
                for p in 0..NUM_PLAYERS {
                    q[p] = e.total_values[p] / (e.visits as f64);
                }
            }
            ActionStats {
                action: e.action,
                visits: e.visits,
                q_values: q,
                prior: e.prior,
            }
        })
        .collect();

    let mut pv = Vec::new();
    let mut cur = 0usize;
    for _ in 0..6 {
        let best = tree.nodes[cur]
            .edges
            .iter()
            .max_by_key(|e| e.visits);
        match best {
            Some(edge) if edge.visits > 0 => {
                pv.push(edge.action);
                if let Some(ch) = edge.child {
                    cur = ch;
                } else {
                    break;
                }
            }
            _ => break,
        }
    }

    (stats, pv, simulations)
}

fn compute_priors(state: &GameState, legal: &[Action], model: Option<&NeuralModel>) -> Vec<f64> {
    let heur = heuristic_action_priors(state, legal);
    if let Some(m) = model {
        // Use fast legal-action-only policy head; calibrated 30% neural + 70% domain heuristic blend
        let nn_priors = m.evaluate_priors_only(state, legal);
        let mut out = Vec::with_capacity(legal.len());
        let mut sum = 0.0;
        for i in 0..legal.len() {
            let p = 0.30 * nn_priors[i] + 0.70 * heur[i];
            out.push(p);
            sum += p;
        }
        if sum > 0.0 {
            for p in &mut out {
                *p /= sum;
            }
        }
        out
    } else {
        heur
    }
}

fn evaluate_leaf(
    state: &GameState,
    model: Option<&NeuralModel>,
    config: &IsMctsConfig,
    rng: &mut Rng,
) -> [f64; NUM_PLAYERS] {
    if state.is_terminal() {
        return state.terminal_payoffs();
    }

    let static_val = if let Some(m) = model {
        let nv = m.evaluate_value_only(state);
        let hv = evaluate_heuristic_4p(state);
        let mut blended = [0.0; NUM_PLAYERS];
        for p in 0..NUM_PLAYERS {
            blended[p] = 0.35 * nv[p] + 0.65 * hv[p];
        }
        blended
    } else {
        evaluate_heuristic_4p(state)
    };

    if config.rollout_depth == 0 || config.rollout_weight <= 0.0 {
        return static_val;
    }

    // Fast policy-guided rollout for tactical sharpness
    let mut roll = state.clone();
    for _ in 0..config.rollout_depth {
        if roll.is_terminal() {
            break;
        }
        let legal = legal_actions(&roll);
        if legal.is_empty() {
            break;
        }
        let priors = heuristic_action_priors(&roll, &legal);
        // Epsilon-greedy / sharp softmax sample from priors
        let chosen = sample_prior(&legal, &priors, rng);
        if apply_action(&mut roll, chosen).is_err() {
            break;
        }
    }

    let roll_val = if roll.is_terminal() {
        roll.terminal_payoffs()
    } else {
        evaluate_heuristic_4p(&roll)
    };

    let w = config.rollout_weight;
    let mut out = [0.0; NUM_PLAYERS];
    for p in 0..NUM_PLAYERS {
        out[p] = (1.0 - w) * static_val[p] + w * roll_val[p];
    }
    out
}

fn sample_prior(actions: &[Action], priors: &[f64], rng: &mut Rng) -> Action {
    // Power-sharpen priors (p^2) so rollouts follow strong tactical play while keeping diversity
    let mut weights = Vec::with_capacity(priors.len());
    let mut sum = 0.0;
    for &p in priors {
        let w = p * p;
        weights.push(w);
        sum += w;
    }
    if sum <= 0.0 {
        return actions[rng.gen_range(actions.len())];
    }
    let mut r = rng.next_f64() * sum;
    for (i, &w) in weights.iter().enumerate() {
        if r <= w {
            return actions[i];
        }
        r -= w;
    }
    actions[actions.len() - 1]
}
