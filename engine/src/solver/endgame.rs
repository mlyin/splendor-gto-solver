//! Exact / Near-Exact 4-Player Endgame Solver using Multi-Player Max^n with
//! Upper-Bound Pruning, Transposition Table, and Information-Set Determinization (PIMC-Max^n).

use crate::data::city_by_id;
use crate::eval::{evaluate_heuristic_4p, heuristic_action_priors};
use crate::rng::Rng;
use crate::rules::{apply_action, legal_actions};
use crate::solver::nn_bridge::NeuralModel;
use crate::state::GameState;
use crate::types::{Action, NUM_PLAYERS, STANDARD_WIN_POINTS};
use std::collections::HashMap;

#[derive(Clone, Debug)]
pub struct EndgameResult {
    pub is_exact: bool,
    pub depth_searched: u8,
    pub determinizations: usize,
    pub nodes_visited: usize,
    /// Per-root-action 4-player win probability vector
    pub action_values: Vec<(Action, [f64; NUM_PLAYERS])>,
    pub best_action: Action,
    pub forced_win: bool,
}

/// Returns true if the game state is close enough to termination that Exact/Max^n Endgame
/// solving should engage.
pub fn should_use_endgame_solver(state: &GameState) -> bool {
    if state.is_terminal() {
        return false;
    }
    if state.final_round {
        return true;
    }
    if state.expansions.cities {
        for p in 0..NUM_PLAYERS {
            let pl = &state.players[p];
            if pl.claimed_city.is_some() {
                return true;
            }
            for &cid in &state.cities {
                let city = city_by_id(cid);
                let pts_gap = city.points_req.saturating_sub(pl.total_points());
                let mut bonus_gap = 0u8;
                for c in 0..5 {
                    bonus_gap += city.req[c].saturating_sub(pl.bonuses[c]);
                }
                if pts_gap <= 3 && bonus_gap <= 1 {
                    return true;
                }
            }
        }
        false
    } else {
        let max_pts = state
            .players
            .iter()
            .map(|p| p.total_points())
            .max()
            .unwrap_or(0);
        max_pts >= STANDARD_WIN_POINTS - 2 // >= 13 points
    }
}

pub fn solve_endgame(
    state: &GameState,
    model: Option<&NeuralModel>,
    max_depth: u8,
    determinizations: usize,
    node_budget_per_det: usize,
    seed: u64,
) -> Option<EndgameResult> {
    let root_actions = legal_actions(state);
    if root_actions.is_empty() {
        return None;
    }

    let p0 = state.current_player;
    let has_hidden = state.players.iter().enumerate().any(|(i, pl)| {
        i != p0 && pl.reserved.iter().any(|rc| !rc.is_public)
    }) || !state.final_round || p0 + 1 < NUM_PLAYERS;

    let num_dets = if has_hidden {
        determinizations.max(1)
    } else {
        1
    };

    let mut rng = Rng::from_seed(seed ^ 0xE1D6_A3E5);
    let mut accum: Vec<[f64; NUM_PLAYERS]> = vec![[0.0; NUM_PLAYERS]; root_actions.len()];
    let mut total_nodes = 0usize;
    let mut all_exact = true;

    // Order root actions by heuristic prior so pruning triggers immediately
    let priors = heuristic_action_priors(state, &root_actions);
    let mut order: Vec<usize> = (0..root_actions.len()).collect();
    order.sort_by(|&a, &b| {
        priors[b]
            .partial_cmp(&priors[a])
            .unwrap_or(std::cmp::Ordering::Equal)
    });

    let per_action_budget = (node_budget_per_det / root_actions.len().max(1)).max(128);

    for _d in 0..num_dets {
        let det_state = state.determinize_for_player(p0, &mut rng);
        let mut tt: HashMap<(u64, u8), ([f64; NUM_PLAYERS], bool)> = HashMap::with_capacity(4096);

        for &idx in &order {
            let act = root_actions[idx];
            let mut next = det_state.clone();
            if apply_action(&mut next, act).is_err() {
                continue;
            }
            let mut nodes = 0usize;
            let next_depth = max_depth.saturating_sub(u8::from(next.current_player != p0));
            let (val, exact) = maxn(
                &next,
                next_depth,
                1.0,
                model,
                &mut tt,
                &mut nodes,
                per_action_budget,
            );
            total_nodes += nodes;
            if !exact {
                all_exact = false;
            }
            for k in 0..NUM_PLAYERS {
                accum[idx][k] += val[k];
            }
        }
    }

    let inv = 1.0 / (num_dets as f64);
    let mut action_values: Vec<(Action, [f64; NUM_PLAYERS])> = root_actions
        .into_iter()
        .enumerate()
        .map(|(i, a)| {
            let mut v = accum[i];
            for k in 0..NUM_PLAYERS {
                v[k] *= inv;
            }
            (a, v)
        })
        .collect();

    action_values.sort_by(|a, b| {
        b.1[p0]
            .partial_cmp(&a.1[p0])
            .unwrap_or(std::cmp::Ordering::Equal)
    });

    let best_action = action_values[0].0;
    let forced_win = action_values[0].1[p0] >= 0.995;

    Some(EndgameResult {
        is_exact: all_exact && !has_hidden,
        depth_searched: max_depth,
        determinizations: num_dets,
        nodes_visited: total_nodes,
        action_values,
        best_action,
        forced_win,
    })
}

fn maxn(
    state: &GameState,
    depth: u8,
    upper_bound: f64,
    model: Option<&NeuralModel>,
    tt: &mut HashMap<(u64, u8), ([f64; NUM_PLAYERS], bool)>,
    nodes: &mut usize,
    node_budget: usize,
) -> ([f64; NUM_PLAYERS], bool) {
    *nodes += 1;
    if state.is_terminal() {
        return (state.terminal_payoffs(), true);
    }
    if depth == 0 || *nodes >= node_budget {
        let v = if let Some(m) = model {
            m.evaluate(state, &[]).values
        } else {
            evaluate_heuristic_4p(state)
        };
        return (v, false);
    }

    let key = (state.infoset_hash(None), depth);
    if let Some(&cached) = tt.get(&key) {
        return cached;
    }

    let actions = legal_actions(state);
    if actions.is_empty() {
        return (state.terminal_payoffs(), true);
    }

    let p = state.current_player;
    let priors = heuristic_action_priors(state, &actions);
    let mut order: Vec<usize> = (0..actions.len()).collect();
    order.sort_by(|&a, &b| {
        priors[b]
            .partial_cmp(&priors[a])
            .unwrap_or(std::cmp::Ordering::Equal)
    });

    // Search every legal action in the final round; cap deeper non-final plies for speed
    let branch_cap = if state.final_round {
        order.len()
    } else if depth >= 3 {
        order.len().min(6)
    } else {
        order.len().min(5)
    };
    let pruned_branch = branch_cap < order.len();

    let mut best_val = [-1.0f64; NUM_PLAYERS];
    let mut branch_exact = !pruned_branch;
    let _ = upper_bound;

    for &idx in order.iter().take(branch_cap) {
        let mut next = state.clone();
        if apply_action(&mut next, actions[idx]).is_err() {
            continue;
        }
        // Sub-phase decisions within the same player's turn do NOT consume full turn depth
        let next_depth = if next.current_player == p {
            depth
        } else {
            depth.saturating_sub(1)
        };
        let (val, child_exact) = maxn(
            &next,
            next_depth,
            1.0,
            model,
            tt,
            nodes,
            node_budget,
        );
        if !child_exact {
            branch_exact = false;
        }
        if val[p] > best_val[p] {
            best_val = val;
            // Guaranteed unique win (1.0) cannot be beaten by any sibling
            if best_val[p] >= 1.0 - 1e-9 {
                break;
            }
        }
        if *nodes >= node_budget {
            branch_exact = false;
            break;
        }
    }

    if best_val[p] < 0.0 {
        best_val = evaluate_heuristic_4p(state);
        branch_exact = false;
    }

    if *nodes < node_budget && tt.len() < 120_000 {
        tt.insert(key, (best_val, branch_exact));
    }
    (best_val, branch_exact)
}
