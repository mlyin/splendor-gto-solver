//! Unified 4-Player Hybrid GTO Solver.
//! Orchestrates Exact Endgame Max^n, Multi-Threaded SO-ISMCTS (with optional PyTorch NN weights),
//! and 4-Player Discounted RM+ CFR subgame solving into a GTO Wizard-style analysis report.

use crate::codec::action_to_json;
use crate::data::{card_by_id, city_by_id, noble_by_id};
use crate::eval::card_token_deficit;
use crate::json::Json;
use crate::rules::{apply_action, legal_actions};
use crate::solver::cfr::refine_with_4p_cfr;
use crate::solver::endgame::{should_use_endgame_solver, solve_endgame};
use crate::solver::is_mcts::{run_ismcts, ActionStats, IsMctsConfig};
use crate::solver::nn_bridge::NeuralModel;
use crate::state::GameState;
use crate::types::{Action, OrientPower, TradingPost, NUM_PLAYERS, STANDARD_WIN_POINTS};
use std::time::Instant;

#[derive(Clone, Debug)]
pub struct SolveConfig {
    pub simulations: usize,
    pub cfr_iterations: usize,
    pub threads: usize,
    pub use_endgame_solver: bool,
    pub seed: u64,
}

impl Default for SolveConfig {
    fn default() -> Self {
        Self {
            simulations: 1600,
            cfr_iterations: 400,
            threads: 4,
            use_endgame_solver: true,
            seed: 2026,
        }
    }
}

#[derive(Clone, Debug)]
pub struct SolvedMove {
    pub action: Action,
    pub gto_frequency: f64,
    pub ev_win_prob: f64,
    pub delta_ev: f64,
    pub equity_4p: [f64; NUM_PLAYERS],
    pub mcts_visits: usize,
    pub regret: f64,
    pub tags: Vec<String>,
}

#[derive(Clone, Debug)]
pub struct SolveReport {
    pub solver_mode: String,
    pub using_neural_net: bool,
    pub neural_net_name: Option<String>,
    pub elapsed_ms: u64,
    pub total_simulations: usize,
    pub cfr_iterations: usize,
    pub endgame_exact: bool,
    pub forced_win: bool,
    pub epsilon_nash_gap: f64,
    pub root_equity: [f64; NUM_PLAYERS],
    pub principal_variation: Vec<Action>,
    pub moves: Vec<SolvedMove>,
    pub coach_summary: String,
    pub coach_reasons: Vec<String>,
}

impl SolveReport {
    pub fn best_action(&self) -> Option<Action> {
        self.moves.first().map(|m| m.action)
    }

    /// Sample an action according to the GTO mixed strategy frequencies.
    pub fn sample_gto_action(&self, u: f64) -> Option<Action> {
        if self.moves.is_empty() {
            return None;
        }
        let mut acc = 0.0;
        for m in &self.moves {
            acc += m.gto_frequency;
            if u <= acc {
                return Some(m.action);
            }
        }
        Some(self.moves[0].action)
    }

    pub fn to_json(&self) -> Json {
        let moves_json: Vec<Json> = self
            .moves
            .iter()
            .map(|m| {
                Json::obj(vec![
                    ("action", action_to_json(m.action)),
                    ("gto_frequency", Json::Num(m.gto_frequency)),
                    ("ev_win_prob", Json::Num(m.ev_win_prob)),
                    ("delta_ev", Json::Num(m.delta_ev)),
                    (
                        "equity_4p",
                        Json::Arr(m.equity_4p.iter().map(|&v| Json::Num(v)).collect()),
                    ),
                    ("mcts_visits", Json::Num(m.mcts_visits as f64)),
                    ("regret", Json::Num(m.regret)),
                    (
                        "tags",
                        Json::Arr(m.tags.iter().map(|t| Json::Str(t.clone())).collect()),
                    ),
                ])
            })
            .collect();

        let pv_json: Vec<Json> = self
            .principal_variation
            .iter()
            .map(|&a| action_to_json(a))
            .collect();

        Json::obj(vec![
            ("solver_mode", Json::Str(self.solver_mode.clone())),
            ("using_neural_net", Json::Bool(self.using_neural_net)),
            (
                "neural_net_name",
                self.neural_net_name
                    .as_ref()
                    .map(|n| Json::Str(n.clone()))
                    .unwrap_or(Json::Null),
            ),
            ("elapsed_ms", Json::Num(self.elapsed_ms as f64)),
            ("total_simulations", Json::Num(self.total_simulations as f64)),
            ("cfr_iterations", Json::Num(self.cfr_iterations as f64)),
            ("endgame_exact", Json::Bool(self.endgame_exact)),
            ("forced_win", Json::Bool(self.forced_win)),
            ("epsilon_nash_gap", Json::Num(self.epsilon_nash_gap)),
            (
                "root_equity",
                Json::Arr(self.root_equity.iter().map(|&v| Json::Num(v)).collect()),
            ),
            ("principal_variation", Json::Arr(pv_json)),
            ("moves", Json::Arr(moves_json)),
            ("coach_summary", Json::Str(self.coach_summary.clone())),
            (
                "coach_reasons",
                Json::Arr(
                    self.coach_reasons
                        .iter()
                        .map(|r| Json::Str(r.clone()))
                        .collect(),
                ),
            ),
        ])
    }
}

pub fn solve_hybrid(
    state: &GameState,
    model: Option<&NeuralModel>,
    config: &SolveConfig,
) -> SolveReport {
    let start = Instant::now();
    let p0 = state.current_player;
    let legal = legal_actions(state);

    if state.is_terminal() || legal.is_empty() {
        return SolveReport {
            solver_mode: "Terminal".into(),
            using_neural_net: model.is_some(),
            neural_net_name: model.map(|m| m.name.clone()),
            elapsed_ms: 0,
            total_simulations: 0,
            cfr_iterations: 0,
            endgame_exact: true,
            forced_win: false,
            epsilon_nash_gap: 0.0,
            root_equity: state.terminal_payoffs(),
            principal_variation: Vec::new(),
            moves: Vec::new(),
            coach_summary: "Game over.".into(),
            coach_reasons: Vec::new(),
        };
    }

    // 1. Check Exact / Near-Exact Endgame Solver first when near victory
    // Use full 18,000-node budget & fast exact heuristic cutoff so neural search is never handicapped in endgames!
    if config.use_endgame_solver && should_use_endgame_solver(state) {
        let depth = if state.final_round { 5 } else { 4 };
        let dets = if state.final_round { 4 } else { 6 };
        let budget = 18_000;
        if let Some(eg) = solve_endgame(state, None, depth, dets, budget, config.seed) {
            // Convert Endgame action values into ActionStats so 4p RM+ CFR still computes clean mixed GTO frequencies on ties!
            let pseudo_stats: Vec<ActionStats> = eg
                .action_values
                .iter()
                .map(|&(a, q)| ActionStats {
                    action: a,
                    visits: ((q[p0] * 1000.0) as usize).max(1),
                    q_values: q,
                    prior: 1.0 / (eg.action_values.len() as f64),
                })
                .collect();

            let best_ev = eg.action_values[0].1[p0];
            // If exact forced win or strict endgame separation, build pure/near-pure GTO directly from Max^n values
            let mut moves = Vec::with_capacity(eg.action_values.len());
            let mut freqs = vec![0.0f64; eg.action_values.len()];
            let mut sum_f = 0.0;
            for (i, &(_, q)) in eg.action_values.iter().enumerate() {
                let gap = best_ev - q[p0];
                if gap <= 0.015 {
                    let w = (-gap * 120.0).exp();
                    freqs[i] = w;
                    sum_f += w;
                }
            }
            if sum_f > 0.0 {
                for f in &mut freqs {
                    *f /= sum_f;
                }
            } else {
                freqs[0] = 1.0;
            }

            let mut root_eq = [0.0; NUM_PLAYERS];
            for (i, &(act, q)) in eg.action_values.iter().enumerate() {
                for p in 0..NUM_PLAYERS {
                    root_eq[p] += freqs[i] * q[p];
                }
                let mut tags = strategic_tags(state, act);
                if q[p0] >= 0.995 {
                    tags.insert(0, "Forced Win".into());
                } else if i == 0 && eg.is_exact {
                    tags.insert(0, "Exact Optimal".into());
                }
                moves.push(SolvedMove {
                    action: act,
                    gto_frequency: freqs[i],
                    ev_win_prob: q[p0],
                    delta_ev: q[p0] - best_ev,
                    equity_4p: q,
                    mcts_visits: pseudo_stats[i].visits,
                    regret: (q[p0] - root_eq[p0]).max(0.0),
                    tags,
                });
            }

            let mode_label = if eg.is_exact {
                format!("Exact Max^n Endgame (d={})", eg.depth_searched)
            } else {
                format!(
                    "PIMC-Max^n Endgame ({} dets, d={})",
                    eg.determinizations, eg.depth_searched
                )
            };

            let (coach_summary, coach_reasons) = build_coach_explanation(state, &moves, eg.forced_win);

            return SolveReport {
                solver_mode: mode_label,
                using_neural_net: model.is_some(),
                neural_net_name: model.map(|m| m.name.clone()),
                elapsed_ms: start.elapsed().as_millis() as u64,
                total_simulations: eg.nodes_visited,
                cfr_iterations: 0,
                endgame_exact: eg.is_exact,
                forced_win: eg.forced_win,
                epsilon_nash_gap: (best_ev - root_eq[p0]).max(0.0),
                root_equity: root_eq,
                principal_variation: vec![eg.best_action],
                moves,
                coach_summary,
                coach_reasons,
            };
        }
    }

    // 2. General Game: Multi-threaded SO-ISMCTS + 4-Player Subgame RM+ CFR Refinement
    // Equalized rollout depth & weight (14 / 0.40) so neural + heuristic comparisons are 100% fair!
    let mcts_cfg = IsMctsConfig {
        simulations: config.simulations,
        c_puct: 1.45,
        rollout_depth: 14,
        rollout_weight: 0.40,
        threads: config.threads,
        seed: config.seed,
    };
    let mcts = run_ismcts(state, model, &mcts_cfg);
    let cfr = refine_with_4p_cfr(state, &mcts.actions, model, config.cfr_iterations, config.seed);

    let visits_map: std::collections::HashMap<Action, usize> = mcts
        .actions
        .iter()
        .map(|a| (a.action, a.visits))
        .collect();

    let moves: Vec<SolvedMove> = cfr
        .actions
        .into_iter()
        .map(|ca| SolvedMove {
            action: ca.action,
            gto_frequency: ca.gto_frequency,
            ev_win_prob: ca.ev_win_prob,
            delta_ev: ca.delta_ev,
            equity_4p: ca.equity_4p,
            mcts_visits: *visits_map.get(&ca.action).unwrap_or(&0),
            regret: ca.regret,
            tags: strategic_tags(state, ca.action),
        })
        .collect();

    let mode = if model.is_some() {
        "Neural IS-MCTS + 4p RM+ CFR".to_string()
    } else {
        "Hybrid IS-MCTS + 4p RM+ CFR".to_string()
    };

    let (coach_summary, coach_reasons) = build_coach_explanation(state, &moves, false);

    SolveReport {
        solver_mode: mode,
        using_neural_net: model.is_some(),
        neural_net_name: model.map(|m| m.name.clone()),
        elapsed_ms: start.elapsed().as_millis() as u64,
        total_simulations: mcts.total_simulations,
        cfr_iterations: cfr.iterations,
        endgame_exact: false,
        forced_win: false,
        epsilon_nash_gap: cfr.epsilon_nash_gap,
        root_equity: cfr.root_equity,
        principal_variation: mcts.principal_variation,
        moves,
        coach_summary,
        coach_reasons,
    }
}

/// Produces plain-English ML Coach guidance explaining WHAT to play and WHY on the current turn.
fn build_coach_explanation(
    state: &GameState,
    moves: &[SolvedMove],
    forced_win: bool,
) -> (String, Vec<String>) {
    let top = match moves.first() {
        Some(m) => m,
        None => return ("No legal moves.".into(), Vec::new()),
    };

    let p = state.current_player;
    let pl = &state.players[p];
    let mut reasons = Vec::new();

    let headline = if forced_win {
        format!("Forced Win: {}", top.action.describe())
    } else if top.gto_frequency >= 0.85 {
        format!("Pure Best Play: {}", top.action.describe())
    } else {
        format!(
            "Top GTO Line: {} ({:.0}% freq)",
            top.action.describe(),
            top.gto_frequency * 100.0
        )
    };

    // Action-specific strategic explanation
    match top.action {
        Action::TakeDistinct(mask) => {
            // Find the best visible or reserved card whose deficit drops most from these gems
            let mut best_target: Option<(String, u8, u8, u8)> = None; // (name, pts, old_def, new_def)
            let mut pl_after = pl.clone();
            for c in 0..5 {
                if (mask & (1 << c)) != 0 {
                    pl_after.gems[c] += 1;
                }
            }
            for (r_idx, rc) in pl.reserved.iter().enumerate() {
                let card = card_by_id(rc.card_id);
                let old_d = card_token_deficit(pl, card, state.expansions.trading_posts);
                let new_d = card_token_deficit(&pl_after, card, state.expansions.trading_posts);
                if new_d < old_d {
                    let gain = (old_d - new_d) as u16 * 10 + card.points as u16 * 5;
                    let best_gain = best_target
                        .as_ref()
                        .map(|(_, pts, od, nd)| (*od - *nd) as u16 * 10 + *pts as u16 * 5)
                        .unwrap_or(0);
                    if gain > best_gain {
                        best_target = Some((format!("Reserved #{}", r_idx + 1), card.points, old_d, new_d));
                    }
                }
            }
            for slot in 0..18 {
                if let Some(cid) = state.board[slot].card_id {
                    if let Some(o) = state.board[slot].stronghold_owner {
                        if o as usize != p {
                            continue;
                        }
                    }
                    let card = card_by_id(cid);
                    let old_d = card_token_deficit(pl, card, state.expansions.trading_posts);
                    let new_d = card_token_deficit(&pl_after, card, state.expansions.trading_posts);
                    if new_d < old_d && new_d <= 3 {
                        let gain = (old_d - new_d) as u16 * 10 + card.points as u16 * 4 + (3 - new_d) as u16 * 3;
                        let best_gain = best_target
                            .as_ref()
                            .map(|(_, pts, od, nd)| (*od - *nd) as u16 * 10 + *pts as u16 * 4 + (3 - *nd.min(&3)) as u16 * 3)
                            .unwrap_or(0);
                        if gain > best_gain {
                            let label = if slot % 6 >= 4 {
                                format!("O{}-{}", slot / 6 + 1, slot % 6 - 3)
                            } else {
                                format!("T{}-{}", slot / 6 + 1, slot % 6 + 1)
                            };
                            best_target = Some((label, card.points, old_d, new_d));
                        }
                    }
                }
            }
            if let Some((lbl, pts, old_d, new_d)) = best_target {
                if new_d == 0 {
                    reasons.push(format!(
                        "Sets up an immediate buy on {} ({} VP) next turn.",
                        lbl, pts
                    ));
                } else {
                    reasons.push(format!(
                        "Accelerates toward {} ({} VP), cutting gem deficit from {} to {}.",
                        lbl, pts, old_d, new_d
                    ));
                }
            } else {
                reasons.push("Maximizes gem flexibility across high-value Tier 1–3 targets without hitting the 10-token cap.".into());
            }
        }
        Action::TakeTwo(c) => {
            let cname = crate::types::Color::from_usize(c as usize).unwrap().name();
            if state.expansions.trading_posts && pl.has_tp(TradingPost::ExtraGemOnTake2) {
                reasons.push(format!(
                    "Triggers your Trading Post power: takes 2 {} PLUS a free bonus gem of another color!",
                    cname
                ));
            } else {
                reasons.push(format!(
                    "Concentrates {} tokens to quickly afford mono-color / heavy-{} cards while depleting the stack below 4.",
                    cname, cname
                ));
            }
        }
        Action::BuyVisible { slot, .. } => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                let bonus_txt = card
                    .bonus_color
                    .map(|c| format!("+{} permanent {}", card.bonus_count, c.name()))
                    .unwrap_or_else(|| "Orient special power".into());
                reasons.push(format!(
                    "Converts temporary gems into +{} VP and {}, permanently discounting future buys.",
                    card.points, bonus_txt
                ));
            }
        }
        Action::BuyReserved { idx, .. } => {
            if let Some(rc) = pl.reserved.get(idx as usize) {
                let card = card_by_id(rc.card_id);
                reasons.push(format!(
                    "Cashes in your reserved card for +{} VP and frees up a reserve slot.",
                    card.points
                ));
            }
        }
        Action::ReserveVisible(slot) => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                let mut blocked_seats = Vec::new();
                for opp in 0..NUM_PLAYERS {
                    if opp != p
                        && card_token_deficit(&state.players[opp], card, state.expansions.trading_posts) <= 2
                    {
                        blocked_seats.push(format!("P{}", opp + 1));
                    }
                }
                if !blocked_seats.is_empty() {
                    reasons.push(format!(
                        "Secures a high-value {} VP card while blocking {} from grabbing it.",
                        card.points,
                        blocked_seats.join("/")
                    ));
                } else {
                    reasons.push(format!(
                        "Locks down a {} VP target and grabs a Gold wild token from the bank.",
                        card.points
                    ));
                }
            }
        }
        Action::ConquestBuy { .. } => {
            reasons.push("Executes your 3/3 Strongholds Conquest for a free bonus purchase this turn!".into());
        }
        Action::PlaceStronghold(slot) => {
            if state.board[slot as usize].stronghold_owner == Some(p as u8)
                && state.board[slot as usize].stronghold_count == 2
            {
                reasons.push("Places your 3rd tower to immediately unlock a Conquest bonus buy!".into());
            } else {
                reasons.push("Locks this card exclusively for you so opponents cannot buy or reserve it.".into());
            }
        }
        Action::RemoveStronghold(_) => {
            reasons.push("Strips an opponent's Stronghold lock to disrupt their Conquest setup.".into());
        }
        _ => {
            reasons.push(format!(
                "Highest equilibrium win equity ({:.1}%) for Player {}.",
                top.ev_win_prob * 100.0,
                p + 1
            ));
        }
    }

    // Add strategic tag highlights (Noble, City, Trading Post, Final Round)
    if !top.tags.is_empty() {
        reasons.push(format!("Key upside: {}.", top.tags.join(" • ")));
    }

    // Compare against 2nd-best move (pure dominance vs GTO mix!)
    if let Some(second) = moves.get(1) {
        let gap_pct = (top.ev_win_prob - second.ev_win_prob) * 100.0;
        if gap_pct >= 2.5 {
            reasons.push(format!(
                "Clear edge: +{:.1}% win equity ahead of #2 ({}).",
                gap_pct,
                second.action.describe()
            ));
        } else if second.gto_frequency >= 0.05 {
            reasons.push(format!(
                "Close spot — GTO mixes with {} ({:.0}%, {:.1}% ΔEV) to stay unexploitable.",
                second.action.describe(),
                second.gto_frequency * 100.0,
                second.delta_ev * 100.0
            ));
        }
    }

    (headline, reasons)
}

/// Generates concise human-readable strategic explanation tags for an action in `state`.
pub fn strategic_tags(state: &GameState, action: Action) -> Vec<String> {
    let mut tags = Vec::new();
    let p = state.current_player;
    let pl = &state.players[p];

    match action {
        Action::BuyVisible { slot, .. } => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                if card.points >= 3 {
                    tags.push(format!("+{} VP Burst", card.points));
                }
                match card.power {
                    OrientPower::Cascade2 => tags.push("Orient T2 Cascade".into()),
                    OrientPower::SatchelCascade1 => tags.push("Satchel + T1 Cascade".into()),
                    OrientPower::DoubleBonus => tags.push("2x Engine Bonus".into()),
                    OrientPower::ReserveNoble => tags.push("Reserves Noble".into()),
                    OrientPower::DoubleGold => tags.push("+2 Wild Voucher".into()),
                    OrientPower::DiscardBonuses(_) => tags.push("Sacrifice for 3 VP".into()),
                    OrientPower::Satchel => tags.push("Wild Satchel Bonus".into()),
                    OrientPower::None => {}
                }
            }
        }
        Action::BuyReserved { idx, .. } => {
            if let Some(rc) = pl.reserved.get(idx as usize) {
                let card = card_by_id(rc.card_id);
                if card.points >= 3 {
                    tags.push(format!("Cashes Reserved (+{} VP)", card.points));
                }
            }
        }
        Action::ReserveVisible(slot) => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                let mut blocks_opp = false;
                for opp in 0..NUM_PLAYERS {
                    if opp != p
                        && card_token_deficit(
                            &state.players[opp],
                            card,
                            state.expansions.trading_posts,
                        ) <= 1
                    {
                        blocks_opp = true;
                        break;
                    }
                }
                if blocks_opp {
                    tags.push("Blocks Opponent Buy".into());
                }
                if state.bank_gold > 0 {
                    if state.expansions.trading_posts && pl.has_tp(TradingPost::GoldWorthTwo) {
                        tags.push("+1 Gold (Worth 2!)".into());
                    } else {
                        tags.push("+1 Gold Wild".into());
                    }
                }
            }
        }
        Action::TakeTwo(_) => {
            if state.expansions.trading_posts && pl.has_tp(TradingPost::ExtraGemOnTake2) {
                tags.push("Trading Post +1 Bonus Gem".into());
            }
        }
        Action::PlaceStronghold(slot) => {
            let s = slot as usize;
            if state.board[s].stronghold_owner == Some(p as u8)
                && state.board[s].stronghold_count == 2
            {
                tags.push("Triggers 3/3 Conquest!".into());
            } else {
                tags.push("Locks Card".into());
            }
        }
        Action::RemoveStronghold(_) => {
            tags.push("Breaks Opponent Lock".into());
        }
        Action::ConquestBuy { .. } => {
            tags.push("Conquest Bonus Buy!".into());
        }
        _ => {}
    }

    // Look 1 step ahead for Noble/City/Trading Post/Endgame trigger tags
    let mut next = state.clone();
    if apply_action(&mut next, action).is_ok() {
        let next_pl = &next.players[p];
        if next_pl.nobles.len() > pl.nobles.len() {
            tags.push("Claims Noble (+3 VP)".into());
        }
        if next_pl.claimed_city.is_some() && pl.claimed_city.is_none() {
            if let Some(cid) = next_pl.claimed_city {
                tags.push(format!("Claims City: {}", city_by_id(cid).name));
            }
        }
        if next_pl.trading_posts_mask != pl.trading_posts_mask {
            tags.push("Unlocks Trading Post".into());
        }
        if !state.final_round && next.final_round {
            if state.expansions.cities {
                tags.push("Triggers Final Round".into());
            } else if next_pl.total_points() >= STANDARD_WIN_POINTS {
                tags.push("Hits 15+ VP (Final Round)".into());
            }
        }
        // Check if purchase brings player 1 bonus away from a noble
        if !state.expansions.cities
            && next_pl.nobles.len() == pl.nobles.len()
            && next_pl.total_bonuses() > pl.total_bonuses()
        {
            for &nid in &next.nobles {
                let n = noble_by_id(nid);
                let dist: u8 = (0..5)
                    .map(|c| n.req[c].saturating_sub(next_pl.bonuses[c]))
                    .sum();
                if dist == 1 {
                    tags.push("1 Away from Noble".into());
                    break;
                }
            }
        }
    }

    tags
}
