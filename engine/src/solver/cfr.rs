//! 4-Player Subgame Discounted Regret-Matching+ (DCFR / RM+) Equilibrium Refiner.
//!
//! Takes the top candidate actions at the root (plus IS-MCTS baselines) and constructs
//! a 4-player sequential subgame over 1 table orbit (active player -> opponent 1 -> opponent 2 -> opponent 3)
//! with leaf evaluation from the hybrid value model. Runs Discounted RM+ across all 4 seats to produce:
//! - Calibrated mixed GTO strategy frequencies (pure when one line dominates, mixed in tight spots)
//! - Action EV (expected 4-player win probability under equilibrium opponent counterplay)
//! - Delta-EV (EV loss vs best response)
//! - Epsilon-Nash exploitability gap (maximum unilateral incentive to deviate at the root)

use crate::eval::{evaluate_heuristic_4p, heuristic_action_priors};
use crate::rng::Rng;
use crate::rules::{apply_action, legal_actions};
use crate::solver::is_mcts::ActionStats;
use crate::solver::nn_bridge::NeuralModel;
use crate::state::GameState;
use crate::types::{Action, NUM_PLAYERS};

#[derive(Clone, Debug)]
pub struct CfrActionOutput {
    pub action: Action,
    pub gto_frequency: f64,
    pub ev_win_prob: f64,
    pub delta_ev: f64,
    pub equity_4p: [f64; NUM_PLAYERS],
    pub regret: f64,
}

#[derive(Clone, Debug)]
pub struct CfrResult {
    pub iterations: usize,
    pub epsilon_nash_gap: f64,
    pub root_equity: [f64; NUM_PLAYERS],
    pub actions: Vec<CfrActionOutput>,
}

/// Internal subgame tree node for exact multi-player RM+ traversals.
enum SubNode {
    Leaf([f64; NUM_PLAYERS]),
    Chance(Vec<SubNode>),
    Decision {
        player: usize,
        children: Vec<SubNode>,
        regret_sum: Vec<f64>,
        strategy_sum: Vec<f64>,
    },
}

impl SubNode {
    fn current_strategy(regret_sum: &[f64]) -> Vec<f64> {
        let n = regret_sum.len();
        let mut pos_sum = 0.0;
        let mut strat = vec![0.0; n];
        for i in 0..n {
            let r = regret_sum[i].max(0.0);
            strat[i] = r;
            pos_sum += r;
        }
        if pos_sum > 1e-12 {
            for s in &mut strat {
                *s /= pos_sum;
            }
        } else {
            let u = 1.0 / (n as f64);
            for s in &mut strat {
                *s = u;
            }
        }
        strat
    }

    fn average_strategy(strategy_sum: &[f64]) -> Vec<f64> {
        let n = strategy_sum.len();
        let sum: f64 = strategy_sum.iter().sum();
        if sum > 1e-12 {
            strategy_sum.iter().map(|&s| s / sum).collect()
        } else {
            vec![1.0 / (n as f64); n]
        }
    }

    /// One full simultaneous-update DCFR/RM+ pass returning expected 4-player utility vector.
    fn cfr_pass(&mut self, reach_weight: f64, iter_weight: f64, discount_pos: f64, discount_neg: f64) -> [f64; NUM_PLAYERS] {
        match self {
            SubNode::Leaf(v) => *v,
            SubNode::Chance(worlds) => {
                if worlds.is_empty() {
                    return [0.25; NUM_PLAYERS];
                }
                let inv = 1.0 / (worlds.len() as f64);
                let mut avg = [0.0f64; NUM_PLAYERS];
                for w in worlds.iter_mut() {
                    let v = w.cfr_pass(reach_weight, iter_weight, discount_pos, discount_neg);
                    for k in 0..NUM_PLAYERS {
                        avg[k] += v[k] * inv;
                    }
                }
                avg
            }
            SubNode::Decision {
                player,
                children,
                regret_sum,
                strategy_sum,
            } => {
                let p = *player;
                let strat = Self::current_strategy(regret_sum);
                let mut child_vals = Vec::with_capacity(children.len());
                let mut node_val = [0.0f64; NUM_PLAYERS];

                for (i, child) in children.iter_mut().enumerate() {
                    let v = child.cfr_pass(
                        reach_weight * strat[i].max(0.05),
                        iter_weight,
                        discount_pos,
                        discount_neg,
                    );
                    for k in 0..NUM_PLAYERS {
                        node_val[k] += strat[i] * v[k];
                    }
                    child_vals.push(v);
                }

                // Discounted RM+ regret update for active player `p`
                for i in 0..children.len() {
                    let inst_regret = child_vals[i][p] - node_val[p];
                    let prev = regret_sum[i];
                    let disc = if prev > 0.0 { discount_pos } else { discount_neg };
                    // RM+ floor at 0 keeps convergence rapid and prevents stale negative traps
                    regret_sum[i] = (prev * disc + inst_regret).max(0.0);
                    strategy_sum[i] += iter_weight * strat[i];
                }

                node_val
            }
        }
    }

    /// Evaluate expected 4-player utilities under the converged average strategies.
    fn eval_average(&self) -> [f64; NUM_PLAYERS] {
        match self {
            SubNode::Leaf(v) => *v,
            SubNode::Chance(worlds) => {
                if worlds.is_empty() {
                    return [0.25; NUM_PLAYERS];
                }
                let inv = 1.0 / (worlds.len() as f64);
                let mut avg = [0.0f64; NUM_PLAYERS];
                for w in worlds.iter() {
                    let v = w.eval_average();
                    for k in 0..NUM_PLAYERS {
                        avg[k] += v[k] * inv;
                    }
                }
                avg
            }
            SubNode::Decision {
                children,
                strategy_sum,
                ..
            } => {
                let avg = Self::average_strategy(strategy_sum);
                let mut val = [0.0; NUM_PLAYERS];
                for (i, ch) in children.iter().enumerate() {
                    let cv = ch.eval_average();
                    for k in 0..NUM_PLAYERS {
                        val[k] += avg[i] * cv[k];
                    }
                }
                val
            }
        }
    }
}

/// Runs information-safe 4-player full-orbit subgame DCFR/RM+ over the top candidate moves from IS-MCTS.
/// Evaluates every root candidate across 3 common observer-consistent determinizations (zero deck-order leak!)
/// and expands all 3 opponents (3 x 2 x 2 full orbit).
pub fn refine_with_4p_cfr(
    root_state: &GameState,
    mcts_actions: &[ActionStats],
    model: Option<&NeuralModel>,
    iterations: usize,
    seed: u64,
) -> CfrResult {
    let p0 = root_state.current_player;
    let top_k = mcts_actions.len().min(8);
    if top_k == 0 {
        return CfrResult {
            iterations: 0,
            epsilon_nash_gap: 0.0,
            root_equity: evaluate_heuristic_4p(root_state),
            actions: Vec::new(),
        };
    }

    let candidates: Vec<&ActionStats> = mcts_actions.iter().take(top_k).collect();

    // Draw 3 common observer-consistent determinizations from p0's viewpoint so unseen deck order
    // and opponents' blind-reserved cards NEVER leak into CFR subgame evaluations!
    let mut rng = Rng::from_seed(seed ^ 0x434652);
    let num_worlds = 3usize;
    let worlds: Vec<GameState> = (0..num_worlds)
        .map(|_| root_state.determinize_for_player(p0, &mut rng))
        .collect();

    // Build compact full-orbit 4-player interactive subgame averaged over common determinizations:
    // Depth 0 = root player p0 (top_k actions)
    // Depth 1 = next player (top 3 responses)
    // Depth 2 = player +2 (top 2 responses)
    // Depth 3 = player +3 (top 2 responses)
    // Leaf values blend IS-MCTS deep Q-values (65%) with the interactive counter-response leaf (35%).
    let mut root_children = Vec::with_capacity(top_k);
    for cand in &candidates {
        let mut world_nodes = Vec::with_capacity(num_worlds);
        for w_state in &worlds {
            let mut s1 = w_state.clone();
            if apply_action(&mut s1, cand.action).is_err() {
                world_nodes.push(SubNode::Leaf(cand.q_values));
                continue;
            }
            finish_same_player_micro_phases(&mut s1, p0);
            world_nodes.push(build_opponent_subtree(&s1, &cand.q_values, 3, model));
        }
        root_children.push(SubNode::Chance(world_nodes));
    }

    let mut root_node = SubNode::Decision {
        player: p0,
        children: root_children,
        regret_sum: vec![0.0; top_k],
        strategy_sum: vec![0.0; top_k],
    };

    let iters = iterations.max(60);
    for t in 1..=iters {
        let tf = t as f64;
        // DCFR(1.5, 0.0, 2.0) schedule (Brown & Sandholm, 2019): quadratic strategy weighting t^2
        let t_pos = tf.powf(1.5);
        let disc_pos = t_pos / (t_pos + 1.0);
        let disc_neg = 0.0; // RM+ reset
        let iter_weight = tf * tf;
        root_node.cfr_pass(1.0, iter_weight, disc_pos, disc_neg);
    }

    let (cfr_avg_strat, child_equities) = match &root_node {
        SubNode::Decision {
            children,
            strategy_sum,
            ..
        } => {
            let avg = SubNode::average_strategy(strategy_sum);
            let eqs: Vec<[f64; NUM_PLAYERS]> = children.iter().map(|c| c.eval_average()).collect();
            (avg, eqs)
        }
        SubNode::Leaf(v) => (vec![1.0], vec![*v]),
        SubNode::Chance(_) => (vec![1.0], vec![root_node.eval_average()]),
    };

    // Quantal-Regularized Equilibrium (QRE / Entropic CFR) blend:
    // Preserves sharp pure strategies when one move leads while mixing genuinely tied lines.
    let best_ev = child_equities
        .iter()
        .map(|eq| eq[p0])
        .fold(f64::NEG_INFINITY, f64::max);
    let qre_tau = 0.0035; // 0.35% win-rate temperature
    let mut qre_weights = vec![0.0; child_equities.len()];
    let mut qre_sum = 0.0;
    for (i, eq) in child_equities.iter().enumerate() {
        let gap = (best_ev - eq[p0]).max(0.0);
        // Zero out strictly dominated actions (>2.5% EV worse) so noise moves stay at 0% GTO
        let w = if gap <= 0.025 {
            (-gap / qre_tau).exp()
        } else {
            0.0
        };
        qre_weights[i] = w;
        qre_sum += w;
    }
    let mut root_avg_strat = vec![0.0; child_equities.len()];
    if qre_sum > 0.0 {
        for i in 0..child_equities.len() {
            let qre_p = qre_weights[i] / qre_sum;
            // Blend 75% DCFR empirical equilibrium + 25% QRE quantal response
            root_avg_strat[i] = 0.75 * cfr_avg_strat[i] + 0.25 * qre_p;
        }
        let s: f64 = root_avg_strat.iter().sum();
        if s > 0.0 {
            for p in &mut root_avg_strat {
                *p /= s;
            }
        }
    } else {
        root_avg_strat = cfr_avg_strat;
    }

    let mut root_equity = [0.0; NUM_PLAYERS];
    for (i, eq) in child_equities.iter().enumerate() {
        for p in 0..NUM_PLAYERS {
            root_equity[p] += root_avg_strat[i] * eq[p];
        }
    }

    let epsilon_nash_gap = (best_ev - root_equity[p0]).max(0.0);

    // Build output for ALL legal actions (top_k refined by CFR + remaining tail from MCTS)
    let mut outputs = Vec::with_capacity(mcts_actions.len());
    for (i, cand) in candidates.iter().enumerate() {
        let eq = child_equities[i];
        let ev = eq[p0];
        outputs.push(CfrActionOutput {
            action: cand.action,
            gto_frequency: root_avg_strat[i],
            ev_win_prob: ev,
            delta_ev: ev - best_ev,
            equity_4p: eq,
            regret: (ev - root_equity[p0]).max(0.0),
        });
    }
    for cand in mcts_actions.iter().skip(top_k) {
        let ev = cand.q_values[p0];
        outputs.push(CfrActionOutput {
            action: cand.action,
            gto_frequency: 0.0,
            ev_win_prob: ev,
            delta_ev: ev - best_ev,
            equity_4p: cand.q_values,
            regret: 0.0,
        });
    }

    outputs.sort_by(|a, b| {
        b.gto_frequency
            .partial_cmp(&a.gto_frequency)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| {
                b.ev_win_prob
                    .partial_cmp(&a.ev_win_prob)
                    .unwrap_or(std::cmp::Ordering::Equal)
            })
    });

    CfrResult {
        iterations: iters,
        epsilon_nash_gap,
        root_equity,
        actions: outputs,
    }
}

fn finish_same_player_micro_phases(state: &mut GameState, player: usize) {
    let mut guard = 0;
    while !state.is_terminal() && state.current_player == player && guard < 8 {
        let legal = legal_actions(state);
        if legal.is_empty() {
            break;
        }
        let priors = heuristic_action_priors(state, &legal);
        let best_i = priors
            .iter()
            .enumerate()
            .max_by(|a, b| a.1.partial_cmp(b.1).unwrap_or(std::cmp::Ordering::Equal))
            .map(|(i, _)| i)
            .unwrap_or(0);
        if apply_action(state, legal[best_i]).is_err() {
            break;
        }
        guard += 1;
    }
}

fn build_opponent_subtree(
    state: &GameState,
    mcts_anchor: &[f64; NUM_PLAYERS],
    opp_plies_left: u8,
    model: Option<&NeuralModel>,
) -> SubNode {
    if state.is_terminal() {
        return SubNode::Leaf(state.terminal_payoffs());
    }
    if opp_plies_left == 0 {
        let leaf = if let Some(m) = model {
            let nv = m.evaluate_value_only(state);
            let hv = evaluate_heuristic_4p(state);
            let mut b = [0.0; NUM_PLAYERS];
            for p in 0..NUM_PLAYERS {
                b[p] = 0.30 * nv[p] + 0.70 * hv[p];
            }
            b
        } else {
            evaluate_heuristic_4p(state)
        };
        // Blend MCTS long-horizon anchor (65%) with explicit opponent-response evaluation (35%)
        let mut blended = [0.0; NUM_PLAYERS];
        for p in 0..NUM_PLAYERS {
            blended[p] = 0.65 * mcts_anchor[p] + 0.35 * leaf[p];
        }
        return SubNode::Leaf(blended);
    }

    let p = state.current_player;
    let legal = legal_actions(state);
    if legal.is_empty() {
        return SubNode::Leaf(*mcts_anchor);
    }
    let priors = heuristic_action_priors(state, &legal);
    let mut order: Vec<usize> = (0..legal.len()).collect();
    order.sort_by(|&a, &b| {
        priors[b]
            .partial_cmp(&priors[a])
            .unwrap_or(std::cmp::Ordering::Equal)
    });

    let branch = if opp_plies_left >= 3 { 3 } else { 2 };
    let k = order.len().min(branch);
    let mut children = Vec::with_capacity(k);

    for &idx in order.iter().take(k) {
        let mut next = state.clone();
        if apply_action(&mut next, legal[idx]).is_ok() {
            finish_same_player_micro_phases(&mut next, p);
            children.push(build_opponent_subtree(
                &next,
                mcts_anchor,
                opp_plies_left - 1,
                model,
            ));
        }
    }

    if children.is_empty() {
        return SubNode::Leaf(*mcts_anchor);
    }

    let n = children.len();
    SubNode::Decision {
        player: p,
        children,
        regret_sum: vec![0.0; n],
        strategy_sum: vec![0.0; n],
    }
}
