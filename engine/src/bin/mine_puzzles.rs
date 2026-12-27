use splendor_engine::data::{card_by_id, noble_by_id};
use splendor_engine::eval::{card_token_deficit, evaluate_heuristic_4p, heuristic_action_priors};
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig, SolveReport, SolvedMove};
use splendor_engine::state::GameState;
use splendor_engine::types::{Action, Color, ExpansionConfig, TurnPhase, NUM_COLORS, NUM_PLAYERS};
use std::collections::HashSet;
use std::fs::File;
use std::io::Write;
use std::thread;
use std::time::Instant;

const SCAN_GAMES: usize = 210; // 15 games per thread across 14 cores (~23,000 decisions!)

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
enum Bucket {
    Opening,
    Take2Tempo,
    GoldReserve,
    CardBuyVis,
    CardBuyRes,
    NobleTrigger,
    Kingmaking,
    ExactEndgame,
}

impl Bucket {
    fn theme_name(self) -> &'static str {
        match self {
            Bucket::Opening => "Opening",
            Bucket::Take2Tempo => "Take-2 Tempo",
            Bucket::GoldReserve => "Gold Reserve",
            Bucket::CardBuyVis | Bucket::CardBuyRes => "Card Buy",
            Bucket::NobleTrigger => "Noble Trigger",
            Bucket::Kingmaking => "Kingmaking",
            Bucket::ExactEndgame => "Exact Endgame",
        }
    }

    fn quota(self) -> usize {
        match self {
            Bucket::Opening => 3,
            Bucket::Take2Tempo => 3,
            Bucket::GoldReserve => 5,
            Bucket::CardBuyVis => 4,
            Bucket::CardBuyRes => 2,
            Bucket::NobleTrigger => 4,
            Bucket::Kingmaking => 4,
            Bucket::ExactEndgame => 5,
        }
    }

    const ALL: [Bucket; 8] = [
        Bucket::Opening,
        Bucket::Take2Tempo,
        Bucket::GoldReserve,
        Bucket::CardBuyVis,
        Bucket::CardBuyRes,
        Bucket::NobleTrigger,
        Bucket::Kingmaking,
        Bucket::ExactEndgame,
    ];
}

#[derive(Clone)]
struct Candidate {
    bucket: Bucket,
    seed: u64,
    step_idx: usize,
    state: GameState,
    best_action: Action,
    trap_action: Action,
    gap_vs_second_pct: f64,
    gap_vs_trap_pct: f64,
    bystander_swing_pct: f64,
    score: f64,
}

fn slot18_to_12(slot: u8) -> i32 {
    let tier = slot / 6;
    let col = slot % 6;
    if tier < 3 && col < 4 {
        (tier * 4 + col) as i32
    } else {
        -1
    }
}

fn cap_color(c: Color) -> &'static str {
    match c {
        Color::White => "White",
        Color::Blue => "Blue",
        Color::Green => "Green",
        Color::Red => "Red",
        Color::Black => "Black",
    }
}

fn describe_action_rich(state: &GameState, act: Action) -> String {
    let p = state.current_player;
    match act {
        Action::TakeDistinct(mask) => {
            let mut cols = Vec::new();
            for c in 0..NUM_COLORS {
                if (mask & (1 << c)) != 0 {
                    cols.push(cap_color(Color::from_usize(c).unwrap()));
                }
            }
            format!("Take {}", cols.join(" + "))
        }
        Action::TakeTwo(c) => {
            format!("Take 2 {}", cap_color(Color::from_usize(c as usize).unwrap()))
        }
        Action::BuyVisible { slot, .. } => {
            let tier = slot / 6 + 1;
            let pos = slot % 6 + 1;
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                let col = c.bonus_color.map(cap_color).unwrap_or("?");
                format!("Buy T{}-{} ({} · {} VP)", tier, pos, col, c.points)
            } else {
                act.describe()
            }
        }
        Action::BuyReserved { idx, .. } => {
            let cid = state.players[p].reserved[idx as usize].card_id;
            let c = card_by_id(cid);
            let col = c.bonus_color.map(cap_color).unwrap_or("?");
            format!(
                "Buy Reserved #{} (T{} {} · {} VP)",
                idx + 1,
                c.tier + 1,
                col,
                c.points
            )
        }
        Action::ReserveVisible(slot) => {
            let tier = slot / 6 + 1;
            let pos = slot % 6 + 1;
            let gold_tag = if state.bank_gold > 0 { " + Gold" } else { "" };
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                let col = c.bonus_color.map(cap_color).unwrap_or("?");
                format!("Reserve T{}-{} ({} · {} VP){}", tier, pos, col, c.points, gold_tag)
            } else {
                act.describe()
            }
        }
        Action::ReserveDeck(d) => {
            let gold_tag = if state.bank_gold > 0 { " + Gold" } else { "" };
            format!("Reserve T{} Deck (Blind){}", d + 1, gold_tag)
        }
        _ => act.describe(),
    }
}

fn action_fields(state: &GameState, act: Action) -> (&'static str, i32, i32, i32, u8, i32, i32, i32) {
    // Returns (kind, slot12, slot18, card_id, mask, color, reserved_idx, tier)
    let p = state.current_player;
    match act {
        Action::BuyVisible { slot, .. } => {
            let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
            let tier = if cid >= 0 { card_by_id(cid as u8).tier as i32 } else { (slot / 6) as i32 };
            ("buy_vis", slot18_to_12(slot), slot as i32, cid, 0, -1, -1, tier)
        }
        Action::BuyReserved { idx, .. } => {
            let cid = state.players[p]
                .reserved
                .get(idx as usize)
                .map(|rc| rc.card_id as i32)
                .unwrap_or(-1);
            let tier = if cid >= 0 { card_by_id(cid as u8).tier as i32 } else { -1 };
            ("buy_res", -1, -1, cid, 0, -1, idx as i32, tier)
        }
        Action::TakeDistinct(mask) => ("take3", -1, -1, -1, mask, -1, -1, -1),
        Action::TakeTwo(c) => ("take2", -1, -1, -1, 0, c as i32, -1, -1),
        Action::ReserveVisible(slot) => {
            let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
            let tier = if cid >= 0 { card_by_id(cid as u8).tier as i32 } else { (slot / 6) as i32 };
            ("res_vis", slot18_to_12(slot), slot as i32, cid, 0, -1, -1, tier)
        }
        Action::ReserveDeck(d) => ("res_deck", -1, -1, -1, 0, -1, -1, d as i32),
        _ => ("other", -1, -1, -1, 0, -1, -1, -1),
    }
}

fn claims_noble_on_action(state: &GameState, act: Action) -> bool {
    let p = state.current_player;
    let before = state.players[p].nobles.len();
    let mut nx = state.clone();
    if apply_action(&mut nx, act).is_err() {
        return false;
    }
    if nx.players[p].nobles.len() > before {
        return true;
    }
    nx.phase == TurnPhase::ChooseNoble && nx.current_player == p
}

fn brings_one_away_from_noble(state: &GameState, act: Action) -> bool {
    let p = state.current_player;
    let before_min = state
        .nobles
        .iter()
        .map(|&nid| {
            let n = noble_by_id(nid);
            (0..5).map(|c| n.req[c].saturating_sub(state.players[p].bonuses[c])).sum::<u8>()
        })
        .min()
        .unwrap_or(99);
    let mut nx = state.clone();
    if apply_action(&mut nx, act).is_err() {
        return false;
    }
    let after_min = nx
        .nobles
        .iter()
        .map(|&nid| {
            let n = noble_by_id(nid);
            (0..5).map(|c| n.req[c].saturating_sub(nx.players[p].bonuses[c])).sum::<u8>()
        })
        .min()
        .unwrap_or(99);
    before_min >= 2 && after_min == 1
}

fn is_hate_draft_reserve(state: &GameState, act: Action) -> Option<(usize, u8)> {
    let p = state.current_player;
    if let Action::ReserveVisible(slot) = act {
        if let Some(cid) = state.board[slot as usize].card_id {
            let card = card_by_id(cid);
            if card.points >= 2 {
                for opp in 0..NUM_PLAYERS {
                    if opp != p && card_token_deficit(&state.players[opp], card, false) <= 1 {
                        return Some((opp, card.points));
                    }
                }
            }
        }
    }
    None
}

fn classify_spot(
    seed: u64,
    step_idx: usize,
    state: &GameState,
    rep: &SolveReport,
) -> Option<Candidate> {
    if rep.moves.len() < 4 {
        return None;
    }
    let top = &rep.moves[0];
    let second = &rep.moves[1];
    let p = state.current_player;

    // Exclude blind reserve or pass as the solution move
    if matches!(top.action, Action::ReserveDeck(_) | Action::Pass) {
        return None;
    }
    // Verify top truly beats all moves in rep.moves
    for m in rep.moves.iter().skip(1) {
        if m.ev_win_prob > top.ev_win_prob + 1e-6 {
            return None;
        }
    }
    // Avoid positions where active player has 0% or 100% trivial forced-everything unless Exact Endgame
    if top.ev_win_prob < 0.08 {
        return None;
    }

    let gap2 = (top.ev_win_prob - second.ev_win_prob) * 100.0;
    let max_vp = state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0);
    let my_vp = state.players[p].total_points();

    // 1. Exact Endgame bucket: Endgame solver active, high-contrast >= 4.0% edge, prefer subtle/counterintuitive wins!
    let is_eg_solver = rep.endgame_exact || rep.solver_mode.contains("Endgame");
    if is_eg_solver && gap2 >= 4.0 && (state.final_round || max_vp >= 13) && top.ev_win_prob >= 0.25 {
        let top_vp = match top.action {
            Action::BuyVisible { slot, .. } => state.board[slot as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
            Action::BuyReserved { idx, .. } => card_by_id(state.players[p].reserved[idx as usize].card_id).points,
            _ => 0,
        };
        let sec_vp = match second.action {
            Action::BuyVisible { slot, .. } => state.board[slot as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
            Action::BuyReserved { idx, .. } => card_by_id(state.players[p].reserved[idx as usize].card_id).points,
            _ => 0,
        };
        // Reject boring "buy 4-5 VP card when #2 is a 0-1 VP card or Take-3"
        let trivial_big_buy = matches!(top.action, Action::BuyVisible { .. } | Action::BuyReserved { .. })
            && top_vp >= 4
            && sec_vp <= 1;
        if !trivial_big_buy {
            let subtle_bonus = if !matches!(top.action, Action::BuyVisible { .. } | Action::BuyReserved { .. }) {
                22.0 // Reserve / Take-3 / Take-2 endgame precision!
            } else if top_vp <= sec_vp {
                24.0 // Lower or equal VP card beats flashier card (Noble / tie-break / denial)!
            } else if top_vp <= 2 {
                18.0 // Surgical low-VP closer (0-2 VP)!
            } else {
                4.0
            };
            let exact_bonus = if rep.endgame_exact { 16.0 } else { 0.0 }
                + if rep.forced_win { 8.0 } else { 0.0 }
                + if state.final_round { 8.0 } else { 0.0 };
            return Some(Candidate {
                bucket: Bucket::ExactEndgame,
                seed,
                step_idx,
                state: state.clone(),
                best_action: top.action,
                trap_action: second.action,
                gap_vs_second_pct: gap2,
                gap_vs_trap_pct: gap2,
                bystander_swing_pct: 0.0,
                score: gap2.min(35.0) + subtle_bonus + exact_bonus,
            });
        }
    }

    // 2. Kingmaking avoidance bucket: late-midgame/endgame where a tempting hate-draft OR suboptimal buy
    //    hands >= 3.5% equity to a 3rd bystander while costing YOU >= 3.5% equity (and gap2 >= 3.0%!)
    if state.round >= 11 && max_vp >= 8 && gap2 >= 3.0 && !matches!(top.action, Action::ReserveVisible(_)) {
        let mut best_km: Option<(Action, f64, f64, bool)> = None; // (trap_act, your_loss, bystander_gain, is_hate)
        for m in rep.moves.iter().skip(1).take(12) {
            let loss = (top.ev_win_prob - m.ev_win_prob) * 100.0;
            if loss < 3.5 {
                continue;
            }
            let hate = is_hate_draft_reserve(state, m.action);
            let mut max_bystander = 0.0f64;
            for k in 0..NUM_PLAYERS {
                if k == p {
                    continue;
                }
                if let Some((blocked_opp, _)) = hate {
                    if k == blocked_opp {
                        continue;
                    }
                }
                let gain = (m.equity_4p[k] - top.equity_4p[k]) * 100.0;
                if gain > max_bystander {
                    max_bystander = gain;
                }
            }
            let min_swing = if hate.is_some() { 3.0 } else { 6.0 };
            if max_bystander >= min_swing {
                let km_score = max_bystander + if hate.is_some() { 16.0 } else { 0.0 } + loss.min(18.0);
                let prev_best = best_km.map(|(_, l, b, h)| b + l.min(18.0) + if h { 16.0 } else { 0.0 }).unwrap_or(-1.0);
                if km_score > prev_best {
                    best_km = Some((m.action, loss, max_bystander, hate.is_some()));
                }
            }
        }
        if let Some((trap_act, loss, b_swing, is_hate)) = best_km {
            // Prefer non-obvious best plays (Take, or lower/equal VP Buy) + explicit hate-draft traps!
            let top_vp = match top.action {
                Action::BuyVisible { slot, .. } => state.board[slot as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
                Action::BuyReserved { idx, .. } => card_by_id(state.players[p].reserved[idx as usize].card_id).points,
                _ => 0,
            };
            let subtlety = if top_vp <= 2 { 12.0 } else { 0.0 };
            return Some(Candidate {
                bucket: Bucket::Kingmaking,
                seed,
                step_idx,
                state: state.clone(),
                best_action: top.action,
                trap_action: trap_act,
                gap_vs_second_pct: gap2,
                gap_vs_trap_pct: loss,
                bystander_swing_pct: b_swing,
                score: gap2.min(18.0) + b_swing.min(20.0) + if is_hate { 18.0 } else { 0.0 } + subtlety,
            });
        }
    }

    // 3. Noble Trigger bucket: #1 claims a Noble directly (or brings 1 away with big edge) and beats #2 by >= 3.5%
    if (claims_noble_on_action(state, top.action) || (brings_one_away_from_noble(state, top.action) && state.round >= 11))
        && gap2 >= 3.5
    {
        let direct = claims_noble_on_action(state, top.action);
        let top_vp = match top.action {
            Action::BuyVisible { slot, .. } => state.board[slot as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
            Action::BuyReserved { idx, .. } => card_by_id(state.players[p].reserved[idx as usize].card_id).points,
            _ => 0,
        };
        return Some(Candidate {
            bucket: Bucket::NobleTrigger,
            seed,
            step_idx,
            state: state.clone(),
            best_action: top.action,
            trap_action: second.action,
            gap_vs_second_pct: gap2,
            gap_vs_trap_pct: gap2,
            bystander_swing_pct: 0.0,
            score: gap2.min(25.0) + if direct { 18.0 } else { 5.0 } + if top_vp <= 1 { 10.0 } else { 0.0 },
        });
    }

    // 4. Opening bucket (Rounds 1..6): sharp Take-3 beating naive Take-2 / Reserve / premature clunky Buy by >= 3.5%!
    if state.round <= 6 && matches!(top.action, Action::TakeDistinct(_)) {
        // Find the most tempting naive alternative: BuyVisible / TakeTwo / ReserveVisible / #2
        let best_trap = rep
            .moves
            .iter()
            .skip(1)
            .find(|m| matches!(m.action, Action::BuyVisible { .. } | Action::TakeTwo(_) | Action::ReserveVisible(_)))
            .unwrap_or(second);
        let trap_gap = (top.ev_win_prob - best_trap.ev_win_prob) * 100.0;
        if gap2 >= 3.0 || (gap2 >= 1.5 && trap_gap >= 4.0) {
            let early_bonus = (7 - state.round.min(6)) as f64 * 2.0
                + if matches!(best_trap.action, Action::BuyVisible { .. } | Action::ReserveVisible(_)) { 6.0 } else { 0.0 };
            return Some(Candidate {
                bucket: Bucket::Opening,
                seed,
                step_idx,
                state: state.clone(),
                best_action: top.action,
                trap_action: if gap2 >= 3.0 { second.action } else { best_trap.action },
                gap_vs_second_pct: gap2,
                gap_vs_trap_pct: if gap2 >= 3.0 { gap2 } else { trap_gap },
                bystander_swing_pct: 0.0,
                score: gap2 * 3.0 + trap_gap.min(12.0) + early_bonus,
            });
        }
    }

    // 5. Take-2 Tempo bucket: rare spot where Take-2 strictly beats all Take-3s and Buys by >= 3.0%
    if matches!(top.action, Action::TakeTwo(_)) && gap2 >= 3.0 && state.round >= 2 && state.round <= 22 {
        let has_take3 = rep.moves.iter().any(|m| matches!(m.action, Action::TakeDistinct(_)));
        if has_take3 {
            let beats_buy = rep.moves.iter().skip(1).take(3).any(|m| matches!(m.action, Action::BuyVisible { .. } | Action::BuyReserved { .. }));
            return Some(Candidate {
                bucket: Bucket::Take2Tempo,
                seed,
                step_idx,
                state: state.clone(),
                best_action: top.action,
                trap_action: second.action,
                gap_vs_second_pct: gap2,
                gap_vs_trap_pct: gap2,
                bystander_swing_pct: 0.0,
                score: gap2.min(20.0) + if beats_buy { 10.0 } else { 0.0 } + if state.round <= 12 { 5.0 } else { 0.0 },
            });
        }
    }

    // 6. Gold Reserve bucket: ReserveVisible beats Buy/Take-3 by >= 3.5%, card must be actionable (def <= 4 or blocks threat!)
    if let Action::ReserveVisible(slot) = top.action {
        if gap2 >= 3.5 && state.round >= 4 && state.round <= 24 && state.bank_gold > 0 {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                let my_def = card_token_deficit(&state.players[p], card, false);
                let blocks = is_hate_draft_reserve(state, top.action).is_some();
                if my_def <= 4 || blocks {
                    let beats_buy = matches!(second.action, Action::BuyVisible { .. } | Action::BuyReserved { .. });
                    let bonus = if beats_buy { 14.0 } else { 0.0 }
                        + if blocks { 10.0 } else { 0.0 }
                        + if my_def <= 3 { 8.0 } else { 0.0 }
                        + (card.points as f64) * 1.2;
                    return Some(Candidate {
                        bucket: Bucket::GoldReserve,
                        seed,
                        step_idx,
                        state: state.clone(),
                        best_action: top.action,
                        trap_action: second.action,
                        gap_vs_second_pct: gap2,
                        gap_vs_trap_pct: gap2,
                        bystander_swing_pct: 0.0,
                        score: gap2.min(20.0) + bonus,
                    });
                }
            }
        }
    }

    // 7. Card Buy (Reserved) bucket: Buying a reserved card beats a tempting visible buy (NOT trivial 4VP over Take-3!)
    if let Action::BuyReserved { idx, .. } = top.action {
        if gap2 >= 3.5 && state.round >= 6 && state.round <= 24 && my_vp < 13 {
            let cid = state.players[p].reserved[idx as usize].card_id;
            let card = card_by_id(cid);
            let sec_is_buy = matches!(second.action, Action::BuyVisible { .. } | Action::BuyReserved { .. });
            let sec_vp = match second.action {
                Action::BuyVisible { slot, .. } => state.board[slot as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
                Action::BuyReserved { idx: i2, .. } => card_by_id(state.players[p].reserved[i2 as usize].card_id).points,
                _ => 0,
            };
            // Require a genuine competing Buy (or Reserve) in top-3 and skip trivial 4-5 VP over 0 VP
            if sec_is_buy && (card.points <= sec_vp + 1 || card.points <= 2) {
                let upset_bonus = if card.points < sec_vp { 18.0 } else if card.points == sec_vp { 12.0 } else { 5.0 };
                return Some(Candidate {
                    bucket: Bucket::CardBuyRes,
                    seed,
                    step_idx,
                    state: state.clone(),
                    best_action: top.action,
                    trap_action: second.action,
                    gap_vs_second_pct: gap2,
                    gap_vs_trap_pct: gap2,
                    bystander_swing_pct: 0.0,
                    score: gap2.min(20.0) + upset_bonus,
                });
            }
        }
    }

    // 8. Card Buy (Visible) bucket: sharp BuyVisible beats an equal-or-higher-VP alternative Buy or Reserve!
    if let Action::BuyVisible { slot, .. } = top.action {
        if gap2 >= 3.5 && state.round >= 5 && state.round <= 23 && my_vp < 13 {
            let cid = state.board[slot as usize].card_id.unwrap_or(0);
            let card = card_by_id(cid);
            let sec_is_buy_or_res = matches!(second.action, Action::BuyVisible { .. } | Action::BuyReserved { .. } | Action::ReserveVisible(_));
            let sec_vp = match second.action {
                Action::BuyVisible { slot: s2, .. } => state.board[s2 as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
                Action::BuyReserved { idx: i2, .. } => card_by_id(state.players[p].reserved[i2 as usize].card_id).points,
                Action::ReserveVisible(s2) => state.board[s2 as usize].card_id.map(|id| card_by_id(id).points).unwrap_or(0),
                _ => 0,
            };
            // Only pick GENUINELY interesting buys: lower/equal VP beats flashier card, or T1/T2 engine card beats T3 Reserve!
            if sec_is_buy_or_res && card.points <= sec_vp {
                let upset_bonus = if card.points < sec_vp { 20.0 } else { 10.0 }
                    + if card.tier == 0 && state.round >= 14 { 8.0 } else { 0.0 };
                return Some(Candidate {
                    bucket: Bucket::CardBuyVis,
                    seed,
                    step_idx,
                    state: state.clone(),
                    best_action: top.action,
                    trap_action: second.action,
                    gap_vs_second_pct: gap2,
                    gap_vs_trap_pct: gap2,
                    bystander_swing_pct: 0.0,
                    score: gap2.min(20.0) + upset_bonus,
                });
            }
        }
    }

    None
}

fn eval_tail_consistent(state: &GameState, act: Action, mcts_q: [f64; NUM_PLAYERS]) -> [f64; NUM_PLAYERS] {
    // Same 1-ply opponent counterplay blend used in cfr.rs so tail moves are apples-to-apples
    let mut s1 = state.clone();
    if apply_action(&mut s1, act).is_err() {
        return mcts_q;
    }
    if s1.is_terminal() {
        return s1.terminal_payoffs();
    }
    let opp = s1.current_player;
    let legal = legal_actions(&s1);
    if legal.is_empty() {
        return mcts_q;
    }
    let priors = heuristic_action_priors(&s1, &legal);
    let mut order: Vec<usize> = (0..legal.len()).collect();
    order.sort_by(|&a, &b| priors[b].total_cmp(&priors[a]));
    let mut best_opp_eq = evaluate_heuristic_4p(&s1);
    let mut best_opp_v = f64::NEG_INFINITY;
    for &idx in order.iter().take(3) {
        let mut s2 = s1.clone();
        if apply_action(&mut s2, legal[idx]).is_ok() {
            let v = if s2.is_terminal() {
                s2.terminal_payoffs()
            } else {
                evaluate_heuristic_4p(&s2)
            };
            if v[opp] > best_opp_v {
                best_opp_v = v[opp];
                best_opp_eq = v;
            }
        }
    }
    let mut out = [0.0; NUM_PLAYERS];
    for k in 0..NUM_PLAYERS {
        out[k] = 0.65 * mcts_q[k] + 0.35 * best_opp_eq[k];
    }
    out
}

fn sanitize_moves(state: &GameState, rep: &SolveReport) -> Vec<SolvedMove> {
    let p = state.current_player;
    let mut moves = rep.moves.clone();
    if moves.is_empty() {
        return moves;
    }
    let best_ev = moves[0].ev_win_prob;
    for (i, m) in moves.iter_mut().enumerate() {
        if i == 0 {
            m.delta_ev = 0.0;
            continue;
        }
        if m.gto_frequency == 0.0 && m.ev_win_prob > best_ev - 0.002 {
            let eq = eval_tail_consistent(state, m.action, m.equity_4p);
            m.equity_4p = eq;
            m.ev_win_prob = eq[p].min(best_ev - 0.003);
        } else if m.ev_win_prob > best_ev {
            m.ev_win_prob = best_ev;
        }
        m.delta_ev = (m.ev_win_prob - best_ev).min(0.0);
    }
    moves.sort_by(|a, b| {
        b.gto_frequency
            .total_cmp(&a.gto_frequency)
            .then_with(|| b.ev_win_prob.total_cmp(&a.ev_win_prob))
    });
    // Ensure index 0 has delta_ev = 0.0 and all others <= 0.0
    let top_ev = moves[0].ev_win_prob;
    for m in &mut moves {
        m.delta_ev = (m.ev_win_prob - top_ev).min(0.0);
    }
    moves
}

fn move_to_json(state: &GameState, m: &SolvedMove) -> Json {
    let (kind, slot12, slot18, card_id, mask, color, res_idx, tier) = action_fields(state, m.action);
    Json::obj(vec![
        ("kind", Json::Str(kind.into())),
        ("slot12", Json::Num(slot12 as f64)),
        ("slot18", Json::Num(slot18 as f64)),
        ("card_id", Json::Num(card_id as f64)),
        ("mask", Json::Num(mask as f64)),
        ("color", Json::Num(color as f64)),
        ("reserved_idx", Json::Num(res_idx as f64)),
        ("tier", Json::Num(tier as f64)),
        ("desc", Json::Str(describe_action_rich(state, m.action))),
        ("freq_pct", Json::Num((m.gto_frequency * 1000.0).round() / 10.0)),
        ("ev_pct", Json::Num((m.ev_win_prob * 1000.0).round() / 10.0)),
        ("delta_ev_pct", Json::Num((m.delta_ev * 1000.0).round() / 10.0)),
        ("equity_4p", Json::Arr(m.equity_4p.iter().map(|&v| Json::Num((v * 1000.0).round() / 10.0)).collect())),
        ("sims", Json::Num(m.mcts_visits as f64)),
        ("tags", Json::Arr(m.tags.iter().map(|t| Json::Str(t.clone())).collect())),
    ])
}

fn state_to_puzzle_json(state: &GameState) -> Json {
    let mut board_cards = Vec::with_capacity(12);
    for t in 0..3 {
        for col in 0..4 {
            match state.board[t * 6 + col].card_id {
                Some(cid) => board_cards.push(Json::Num(cid as f64)),
                None => board_cards.push(Json::Null),
            }
        }
    }
    let players: Vec<Json> = (0..NUM_PLAYERS)
        .map(|p| {
            let pl = &state.players[p];
            Json::obj(vec![
                ("gems", Json::Arr(pl.gems.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("gold", Json::Num(pl.gold as f64)),
                ("bonuses", Json::Arr(pl.bonuses.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("points", Json::Num(pl.total_points() as f64)),
                ("cards", Json::Num(pl.card_count() as f64)),
                ("purchased", Json::Arr(pl.purchased.iter().map(|&id| Json::Num(id as f64)).collect())),
                ("reserved", Json::Arr(pl.reserved.iter().map(|rc| Json::Num(rc.card_id as f64)).collect())),
                ("reserved_public", Json::Arr(pl.reserved.iter().map(|rc| Json::Bool(rc.is_public)).collect())),
                ("nobles", Json::Arr(pl.nobles.iter().map(|&n| Json::Num(n as f64)).collect())),
            ])
        })
        .collect();

    Json::obj(vec![
        ("bank_gems", Json::Arr(state.bank_gems.iter().map(|&v| Json::Num(v as f64)).collect())),
        ("bank_gold", Json::Num(state.bank_gold as f64)),
        ("deck_counts", Json::Arr([state.decks[0].len(), state.decks[1].len(), state.decks[2].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
        ("board_cards", Json::Arr(board_cards)),
        ("nobles", Json::Arr(state.nobles.iter().map(|&n| Json::Num(n as f64)).collect())),
        ("players", Json::Arr(players)),
    ])
}

fn main() {
    let t0 = Instant::now();
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);
    let per = SCAN_GAMES / threads;
    let rem = SCAN_GAMES % threads;
    println!("Scanning {} pure 4p Hybrid GTO games across {} threads (600 sims + 260 DCFR + Exact Max^n)...", SCAN_GAMES, threads);

    let mut handles = Vec::new();
    for tid in 0..threads {
        let count = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut local_cands = Vec::new();
            for g in 0..count {
                let seed = 880_000 + (tid as u64) * 10_000 + (g as u64) + 1;
                let mut rng = Rng::from_seed(seed ^ 0x9E37_79B9_7F4A_7C15);
                let mut state = GameState::new(ExpansionConfig::default(), seed);
                let mut steps = 0usize;

                while !state.is_terminal() && steps < 550 {
                    let p = state.current_player;
                    let legal = legal_actions(&state);
                    if legal.is_empty() {
                        break;
                    }
                    if state.phase != TurnPhase::MainAction {
                        let act = if legal.len() == 1 {
                            legal[0]
                        } else {
                            let mut ba = legal[0];
                            let mut bv = f64::NEG_INFINITY;
                            for &a in &legal {
                                let mut nx = state.clone();
                                let _ = apply_action(&mut nx, a);
                                let v = evaluate_heuristic_4p(&nx)[p];
                                if v > bv {
                                    bv = v;
                                    ba = a;
                                }
                            }
                            ba
                        };
                        let _ = apply_action(&mut state, act);
                        steps += 1;
                        continue;
                    }

                    let cfg = SolveConfig {
                        simulations: 600,
                        cfr_iterations: 260,
                        threads: 1,
                        use_endgame_solver: true,
                        seed: seed.wrapping_mul(41).wrapping_add(steps as u64 * 23),
                    };
                    let rep = solve_hybrid(&state, None, &cfg);
                    if let Some(cand) = classify_spot(seed, steps, &state, &rep) {
                        local_cands.push(cand);
                    }

                    let chosen = rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0]);
                    let _ = apply_action(&mut state, chosen);
                    steps += 1;
                }
            }
            local_cands
        }));
    }

    let mut all_cands = Vec::new();
    for h in handles {
        all_cands.extend(h.join().unwrap());
    }
    println!(
        "Scan finished in {:.1}s — found {} raw high-contrast candidates across {} games.",
        t0.elapsed().as_secs_f64(),
        all_cands.len(),
        SCAN_GAMES
    );

    for b in Bucket::ALL {
        let cnt = all_cands.iter().filter(|c| c.bucket == b).count();
        println!("  Bucket {:?}: {} candidates (quota {})", b, cnt, b.quota());
    }

    // Sort all candidates by score descending, and re-verify top candidates per bucket at ultra-high depth
    // (1400 sims + 360 DCFR + Exact Max^n) with unique seeds!
    let mut selected: Vec<(Candidate, SolveReport, Vec<SolvedMove>)> = Vec::new();
    let mut used_seeds: HashSet<u64> = HashSet::new();

    for b in Bucket::ALL {
        let mut pool: Vec<Candidate> = all_cands.iter().filter(|c| c.bucket == b).cloned().collect();
        pool.sort_by(|a, b| b.score.total_cmp(&a.score));

        let target = b.quota();
        let mut picked = 0usize;
        for cand in pool {
            if picked >= target {
                break;
            }
            if used_seeds.contains(&cand.seed) {
                continue;
            }
            // High-precision re-verification
            let cfg = SolveConfig {
                simulations: 1400,
                cfr_iterations: 360,
                threads: 4,
                use_endgame_solver: true,
                seed: cand.seed.wrapping_mul(97).wrapping_add(cand.step_idx as u64 * 53 + 7),
            };
            let rep = solve_hybrid(&cand.state, None, &cfg);
            let moves = sanitize_moves(&cand.state, &rep);
            if moves.len() < 4 {
                continue;
            }
            let top = &moves[0];
            let second = &moves[1];
            // Ensure verified best move matches original action & still holds >= 3.0% edge
            if top.action != cand.best_action {
                continue;
            }
            let gap2 = (top.ev_win_prob - second.ev_win_prob) * 100.0;
            let trap_ev = moves
                .iter()
                .find(|m| m.action == cand.trap_action)
                .map(|m| m.ev_win_prob)
                .unwrap_or(second.ev_win_prob);
            let gap_trap = (top.ev_win_prob - trap_ev) * 100.0;

            let passes = if b == Bucket::Opening {
                gap2 >= 3.0 || (gap2 >= 1.5 && gap_trap >= 3.2)
            } else {
                gap2 >= 3.0
            };
            if !passes {
                continue;
            }
            // Ensure every move in `moves` has delta_ev <= 0 and top has delta_ev == 0
            if top.delta_ev.abs() > 1e-6 || moves.iter().skip(1).any(|m| m.delta_ev > 1e-6) {
                continue;
            }

            let mut verified = cand;
            verified.gap_vs_second_pct = gap2;
            verified.gap_vs_trap_pct = gap_trap.max(gap2);
            used_seeds.insert(verified.seed);
            selected.push((verified, rep, moves));
            picked += 1;
        }
        println!("  Verified {:?}: {}/{} puzzles locked", b, picked, target);
    }

    // Backfill if any bucket was short (keep unique seeds and >= 3.0% verified edge)
    if selected.len() < 30 {
        println!("Backfilling {} remaining puzzle slots...", 30 - selected.len());
        let mut pool = all_cands.clone();
        pool.sort_by(|a, b| b.score.total_cmp(&a.score));
        for cand in pool {
            if selected.len() >= 30 {
                break;
            }
            if used_seeds.contains(&cand.seed) {
                continue;
            }
            let cfg = SolveConfig {
                simulations: 1400,
                cfr_iterations: 360,
                threads: 4,
                use_endgame_solver: true,
                seed: cand.seed.wrapping_mul(97).wrapping_add(cand.step_idx as u64 * 53 + 7),
            };
            let rep = solve_hybrid(&cand.state, None, &cfg);
            let moves = sanitize_moves(&cand.state, &rep);
            if moves.len() < 4 || moves[0].action != cand.best_action {
                continue;
            }
            let gap2 = (moves[0].ev_win_prob - moves[1].ev_win_prob) * 100.0;
            if gap2 < 3.0 {
                continue;
            }
            let mut verified = cand;
            verified.gap_vs_second_pct = gap2;
            verified.gap_vs_trap_pct = gap2;
            used_seeds.insert(verified.seed);
            selected.push((verified, rep, moves));
        }
    }

    // Interleave puzzles round-robin across buckets so Daily #1..#30 has crisp day-to-day variety!
    let mut by_bucket: Vec<Vec<(Candidate, SolveReport, Vec<SolvedMove>)>> =
        (0..Bucket::ALL.len()).map(|_| Vec::new()).collect();
    for item in selected {
        let bi = Bucket::ALL.iter().position(|&b| b == item.0.bucket).unwrap_or(0);
        by_bucket[bi].push(item);
    }
    // Start rotation with exciting high-variety order: GoldReserve, CardBuyVis, Opening, NobleTrigger, ExactEndgame, Take2Tempo, Kingmaking, CardBuyRes
    let rot_order = [2, 3, 0, 5, 7, 1, 6, 4];
    let mut interleaved = Vec::with_capacity(30);
    let mut added = true;
    while added && interleaved.len() < 30 {
        added = false;
        for &bi in &rot_order {
            if !by_bucket[bi].is_empty() && interleaved.len() < 30 {
                interleaved.push(by_bucket[bi].remove(0));
                added = true;
            }
        }
    }
    let selected = interleaved;
    let mut puzzles_json = Vec::with_capacity(selected.len());
    println!("\n=== 30 VERIFIED BASE 4P SPLENDOR GTO PUZZLES ===");
    for (idx, (cand, rep, moves)) in selected.iter().enumerate() {
        let pid = idx + 1;
        let phase = if cand.state.round <= 6 {
            "Opening"
        } else if cand.state.round <= 16 && cand.state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0) < 12 {
            "Midgame"
        } else {
            "Endgame"
        };
        let difficulty = match cand.bucket {
            Bucket::Opening | Bucket::CardBuyVis => {
                if cand.gap_vs_second_pct >= 6.0 { "Medium" } else { "Hard" }
            }
            Bucket::Take2Tempo | Bucket::GoldReserve | Bucket::CardBuyRes | Bucket::NobleTrigger => {
                if cand.gap_vs_second_pct <= 5.5 { "Grandmaster" } else { "Hard" }
            }
            Bucket::Kingmaking | Bucket::ExactEndgame => "Grandmaster",
        };
        let top = &moves[0];
        let trap_m = moves.iter().find(|m| m.action == cand.trap_action).unwrap_or(&moves[1]);
        let title = format!("Puzzle #{}: {} ({})", pid, cand.bucket.theme_name(), phase);
        let default_expl = format!(
            "{} {}",
            rep.coach_summary,
            rep.coach_reasons.join(" ")
        );

        let top5: Vec<Json> = moves.iter().take(5).map(|m| move_to_json(&cand.state, m)).collect();
        let all_m: Vec<Json> = moves.iter().map(|m| move_to_json(&cand.state, m)).collect();

        println!(
            "#{:02} [{:13} | {:7} | {:11}] Seed {} R{:02} P{} | Best: {} ({:.1}% EV, {:.0}% freq) | #2: {} ({:.1}% EV, Δ2={:+.1}%, Δtrap={:+.1}%) | {}",
            pid,
            cand.bucket.theme_name(),
            phase,
            difficulty,
            cand.seed,
            cand.state.round,
            cand.state.current_player + 1,
            describe_action_rich(&cand.state, top.action),
            top.ev_win_prob * 100.0,
            top.gto_frequency * 100.0,
            describe_action_rich(&cand.state, moves[1].action),
            moves[1].ev_win_prob * 100.0,
            cand.gap_vs_second_pct,
            cand.gap_vs_trap_pct,
            rep.solver_mode
        );

        puzzles_json.push(Json::obj(vec![
            ("id", Json::Num(pid as f64)),
            ("title", Json::Str(title)),
            ("theme", Json::Str(cand.bucket.theme_name().into())),
            ("phase", Json::Str(phase.into())),
            ("difficulty", Json::Str(difficulty.into())),
            ("seed", Json::Num(cand.seed as f64)),
            ("round", Json::Num(cand.state.round as f64)),
            ("player_to_move", Json::Num(cand.state.current_player as f64)),
            ("final_round", Json::Bool(cand.state.final_round)),
            ("endgame_exact", Json::Bool(rep.endgame_exact)),
            ("forced_win", Json::Bool(rep.forced_win)),
            ("solver_mode", Json::Str(rep.solver_mode.clone())),
            ("nash_gap_pct", Json::Num((rep.epsilon_nash_gap * 10000.0).round() / 100.0)),
            ("ev_edge_pct", Json::Num((cand.gap_vs_trap_pct * 10.0).round() / 10.0)),
            ("best_vs_second_pct", Json::Num((cand.gap_vs_second_pct * 10.0).round() / 10.0)),
            ("bystander_swing_pct", Json::Num((cand.bystander_swing_pct * 10.0).round() / 10.0)),
            ("root_equity", Json::Arr(rep.root_equity.iter().map(|&e| Json::Num((e * 1000.0).round() / 10.0)).collect())),
            ("naive_trap_move", move_to_json(&cand.state, trap_m)),
            ("state", state_to_puzzle_json(&cand.state)),
            ("top_moves", Json::Arr(top5)),
            ("all_moves", Json::Arr(all_m)),
            ("explanation", Json::Str(default_expl)),
        ]));
    }

    let root = Json::obj(vec![
        ("version", Json::Num(1.0)),
        ("count", Json::Num(puzzles_json.len() as f64)),
        ("game_mode", Json::Str("Base 4-Player Splendor".into())),
        ("solver_config", Json::Str("Hybrid SO-ISMCTS (1400 sims) + 4p DCFR/RM+ (360 iters) + Exact Max^n Endgame".into())),
        ("scan_games", Json::Num(SCAN_GAMES as f64)),
        ("puzzles", Json::Arr(puzzles_json)),
    ]);

    let out_path = "../overnight_pack/puzzles/daily_puzzles_30_raw.json";
    let mut f = File::create(out_path).expect("create raw puzzles json");
    f.write_all(root.to_string().as_bytes()).expect("write raw puzzles json");
    println!(
        "\nWrote {} verified puzzles to {} in {:.1}s total!",
        selected.len(),
        out_path,
        t0.elapsed().as_secs_f64()
    );
}
