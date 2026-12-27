//! Comprehensive 4-Player Base Splendor Hybrid GTO & 100,000-Game Strategy Study.
//!
//! Produces two rigorous empirical datasets written to `../docs/study_100k_results.json`:
//!   1) Pure 4-Player Hybrid GTO Self-Play (400 games = 1,600 GTO seats = ~40,000 real IS-MCTS + 4p DCFR decisions):
//!      - Exact P1 opening behavior (Turn 1, Turns 1-5, seat order advantage in pure GTO mirror play)
//!      - General GTO strategy by phase (Early / Mid / Endgame action mix, T1/T2/T3 anatomy, Nobles, color stacking)
//!      - Exact "What GTO NEVER / Almost Never Does" telemetry (blind reserves, clunky 5-gem 0-VP T1s, hand-cap discards, etc.)
//!      - 4p DCFR equilibrium telemetry (pure vs mixed move rate, mean epsilon-Nash gap, Max^n exact endgame triggers)
//!   2) 100,000-Game 4-Player Strategy Ranking (400,000 player seats) across 8 competent, bug-free archetypes
//!      + 20,000-game Kingmaking Paradox pod (1 Blocker vs 3 GTO-Eval)
//!      + 100-game Full Hybrid GTO Championship (IS-MCTS + 4p DCFR + Max^n vs Top 3 human archetypes).

use splendor_engine::data::{card_by_id, noble_by_id};
use splendor_engine::eval::{card_token_deficit, evaluate_heuristic_4p};
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, compute_payment, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{
    Action, ExpansionConfig, TurnPhase, NUM_COLORS, NUM_PLAYERS,
};
use std::fs::File;
use std::io::Write;
use std::thread;
use std::time::Instant;

const TOTAL_100K_GAMES: usize = 100_000;
const KINGMAKING_GAMES: usize = 20_000;
const GTO_SELFPLAY_GAMES: usize = 360; // 360 * 4 = 1,440 GTO seats (~36,000 real solve_hybrid calls)
const GTO_CHAMP_GAMES: usize = 100;
const NUM_STRATS: usize = 8;

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
#[repr(usize)]
enum Strategy {
    GtoEval1Ply = 0,
    AdaptiveHybrid = 1,
    T1Engine5to6 = 2,
    NobleHunter = 3,
    TwoColorSpec = 4,
    BigMoneyRush = 5,
    OverBuilder8 = 6,
    AggressiveBlock = 7,
}

impl Strategy {
    const ALL: [Strategy; NUM_STRATS] = [
        Strategy::GtoEval1Ply,
        Strategy::AdaptiveHybrid,
        Strategy::T1Engine5to6,
        Strategy::NobleHunter,
        Strategy::TwoColorSpec,
        Strategy::BigMoneyRush,
        Strategy::OverBuilder8,
        Strategy::AggressiveBlock,
    ];

    fn name(self) -> &'static str {
        match self {
            Strategy::GtoEval1Ply => "GTO Eval Backbone (1-Ply)",
            Strategy::AdaptiveHybrid => "Adaptive Hybrid (3–5 T1 → VP)",
            Strategy::T1Engine5to6 => "5–6 T1 Engine → T2/T3",
            Strategy::NobleHunter => "Noble Hunter (Bonus-Aligned)",
            Strategy::TwoColorSpec => "2-Color Specialist",
            Strategy::BigMoneyRush => "Big-Money T2/T3 Rush",
            Strategy::OverBuilder8 => "Over-Builder (8+ T1 Engine)",
            Strategy::AggressiveBlock => "Aggressive Blocker (Hate-Draft)",
        }
    }

    fn short_name(self) -> &'static str {
        match self {
            Strategy::GtoEval1Ply => "GTO Eval (1-Ply)",
            Strategy::AdaptiveHybrid => "Adaptive 3–5 T1",
            Strategy::T1Engine5to6 => "5–6 T1 → T2/T3",
            Strategy::NobleHunter => "Noble Hunter",
            Strategy::TwoColorSpec => "2-Color Stack",
            Strategy::BigMoneyRush => "Big-Money Rush",
            Strategy::OverBuilder8 => "Over-Build 8+ T1",
            Strategy::AggressiveBlock => "Aggr. Blocker",
        }
    }
}

/// Compute board gem demand across visible T1/T2/T3 cards & Nobles (matches solver intuition).
fn compute_board_hot_colors(state: &GameState) -> [f64; NUM_COLORS] {
    let mut dem = [0.1f64; NUM_COLORS];
    let mut noble_w = [1.0f64; NUM_COLORS];
    for &nid in &state.nobles {
        let n = noble_by_id(nid);
        for c in 0..NUM_COLORS {
            if n.req[c] > 0 {
                noble_w[c] += 0.35;
            }
        }
    }
    for slot in 0..18 {
        if let Some(cid) = state.board[slot].card_id {
            let card = card_by_id(cid);
            let tw = match card.tier {
                0 => 1.45,
                1 => 1.05,
                _ => 0.45,
            };
            let b_align = card
                .bonus_color
                .map(|bc| 0.85 + 0.25 * (noble_w[bc as usize] - 1.0))
                .unwrap_or(1.0);
            let tot: u8 = card.cost.iter().sum();
            let cheap = if card.tier == 0 && tot <= 4 { 1.35 } else { 1.0 };
            for c in 0..NUM_COLORS {
                if card.cost[c] > 0 {
                    dem[c] += (card.cost[c] as f64) * tw * b_align * cheap;
                }
            }
        }
    }
    dem
}

fn is_board_hot_take3(state: &GameState, mask: u8) -> bool {
    let dem = compute_board_hot_colors(state);
    let mut idx = [0usize, 1, 2, 3, 4];
    idx.sort_by(|&a, &b| dem[b].total_cmp(&dem[a]));
    let mut hits = 0;
    for &c in &idx[0..3] {
        if (mask & (1 << c)) != 0 {
            hits += 1;
        }
    }
    hits >= 2
}

/// Pick the best move for a given fast archetype strategy in Base 4-Player Splendor.
/// All 8 archetypes are bug-free and genuinely pursue their distinct strategic philosophy.
fn choose_strategy_action(
    state: &GameState,
    strat: Strategy,
    t1_bought: u8,
    rng: &mut Rng,
) -> Action {
    let legal = legal_actions(state);
    if legal.len() == 1 {
        return legal[0];
    }
    let p = state.current_player;

    // Strategy 0: Exact 1-ply lookahead using the real solver's `evaluate_heuristic_4p` value function!
    if strat == Strategy::GtoEval1Ply {
        let mut best_act = legal[0];
        let mut best_val = f64::NEG_INFINITY;
        for &act in &legal {
            let mut next = state.clone();
            apply_action(&mut next, act);
            let eq = evaluate_heuristic_4p(&next)[p] + rng.next_f64() * 1e-4;
            if eq > best_val {
                best_val = eq;
                best_act = act;
            }
        }
        return best_act;
    }

    let pl = &state.players[p];
    let cur_pts = pl.total_points();
    let cur_bonuses = pl.card_count();

    // Precompute Noble proximity
    let mut noble_need = [0.0f64; NUM_COLORS];
    let mut noble_one_away_mask = 0u8;
    for &nid in &state.nobles {
        let n = noble_by_id(nid);
        let mut tot_missing = 0u8;
        let mut last_c = 0usize;
        for c in 0..NUM_COLORS {
            let m = n.req[c].saturating_sub(pl.bonuses[c]);
            tot_missing += m;
            if m > 0 {
                last_c = c;
            }
        }
        if tot_missing == 1 {
            noble_one_away_mask |= 1 << last_c;
        }
        if tot_missing > 0 {
            let w = 2.6 / (tot_missing as f64);
            for c in 0..NUM_COLORS {
                if pl.bonuses[c] < n.req[c] {
                    noble_need[c] += w;
                }
            }
        }
    }

    // Two primary colors for 2-Color Specialist (highest synergy with Nobles + own bonuses)
    let mut col_synergy = [0.0f64; NUM_COLORS];
    for c in 0..NUM_COLORS {
        col_synergy[c] = (pl.bonuses[c] as f64) * 2.2 + noble_need[c] * 0.9;
    }
    for slot in 6..18 {
        if let Some(cid) = state.board[slot].card_id {
            let card = card_by_id(cid);
            for c in 0..NUM_COLORS {
                if card.cost[c] >= 4 {
                    col_synergy[c] += 0.55;
                }
            }
        }
    }
    let mut col_order = [0usize, 1, 2, 3, 4];
    col_order.sort_by(|&a, &b| col_synergy[b].total_cmp(&col_synergy[a]));
    let top2_mask: u8 = (1 << col_order[0]) | (1 << col_order[1]);

    // Desired gem colors: scan ALL visible cards (up to def <= 10!) + reserved cards
    let mut wanted_gems = [0.05f64; NUM_COLORS];
    for rc in &pl.reserved {
        let card = card_by_id(rc.card_id);
        let def = card_token_deficit(pl, card, false);
        if def > 0 && def <= 9 {
            let w = (2.2 + (card.points as f64) * 1.15) / ((def as f64).powf(1.25));
            for c in 0..NUM_COLORS {
                let need = card.cost[c].saturating_sub(pl.bonuses[c] + pl.gems[c]);
                if need > 0 {
                    wanted_gems[c] += w * (need as f64).min(3.0);
                }
            }
        }
    }

    for slot in 0..18 {
        if let Some(cid) = state.board[slot].card_id {
            let card = card_by_id(cid);
            let tot_cost: u8 = card.cost.iter().sum();
            let def = card_token_deficit(pl, card, false);
            if def == 0 || def > 10 {
                continue;
            }
            let tier_pref = match strat {
                Strategy::AdaptiveHybrid => {
                    if cur_bonuses < 4 && cur_pts < 7 {
                        if card.tier == 0 {
                            if tot_cost <= 4 || card.points >= 1 { 2.4 } else { 0.45 }
                        } else if card.tier == 1 {
                            1.3 + (card.points as f64) * 0.45
                        } else {
                            0.45 + (card.points as f64) * 0.25
                        }
                    } else {
                        if card.tier >= 1 {
                            2.2 + (card.points as f64) * 0.85
                        } else if card.points >= 1 {
                            1.1
                        } else if let Some(bc) = card.bonus_color {
                            if noble_need[bc as usize] >= 1.2 { 1.4 } else { 0.25 }
                        } else {
                            0.20
                        }
                    }
                }
                Strategy::T1Engine5to6 => {
                    if t1_bought < 5 {
                        if card.tier == 0 {
                            if tot_cost <= 4 || card.points >= 1 { 2.6 } else { 0.85 }
                        } else {
                            0.45 + (card.points as f64) * 0.20
                        }
                    } else {
                        if card.tier >= 1 {
                            2.6 + (card.points as f64) * 0.90
                        } else if card.points >= 1 {
                            0.65
                        } else {
                            0.12
                        }
                    }
                }
                Strategy::OverBuilder8 => {
                    if t1_bought < 8 {
                        if card.tier == 0 { 2.7 } else { 0.35 }
                    } else {
                        if card.tier >= 1 { 2.4 + (card.points as f64) * 0.8 } else { 0.25 }
                    }
                }
                Strategy::BigMoneyRush => {
                    if card.tier == 0 {
                        if card.points >= 1 { 1.1 } else { 0.08 }
                    } else {
                        2.8 + (card.points as f64) * 1.15
                    }
                }
                Strategy::TwoColorSpec => {
                    let in_top2 = card
                        .bonus_color
                        .map(|bc| (top2_mask & (1 << (bc as u8))) != 0)
                        .unwrap_or(false);
                    if card.tier == 0 && cur_bonuses < 5 {
                        if in_top2 { 2.8 } else { 0.30 }
                    } else {
                        let cost_in_top2: u8 = (0..NUM_COLORS)
                            .filter(|&c| (top2_mask & (1 << c)) != 0)
                            .map(|c| card.cost[c])
                            .sum();
                        let align_b = if cost_in_top2 >= 4 { 1.35 } else { 0.85 };
                        (if card.tier >= 1 { 2.0 } else { 0.45 } + (card.points as f64) * 0.75) * align_b
                    }
                }
                Strategy::NobleHunter => {
                    let n_align = card
                        .bonus_color
                        .map(|bc| noble_need[bc as usize])
                        .unwrap_or(0.0);
                    let tier_b = if cur_bonuses < 7 && card.tier == 0 { 1.3 } else { 1.0 };
                    tier_b * (0.65 + n_align * 1.35 + (card.points as f64) * 0.55)
                }
                Strategy::AggressiveBlock => {
                    if cur_bonuses < 4 {
                        if card.tier == 0 && tot_cost <= 4 { 2.0 } else { 1.2 + (card.points as f64) * 0.4 }
                    } else {
                        1.8 + (card.points as f64) * 0.75
                    }
                }
                Strategy::GtoEval1Ply => unreachable!(),
            };

            let w = tier_pref / ((def as f64 + 0.35).powf(1.30));
            for c in 0..NUM_COLORS {
                let need = card.cost[c].saturating_sub(pl.bonuses[c] + pl.gems[c]);
                if need > 0 {
                    wanted_gems[c] += w * (need as f64).min(2.5);
                }
            }
        }
    }

    let mut best_act = legal[0];
    let mut best_score = f64::NEG_INFINITY;

    for &act in &legal {
        let mut sc = match act {
            Action::BuyVisible { slot, double_golds } => {
                let cid = state.board[slot as usize].card_id.unwrap();
                let card = card_by_id(cid);
                let tot_cost: u8 = card.cost.iter().sum();
                let b_col = card.bonus_color.map(|bc| bc as usize);
                let triggers_noble = b_col
                    .map(|c| (noble_one_away_mask & (1 << c)) != 0)
                    .unwrap_or(false);
                let eff_vp = card.points + if triggers_noble { 3 } else { 0 };
                let gold_spent = compute_payment(state, p, card, double_golds)
                    .map(|pl_pay| pl_pay.gold_spent as f64)
                    .unwrap_or(0.0);

                let mut v = match strat {
                    Strategy::AdaptiveHybrid => {
                        let mut b = 5.4 + (eff_vp as f64) * 3.5;
                        if card.tier == 0 {
                            if cur_bonuses < 4 && cur_pts < 8 {
                                b += if tot_cost <= 4 { 3.1 } else { 0.4 };
                            } else if card.points == 0 && !triggers_noble {
                                b += if tot_cost <= 3 { 0.2 } else { -2.2 };
                            }
                        } else {
                            b += 2.2;
                        }
                        if let Some(c) = b_col {
                            b += noble_need[c] * 0.95;
                        }
                        b
                    }
                    Strategy::T1Engine5to6 => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.3;
                        if t1_bought < 5 {
                            if card.tier == 0 {
                                b += if tot_cost <= 4 { 4.4 } else { 2.2 };
                            } else if cur_pts + eff_vp < 15 {
                                b -= 3.2; // Holds for 5-6 T1 engine first
                            }
                        } else {
                            if card.tier >= 1 {
                                b += 3.8;
                            } else if !triggers_noble && cur_pts + eff_vp < 15 && card.points == 0 {
                                b -= 4.8; // Strictly T2/T3 after 5-6 T1s
                            }
                        }
                        if let Some(c) = b_col {
                            b += noble_need[c] * 0.85;
                        }
                        b
                    }
                    Strategy::OverBuilder8 => {
                        let mut b = 5.0 + (eff_vp as f64) * 2.9;
                        if t1_bought < 8 {
                            if card.tier == 0 {
                                b += 4.8 - (tot_cost as f64) * 0.22;
                            } else if cur_pts + eff_vp < 15 {
                                b -= 4.0;
                            }
                        } else if card.tier >= 1 {
                            b += 3.5;
                        }
                        if let Some(c) = b_col {
                            b += noble_need[c] * 0.4;
                        }
                        b
                    }
                    Strategy::BigMoneyRush => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.8;
                        if card.tier == 0 && card.points == 0 && !triggers_noble {
                            let net_spend = tot_cost.saturating_sub(cur_bonuses as u8);
                            if net_spend >= 2 {
                                b -= 5.0; // Skips 0-VP T1 cards almost completely!
                            }
                        } else if card.tier >= 1 {
                            b += 3.6;
                        }
                        b
                    }
                    Strategy::TwoColorSpec => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.4;
                        if let Some(c) = b_col {
                            if (top2_mask & (1 << c)) != 0 {
                                b += 3.0;
                            } else if card.tier == 0 && card.points == 0 && !triggers_noble {
                                b -= 2.2;
                            }
                        }
                        if card.tier >= 1 {
                            b += 1.8;
                        }
                        if card.tier == 0 && cur_bonuses >= 5 && card.points == 0 && !triggers_noble {
                            b -= 2.5;
                        }
                        b
                    }
                    Strategy::NobleHunter => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.2;
                        if let Some(c) = b_col {
                            b += noble_need[c] * 2.4;
                        }
                        if card.tier >= 1 {
                            b += 1.5;
                        }
                        b
                    }
                    Strategy::AggressiveBlock => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.3;
                        if card.tier == 0 && cur_bonuses < 4 && tot_cost <= 4 {
                            b += 2.6;
                        } else if card.tier >= 1 {
                            b += 2.0;
                        }
                        b
                    }
                    Strategy::GtoEval1Ply => unreachable!(),
                };

                if cur_pts + eff_vp >= 15 {
                    v += 30.0 + (eff_vp as f64) * 2.5;
                }
                v -= gold_spent * 0.18;
                v
            }
            Action::BuyReserved { idx, double_golds } => {
                let cid = pl.reserved[idx as usize].card_id;
                let card = card_by_id(cid);
                let b_col = card.bonus_color.map(|bc| bc as usize);
                let triggers_noble = b_col
                    .map(|c| (noble_one_away_mask & (1 << c)) != 0)
                    .unwrap_or(false);
                let eff_vp = card.points + if triggers_noble { 3 } else { 0 };
                let gold_spent = compute_payment(state, p, card, double_golds)
                    .map(|pl_pay| pl_pay.gold_spent as f64)
                    .unwrap_or(0.0);
                let mut v = 7.4 + (eff_vp as f64) * 3.6 - gold_spent * 0.16;
                if cur_pts + eff_vp >= 15 {
                    v += 30.0 + (eff_vp as f64) * 2.5;
                }
                v
            }
            Action::TakeDistinct(mask) => {
                let cnt = mask.count_ones() as f64;
                let mut v = 1.9 + cnt * 0.72;
                for c in 0..NUM_COLORS {
                    if (mask & (1 << c)) != 0 {
                        v += wanted_gems[c].min(5.0) * 0.62;
                    }
                }
                if pl.total_tokens() + (cnt as u8) > 10 {
                    v -= 2.2;
                }
                v
            }
            Action::TakeTwo(c) => {
                let ci = c as usize;
                let mut v = 1.85 + wanted_gems[ci].min(5.5) * 0.88;
                if matches!(strat, Strategy::BigMoneyRush | Strategy::TwoColorSpec) {
                    v += 0.55;
                }
                if pl.total_tokens() + 2 > 10 {
                    v -= 2.2;
                }
                v
            }
            Action::ReserveVisible(slot) => {
                let cid = state.board[slot as usize].card_id.unwrap();
                let card = card_by_id(cid);
                let my_def = card_token_deficit(pl, card, false);
                let mut opp_threat = 0.0f64;
                let mut opp_max_vp = 0u8;
                for opp in 0..NUM_PLAYERS {
                    if opp == p {
                        continue;
                    }
                    let o_def = card_token_deficit(&state.players[opp], card, false);
                    let o_pts = state.players[opp].total_points();
                    if o_pts > opp_max_vp {
                        opp_max_vp = o_pts;
                    }
                    if o_def <= 1 && card.points >= 2 {
                        opp_threat = opp_threat.max(if o_pts >= 10 { 3.5 } else { 1.8 });
                    } else if o_def <= 2 && card.points >= 2 {
                        opp_threat = opp_threat.max(1.0);
                    }
                }
                let mut v = 0.25 + if state.bank_gold > 0 { 0.95 } else { -1.4 };
                match strat {
                    Strategy::AggressiveBlock => {
                        // Hate-drafts opponents aggressively even when the card doesn't help its own engine
                        v += opp_threat * 3.1 + (card.points as f64) * 0.35;
                        if my_def <= 3 {
                            v += 1.0;
                        }
                    }
                    Strategy::BigMoneyRush => {
                        // Reserves reachable high-VP T2/T3 cards to lock them + grab Gold
                        if card.tier >= 1 && card.points >= 2 && my_def <= 4 && state.bank_gold > 0 {
                            v += 2.6 + (card.points as f64) * 0.65;
                        } else {
                            v -= 1.8;
                        }
                    }
                    Strategy::AdaptiveHybrid => {
                        if card.points >= 2 && my_def <= 2 && state.bank_gold > 0 {
                            v += 2.1 + (card.points as f64) * 0.55;
                        } else if opp_max_vp >= 12 && opp_threat >= 3.2 {
                            v += 4.2;
                        } else {
                            v -= 2.2;
                        }
                    }
                    _ => {
                        if card.points >= 2 && my_def <= 2 && state.bank_gold > 0 {
                            v += 1.5 + (card.points as f64) * 0.45;
                        } else {
                            v -= 2.2;
                        }
                    }
                }
                if pl.total_tokens() >= 10 {
                    v -= 1.6;
                }
                v
            }
            Action::ReserveDeck(_) => {
                if state.bank_gold > 0 && pl.total_tokens() < 10 {
                    -0.4
                } else {
                    -2.5
                }
            }
            Action::DiscardToken(t) => {
                if (t as usize) < NUM_COLORS {
                    -wanted_gems[t as usize]
                } else {
                    -6.0
                }
            }
            Action::ClaimNoble(ni) => 10.0 - (ni as f64) * 0.01,
            _ => -10.0,
        };

        sc += rng.next_f64() * 0.025;
        if sc > best_score {
            best_score = sc;
            best_act = act;
        }
    }
    best_act
}

// ============================================================================
// PART 1: 100,000-GAME STRATEGY RANKING ACCUMULATOR
// ============================================================================

#[derive(Default)]
struct FastStats {
    games: u64,
    strat_games: [u64; NUM_STRATS],
    strat_wins: [f64; NUM_STRATS],
    strat_vp: [f64; NUM_STRATS],
    strat_cards: [f64; NUM_STRATS],
    strat_t1: [f64; NUM_STRATS],
    strat_t2: [f64; NUM_STRATS],
    strat_t3: [f64; NUM_STRATS],
    strat_nobles: [f64; NUM_STRATS],
    strat_reserves: [f64; NUM_STRATS],
    seat_wins: [f64; NUM_PLAYERS],
    seat_vp: [f64; NUM_PLAYERS],
    t1_cnt: [u64; 10],
    t1_wins: [f64; 10],
    clunky_cnt: [u64; 4],
    clunky_wins: [f64; 4],
    noble_cnt: [u64; 3],
    noble_wins: [f64; 3],
    maxcol_cnt: [u64; 5],
    maxcol_wins: [f64; 5],
    res_cnt: [u64; 5],
    res_wins: [f64; 5],
    round_sum: f64,
    tiebreak_games: u64,
    shared_ties: u64,
    win_vp_buckets: [u64; 4], // 15, 16, 17, 18+
}

impl FastStats {
    fn merge(&mut self, o: &FastStats) {
        self.games += o.games;
        for i in 0..NUM_STRATS {
            self.strat_games[i] += o.strat_games[i];
            self.strat_wins[i] += o.strat_wins[i];
            self.strat_vp[i] += o.strat_vp[i];
            self.strat_cards[i] += o.strat_cards[i];
            self.strat_t1[i] += o.strat_t1[i];
            self.strat_t2[i] += o.strat_t2[i];
            self.strat_t3[i] += o.strat_t3[i];
            self.strat_nobles[i] += o.strat_nobles[i];
            self.strat_reserves[i] += o.strat_reserves[i];
        }
        for i in 0..NUM_PLAYERS {
            self.seat_wins[i] += o.seat_wins[i];
            self.seat_vp[i] += o.seat_vp[i];
        }
        for i in 0..10 {
            self.t1_cnt[i] += o.t1_cnt[i];
            self.t1_wins[i] += o.t1_wins[i];
        }
        for i in 0..4 {
            self.clunky_cnt[i] += o.clunky_cnt[i];
            self.clunky_wins[i] += o.clunky_wins[i];
            self.win_vp_buckets[i] += o.win_vp_buckets[i];
        }
        for i in 0..3 {
            self.noble_cnt[i] += o.noble_cnt[i];
            self.noble_wins[i] += o.noble_wins[i];
        }
        for i in 0..5 {
            self.maxcol_cnt[i] += o.maxcol_cnt[i];
            self.maxcol_wins[i] += o.maxcol_wins[i];
            self.res_cnt[i] += o.res_cnt[i];
            self.res_wins[i] += o.res_wins[i];
        }
        self.round_sum += o.round_sum;
        self.tiebreak_games += o.tiebreak_games;
        self.shared_ties += o.shared_ties;
    }
}

fn simulate_fast_game(strats: [Strategy; NUM_PLAYERS], seed: u64, st: &mut FastStats) {
    let mut rng = Rng::from_seed(seed ^ 0x9E37_79B9_7F4A_7C15);
    let mut state = GameState::new(ExpansionConfig::default(), seed);

    let mut t1_bought = [0u8; NUM_PLAYERS];
    let mut t2_bought = [0u8; NUM_PLAYERS];
    let mut t3_bought = [0u8; NUM_PLAYERS];
    let mut clunky_t1 = [0u8; NUM_PLAYERS];
    let mut reserves = [0u8; NUM_PLAYERS];

    let mut steps = 0usize;
    while !state.is_terminal() && steps < 600 {
        let p = state.current_player;
        let phase = state.phase;
        let act = choose_strategy_action(&state, strats[p], t1_bought[p], &mut rng);

        if phase == TurnPhase::MainAction {
            match act {
                Action::BuyVisible { slot, .. } => {
                    if let Some(cid) = state.board[slot as usize].card_id {
                        let card = card_by_id(cid);
                        match card.tier {
                            0 => {
                                t1_bought[p] += 1;
                                if card.points == 0 && card.cost.iter().sum::<u8>() >= 5 {
                                    clunky_t1[p] += 1;
                                }
                            }
                            1 => t2_bought[p] += 1,
                            _ => t3_bought[p] += 1,
                        }
                    }
                }
                Action::BuyReserved { idx, .. } => {
                    let card = card_by_id(state.players[p].reserved[idx as usize].card_id);
                    match card.tier {
                        0 => {
                            t1_bought[p] += 1;
                            if card.points == 0 && card.cost.iter().sum::<u8>() >= 5 {
                                clunky_t1[p] += 1;
                            }
                        }
                        1 => t2_bought[p] += 1,
                        _ => t3_bought[p] += 1,
                    }
                }
                Action::ReserveVisible(_) | Action::ReserveDeck(_) => {
                    reserves[p] += 1;
                }
                _ => {}
            }
        }
        apply_action(&mut state, act);
        steps += 1;
    }

    let payoffs = state.terminal_payoffs();
    st.games += 1;
    st.round_sum += state.round as f64;

    let max_vp = state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0);
    let tied_top = state.players.iter().filter(|pl| pl.total_points() == max_vp).count();
    let num_winners = payoffs.iter().filter(|&&v| v > 0.01).count();
    if tied_top >= 2 && num_winners == 1 {
        st.tiebreak_games += 1;
    }
    if num_winners >= 2 {
        st.shared_ties += 1;
    }
    if max_vp >= 15 {
        let vb = ((max_vp - 15) as usize).min(3);
        st.win_vp_buckets[vb] += 1;
    }

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let si = strats[p] as usize;
        let w = payoffs[p];
        let vp = pl.total_points() as f64;

        st.strat_games[si] += 1;
        st.strat_wins[si] += w;
        st.strat_vp[si] += vp;
        st.strat_cards[si] += pl.card_count() as f64;
        st.strat_t1[si] += t1_bought[p] as f64;
        st.strat_t2[si] += t2_bought[p] as f64;
        st.strat_t3[si] += t3_bought[p] as f64;
        st.strat_nobles[si] += pl.nobles.len() as f64;
        st.strat_reserves[si] += reserves[p] as f64;

        st.seat_wins[p] += w;
        st.seat_vp[p] += vp;

        let t1b = (t1_bought[p] as usize).min(9);
        st.t1_cnt[t1b] += 1;
        st.t1_wins[t1b] += w;

        let clb = (clunky_t1[p] as usize).min(3);
        st.clunky_cnt[clb] += 1;
        st.clunky_wins[clb] += w;

        let nb = pl.nobles.len().min(2);
        st.noble_cnt[nb] += 1;
        st.noble_wins[nb] += w;

        let max_col = pl.bonuses.iter().copied().max().unwrap_or(0);
        if max_col >= 1 {
            let mb = ((max_col - 1) as usize).min(4);
            st.maxcol_cnt[mb] += 1;
            st.maxcol_wins[mb] += w;
        }

        let rb = (reserves[p] as usize).min(4);
        st.res_cnt[rb] += 1;
        st.res_wins[rb] += w;
    }
}

// ============================================================================
// PART 2: PURE 4-PLAYER HYBRID IS-MCTS + 4P DCFR GTO SELF-PLAY TELEMETRY
// ============================================================================

#[derive(Default)]
struct GtoTelemetry {
    games: u64,
    total_main_decisions: u64,
    p1_main_decisions: u64,

    // Seat advantage in pure 4p GTO mirror self-play
    seat_wins: [f64; NUM_PLAYERS],
    seat_vp: [f64; NUM_PLAYERS],

    // P1 Turn 1 exact breakdown (7 categories):
    // 0=Take3_Hot, 1=Take3_Off, 2=Take2_Same, 3=Res_T1, 4=Res_T2, 5=Res_T3, 6=Res_Blind
    p1_t1_acts: [u64; 7],
    all_t1_acts: [u64; 7],

    // P1 Early Game (Rounds 1..=5) action breakdown:
    // 0=Take3, 1=Take2, 2=BuyT1, 3=BuyT2, 4=BuyT3, 5=ResVis, 6=ResBlind
    p1_early_acts: [u64; 7],
    p1_first_buy_round_sum: f64,
    p1_first_buy_cnt: u64,
    p1_first_buy_was_t1: u64,
    p1_first_buy_cost_sum: f64,

    // Phase-by-phase action profile across ALL 4 GTO seats:
    // phase: 0=Early(R1..8), 1=Mid(R9..16), 2=Late(R17+)
    // act: 0=Take3, 1=Take2, 2=BuyT1, 3=BuyT2, 4=BuyT3, 5=ResVis, 6=ResBlind
    phase_acts: [[u64; 7]; 3],

    // What GTO NEVER / Almost Never does (exact counts + denominators!)
    blind_reserves: u64,
    turn1_reserves: u64,
    turn1_take2: u64,
    zero_gold_reserves: u64,       // reserving when bank_gold == 0
    far_reserves_def6: u64,        // reserving visible card with deficit >= 6
    total_reserves: u64,
    clunky_5gem_0vp_t1_buys: u64,  // buying 5-gem 0-VP T1
    late_0vp_t1_buys: u64,         // buying 0-VP T1 at Round >= 15 (not triggering noble)
    total_t1_buys: u64,
    total_buys: u64,
    discard_events: u64,           // turns where player exceeded 10-token hand cap
    take2_total: u64,
    take3_total: u64,
    take3_hot_total: u64,
    rainbow_endgames: u64,         // ending game with max single-color bonus <= 2
    zero_noble_winners: f64,
    one_noble_winners: f64,
    two_noble_winners: f64,

    // GTO Winners vs Losers build anatomy
    winner_seats: f64,
    loser_seats: f64,
    win_vp: f64,
    win_cards: f64,
    win_t1: f64,
    win_t2: f64,
    win_t3: f64,
    win_nobles: f64,
    win_reserves: f64,
    win_maxcol: f64,
    lose_vp: f64,
    lose_cards: f64,
    lose_t1: f64,
    lose_t2: f64,
    lose_t3: f64,
    lose_nobles: f64,
    lose_reserves: f64,
    lose_maxcol: f64,

    // First purchase rounds (all seats)
    first_t1_round_sum: f64,
    first_t1_cnt: u64,
    first_t2_round_sum: f64,
    first_t2_cnt: u64,
    first_t3_round_sum: f64,
    first_t3_cnt: u64,

    // T1 count distribution among GTO seats & winners
    gto_t1_cnt: [u64; 10],
    gto_t1_wins: [f64; 10],

    // 4p DCFR + Max^n Equilibrium telemetry
    nash_gap_sum: f64,
    nash_gap_cnt: u64,
    pure_move_cnt: [u64; 3],   // top move freq >= 90% by phase
    mixed_move_cnt: [u64; 3],  // 2+ moves >= 10% freq by phase
    endgame_exact_calls: u64,
    endgame_forced_wins: u64,
    round_sum: f64,
    tiebreak_games: u64,
    shared_ties: u64,
    win_vp_buckets: [u64; 4],
}

impl GtoTelemetry {
    fn merge(&mut self, o: &GtoTelemetry) {
        self.games += o.games;
        self.total_main_decisions += o.total_main_decisions;
        self.p1_main_decisions += o.p1_main_decisions;
        for i in 0..NUM_PLAYERS {
            self.seat_wins[i] += o.seat_wins[i];
            self.seat_vp[i] += o.seat_vp[i];
        }
        for i in 0..7 {
            self.p1_t1_acts[i] += o.p1_t1_acts[i];
            self.all_t1_acts[i] += o.all_t1_acts[i];
            self.p1_early_acts[i] += o.p1_early_acts[i];
            for ph in 0..3 {
                self.phase_acts[ph][i] += o.phase_acts[ph][i];
            }
        }
        self.p1_first_buy_round_sum += o.p1_first_buy_round_sum;
        self.p1_first_buy_cnt += o.p1_first_buy_cnt;
        self.p1_first_buy_was_t1 += o.p1_first_buy_was_t1;
        self.p1_first_buy_cost_sum += o.p1_first_buy_cost_sum;

        self.blind_reserves += o.blind_reserves;
        self.turn1_reserves += o.turn1_reserves;
        self.turn1_take2 += o.turn1_take2;
        self.zero_gold_reserves += o.zero_gold_reserves;
        self.far_reserves_def6 += o.far_reserves_def6;
        self.total_reserves += o.total_reserves;
        self.clunky_5gem_0vp_t1_buys += o.clunky_5gem_0vp_t1_buys;
        self.late_0vp_t1_buys += o.late_0vp_t1_buys;
        self.total_t1_buys += o.total_t1_buys;
        self.total_buys += o.total_buys;
        self.discard_events += o.discard_events;
        self.take2_total += o.take2_total;
        self.take3_total += o.take3_total;
        self.take3_hot_total += o.take3_hot_total;
        self.rainbow_endgames += o.rainbow_endgames;
        self.zero_noble_winners += o.zero_noble_winners;
        self.one_noble_winners += o.one_noble_winners;
        self.two_noble_winners += o.two_noble_winners;

        self.winner_seats += o.winner_seats;
        self.loser_seats += o.loser_seats;
        self.win_vp += o.win_vp;
        self.win_cards += o.win_cards;
        self.win_t1 += o.win_t1;
        self.win_t2 += o.win_t2;
        self.win_t3 += o.win_t3;
        self.win_nobles += o.win_nobles;
        self.win_reserves += o.win_reserves;
        self.win_maxcol += o.win_maxcol;
        self.lose_vp += o.lose_vp;
        self.lose_cards += o.lose_cards;
        self.lose_t1 += o.lose_t1;
        self.lose_t2 += o.lose_t2;
        self.lose_t3 += o.lose_t3;
        self.lose_nobles += o.lose_nobles;
        self.lose_reserves += o.lose_reserves;
        self.lose_maxcol += o.lose_maxcol;

        self.first_t1_round_sum += o.first_t1_round_sum;
        self.first_t1_cnt += o.first_t1_cnt;
        self.first_t2_round_sum += o.first_t2_round_sum;
        self.first_t2_cnt += o.first_t2_cnt;
        self.first_t3_round_sum += o.first_t3_round_sum;
        self.first_t3_cnt += o.first_t3_cnt;

        for i in 0..10 {
            self.gto_t1_cnt[i] += o.gto_t1_cnt[i];
            self.gto_t1_wins[i] += o.gto_t1_wins[i];
        }
        self.nash_gap_sum += o.nash_gap_sum;
        self.nash_gap_cnt += o.nash_gap_cnt;
        for ph in 0..3 {
            self.pure_move_cnt[ph] += o.pure_move_cnt[ph];
            self.mixed_move_cnt[ph] += o.mixed_move_cnt[ph];
        }
        self.endgame_exact_calls += o.endgame_exact_calls;
        self.endgame_forced_wins += o.endgame_forced_wins;
        self.round_sum += o.round_sum;
        self.tiebreak_games += o.tiebreak_games;
        self.shared_ties += o.shared_ties;
        for i in 0..4 {
            self.win_vp_buckets[i] += o.win_vp_buckets[i];
        }
    }
}

fn simulate_pure_gto_game(seed: u64, gt: &mut GtoTelemetry) {
    let mut rng = Rng::from_seed(seed ^ 0xD1B5_4A32_D192_ED03);
    let mut state = GameState::new(ExpansionConfig::default(), seed);

    let mut t1_bought = [0u8; NUM_PLAYERS];
    let mut t2_bought = [0u8; NUM_PLAYERS];
    let mut t3_bought = [0u8; NUM_PLAYERS];
    let mut reserves = [0u8; NUM_PLAYERS];
    let mut got_first_t1 = [false; NUM_PLAYERS];
    let mut got_first_t2 = [false; NUM_PLAYERS];
    let mut got_first_t3 = [false; NUM_PLAYERS];
    let mut p1_bought_any = false;
    let mut turn_discarded = false;

    let mut steps = 0usize;
    while !state.is_terminal() && steps < 600 {
        let p = state.current_player;
        let phase = state.phase;
        let round = state.round;
        let legal = legal_actions(&state);

        let act = if legal.len() == 1 {
            legal[0]
        } else if phase == TurnPhase::MainAction {
            let cfg = SolveConfig {
                simulations: 220,
                cfr_iterations: 160,
                threads: 1,
                use_endgame_solver: true,
                seed: seed.wrapping_mul(31).wrapping_add(steps as u64 * 17),
            };
            let rep = solve_hybrid(&state, None, &cfg);
            let ph_idx = if round <= 8 { 0 } else if round <= 16 { 1 } else { 2 };

            if rep.endgame_exact {
                gt.endgame_exact_calls += 1;
                if rep.forced_win {
                    gt.endgame_forced_wins += 1;
                }
            } else {
                gt.nash_gap_sum += rep.epsilon_nash_gap;
                gt.nash_gap_cnt += 1;
                let top_f = rep.moves.first().map(|m| m.gto_frequency).unwrap_or(1.0);
                let multi_10 = rep.moves.iter().filter(|m| m.gto_frequency >= 0.10).count();
                if top_f >= 0.90 {
                    gt.pure_move_cnt[ph_idx] += 1;
                }
                if multi_10 >= 2 {
                    gt.mixed_move_cnt[ph_idx] += 1;
                }
            }
            // Sample from real DCFR/QRE equilibrium mixed strategy!
            rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0])
        } else {
            // Fast 1-ply eval for DiscardToken / ClaimNoble micro-phases
            if phase == TurnPhase::DiscardGem && !turn_discarded {
                gt.discard_events += 1;
                turn_discarded = true;
            }
            choose_strategy_action(&state, Strategy::GtoEval1Ply, t1_bought[p], &mut rng)
        };

        if phase == TurnPhase::MainAction {
            turn_discarded = false;
            gt.total_main_decisions += 1;
            if p == 0 {
                gt.p1_main_decisions += 1;
            }
            let ph_idx = if round <= 8 { 0 } else if round <= 16 { 1 } else { 2 };

            // Turn 1 telemetry
            if round == 1 {
                let t1_cat = match act {
                    Action::TakeDistinct(mask) => {
                        if is_board_hot_take3(&state, mask) { 0 } else { 1 }
                    }
                    Action::TakeTwo(_) => {
                        gt.turn1_take2 += 1;
                        2
                    }
                    Action::ReserveVisible(slot) => {
                        gt.turn1_reserves += 1;
                        let card = card_by_id(state.board[slot as usize].card_id.unwrap());
                        3 + (card.tier as usize).min(2)
                    }
                    Action::ReserveDeck(_) => {
                        gt.turn1_reserves += 1;
                        6
                    }
                    _ => 0,
                };
                gt.all_t1_acts[t1_cat] += 1;
                if p == 0 {
                    gt.p1_t1_acts[t1_cat] += 1;
                }
            }

            // General phase & anti-pattern telemetry
            let act_bucket = match act {
                Action::TakeDistinct(mask) => {
                    gt.take3_total += 1;
                    if is_board_hot_take3(&state, mask) {
                        gt.take3_hot_total += 1;
                    }
                    0
                }
                Action::TakeTwo(_) => {
                    gt.take2_total += 1;
                    1
                }
                Action::BuyVisible { slot, .. } => {
                    let card = card_by_id(state.board[slot as usize].card_id.unwrap());
                    gt.total_buys += 1;
                    if p == 0 && !p1_bought_any {
                        p1_bought_any = true;
                        gt.p1_first_buy_round_sum += round as f64;
                        gt.p1_first_buy_cnt += 1;
                        if card.tier == 0 {
                            gt.p1_first_buy_was_t1 += 1;
                        }
                        gt.p1_first_buy_cost_sum += card.cost.iter().sum::<u8>() as f64;
                    }
                    match card.tier {
                        0 => {
                            t1_bought[p] += 1;
                            gt.total_t1_buys += 1;
                            if !got_first_t1[p] {
                                got_first_t1[p] = true;
                                gt.first_t1_round_sum += round as f64;
                                gt.first_t1_cnt += 1;
                            }
                            if card.points == 0 && card.cost.iter().sum::<u8>() >= 5 {
                                gt.clunky_5gem_0vp_t1_buys += 1;
                            }
                            if card.points == 0 && round >= 15 {
                                // Check if it triggered a noble
                                let mut triggers_noble = false;
                                if let Some(bc) = card.bonus_color {
                                    for &nid in &state.nobles {
                                        let n = noble_by_id(nid);
                                        let mut miss = 0u8;
                                        let mut miss_c = 99usize;
                                        for c in 0..NUM_COLORS {
                                            let m = n.req[c].saturating_sub(state.players[p].bonuses[c]);
                                            miss += m;
                                            if m > 0 { miss_c = c; }
                                        }
                                        if miss == 1 && miss_c == bc as usize {
                                            triggers_noble = true;
                                        }
                                    }
                                }
                                if !triggers_noble {
                                    gt.late_0vp_t1_buys += 1;
                                }
                            }
                            2
                        }
                        1 => {
                            t2_bought[p] += 1;
                            if !got_first_t2[p] {
                                got_first_t2[p] = true;
                                gt.first_t2_round_sum += round as f64;
                                gt.first_t2_cnt += 1;
                            }
                            3
                        }
                        _ => {
                            t3_bought[p] += 1;
                            if !got_first_t3[p] {
                                got_first_t3[p] = true;
                                gt.first_t3_round_sum += round as f64;
                                gt.first_t3_cnt += 1;
                            }
                            4
                        }
                    }
                }
                Action::BuyReserved { idx, .. } => {
                    let card = card_by_id(state.players[p].reserved[idx as usize].card_id);
                    gt.total_buys += 1;
                    if p == 0 && !p1_bought_any {
                        p1_bought_any = true;
                        gt.p1_first_buy_round_sum += round as f64;
                        gt.p1_first_buy_cnt += 1;
                        if card.tier == 0 {
                            gt.p1_first_buy_was_t1 += 1;
                        }
                        gt.p1_first_buy_cost_sum += card.cost.iter().sum::<u8>() as f64;
                    }
                    match card.tier {
                        0 => {
                            t1_bought[p] += 1;
                            gt.total_t1_buys += 1;
                            if !got_first_t1[p] {
                                got_first_t1[p] = true;
                                gt.first_t1_round_sum += round as f64;
                                gt.first_t1_cnt += 1;
                            }
                            if card.points == 0 && card.cost.iter().sum::<u8>() >= 5 {
                                gt.clunky_5gem_0vp_t1_buys += 1;
                            }
                            2
                        }
                        1 => {
                            t2_bought[p] += 1;
                            if !got_first_t2[p] {
                                got_first_t2[p] = true;
                                gt.first_t2_round_sum += round as f64;
                                gt.first_t2_cnt += 1;
                            }
                            3
                        }
                        _ => {
                            t3_bought[p] += 1;
                            if !got_first_t3[p] {
                                got_first_t3[p] = true;
                                gt.first_t3_round_sum += round as f64;
                                gt.first_t3_cnt += 1;
                            }
                            4
                        }
                    }
                }
                Action::ReserveVisible(slot) => {
                    reserves[p] += 1;
                    gt.total_reserves += 1;
                    if state.bank_gold == 0 {
                        gt.zero_gold_reserves += 1;
                    }
                    let card = card_by_id(state.board[slot as usize].card_id.unwrap());
                    let def = card_token_deficit(&state.players[p], card, false);
                    if def >= 6 {
                        gt.far_reserves_def6 += 1;
                    }
                    5
                }
                Action::ReserveDeck(_) => {
                    reserves[p] += 1;
                    gt.total_reserves += 1;
                    gt.blind_reserves += 1;
                    if state.bank_gold == 0 {
                        gt.zero_gold_reserves += 1;
                    }
                    6
                }
                _ => 0,
            };

            gt.phase_acts[ph_idx][act_bucket] += 1;
            if p == 0 && round <= 5 {
                gt.p1_early_acts[act_bucket] += 1;
            }
        }

        apply_action(&mut state, act);
        steps += 1;
    }

    let payoffs = state.terminal_payoffs();
    gt.games += 1;
    gt.round_sum += state.round as f64;

    let max_vp = state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0);
    let tied_top = state.players.iter().filter(|pl| pl.total_points() == max_vp).count();
    let num_winners = payoffs.iter().filter(|&&v| v > 0.01).count();
    if tied_top >= 2 && num_winners == 1 {
        gt.tiebreak_games += 1;
    }
    if num_winners >= 2 {
        gt.shared_ties += 1;
    }
    if max_vp >= 15 {
        let vb = ((max_vp - 15) as usize).min(3);
        gt.win_vp_buckets[vb] += 1;
    }

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let w = payoffs[p];
        let vp = pl.total_points() as f64;
        let max_col = pl.bonuses.iter().copied().max().unwrap_or(0);
        if max_col <= 2 {
            gt.rainbow_endgames += 1;
        }
        gt.seat_wins[p] += w;
        gt.seat_vp[p] += vp;

        let t1b = (t1_bought[p] as usize).min(9);
        gt.gto_t1_cnt[t1b] += 1;
        gt.gto_t1_wins[t1b] += w;

        if w > 0.01 {
            gt.winner_seats += w;
            gt.win_vp += vp * w;
            gt.win_cards += (pl.card_count() as f64) * w;
            gt.win_t1 += (t1_bought[p] as f64) * w;
            gt.win_t2 += (t2_bought[p] as f64) * w;
            gt.win_t3 += (t3_bought[p] as f64) * w;
            gt.win_nobles += (pl.nobles.len() as f64) * w;
            gt.win_reserves += (reserves[p] as f64) * w;
            gt.win_maxcol += (max_col as f64) * w;
            match pl.nobles.len() {
                0 => gt.zero_noble_winners += w,
                1 => gt.one_noble_winners += w,
                _ => gt.two_noble_winners += w,
            }
        } else {
            gt.loser_seats += 1.0;
            gt.lose_vp += vp;
            gt.lose_cards += pl.card_count() as f64;
            gt.lose_t1 += t1_bought[p] as f64;
            gt.lose_t2 += t2_bought[p] as f64;
            gt.lose_t3 += t3_bought[p] as f64;
            gt.lose_nobles += pl.nobles.len() as f64;
            gt.lose_reserves += reserves[p] as f64;
            gt.lose_maxcol += max_col as f64;
        }
    }
}

fn compute_elo(win_rate: f64) -> i32 {
    let p = win_rate.clamp(0.005, 0.995);
    let odds = (p / (1.0 - p)) / (0.25 / 0.75);
    (1500.0 + 400.0 * odds.log10()).round() as i32
}

fn main() {
    let threads = thread::available_parallelism()
        .map(|n| n.get())
        .unwrap_or(8);

    // ------------------------------------------------------------------------
    // 1. 100,000-GAME STRATEGY RANKING
    // ------------------------------------------------------------------------
    let t0 = Instant::now();
    println!("Running {TOTAL_100K_GAMES} 4-player Base Splendor games across {threads} threads...");
    let games_per_thread = TOTAL_100K_GAMES / threads;
    let rem = TOTAL_100K_GAMES % threads;

    let mut handles = Vec::new();
    for tid in 0..threads {
        let count = games_per_thread + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut st = FastStats::default();
            let mut rng = Rng::from_seed(0xCAFE_BABE_0000_0001u64 + (tid as u64) * 1_000_003);
            for g in 0..count {
                let mut pool = Strategy::ALL;
                for i in 0..NUM_PLAYERS {
                    let j = i + rng.gen_range(NUM_STRATS - i);
                    pool.swap(i, j);
                }
                let strats = [pool[0], pool[1], pool[2], pool[3]];
                let game_seed = (tid as u64) * 10_000_000 + (g as u64) + 1;
                simulate_fast_game(strats, game_seed, &mut st);
            }
            st
        }));
    }

    let mut total = FastStats::default();
    for h in handles {
        total.merge(&h.join().unwrap());
    }
    let sim_100k_sec = t0.elapsed().as_secs_f64();
    println!(
        "Completed {} games ({} seats) in {:.2}s ({:.0} games/sec)!",
        total.games,
        total.games * 4,
        sim_100k_sec,
        total.games as f64 / sim_100k_sec
    );

    let mut strat_order: Vec<usize> = (0..NUM_STRATS).collect();
    strat_order.sort_by(|&a, &b| {
        let wa = total.strat_wins[a] / total.strat_games[a].max(1) as f64;
        let wb = total.strat_wins[b] / total.strat_games[b].max(1) as f64;
        wb.total_cmp(&wa)
    });

    println!("\n=== 100,000-GAME 4-PLAYER BASE SPLENDOR LEADERBOARD ===");
    for (rank, &si) in strat_order.iter().enumerate() {
        let g = total.strat_games[si].max(1) as f64;
        let wr = total.strat_wins[si] / g;
        let elo = compute_elo(wr);
        println!(
            "#{:<2} {:<32} | Win={:5.2}% | Elo={:4} | VP={:4.1} | Cards={:4.1} (T1:{:3.1} T2:{:3.1} T3:{:3.1}) | Nobles={:4.2} | Res={:4.2}",
            rank + 1,
            Strategy::ALL[si].name(),
            wr * 100.0,
            elo,
            total.strat_vp[si] / g,
            total.strat_cards[si] / g,
            total.strat_t1[si] / g,
            total.strat_t2[si] / g,
            total.strat_t3[si] / g,
            total.strat_nobles[si] / g,
            total.strat_reserves[si] / g
        );
    }

    // ------------------------------------------------------------------------
    // 2. 20,000-GAME KINGMAKING / BLOCKING PARADOX (1 Blocker vs 3 GTO Eval)
    // ------------------------------------------------------------------------
    let km_per_t = KINGMAKING_GAMES / threads;
    let mut km_handles = Vec::new();
    for tid in 0..threads {
        km_handles.push(thread::spawn(move || {
            let mut blocker_w = 0.0f64;
            let mut bystander_w = 0.0f64;
            let mut st_dummy = FastStats::default();
            for g in 0..km_per_t {
                let seat = g % 4;
                let mut strats = [Strategy::GtoEval1Ply; 4];
                strats[seat] = Strategy::AggressiveBlock;
                let prev_b = st_dummy.strat_wins[Strategy::AggressiveBlock as usize];
                let prev_g = st_dummy.strat_wins[Strategy::GtoEval1Ply as usize];
                simulate_fast_game(
                    strats,
                    900_000_000 + (tid as u64) * 1_000_000 + g as u64,
                    &mut st_dummy,
                );
                blocker_w += st_dummy.strat_wins[Strategy::AggressiveBlock as usize] - prev_b;
                bystander_w += st_dummy.strat_wins[Strategy::GtoEval1Ply as usize] - prev_g;
            }
            (blocker_w, bystander_w, km_per_t as u64)
        }));
    }
    let (mut km_block_w, mut km_byst_w, mut km_games) = (0.0, 0.0, 0u64);
    for h in km_handles {
        let (bw, aw, ng) = h.join().unwrap();
        km_block_w += bw;
        km_byst_w += aw;
        km_games += ng;
    }
    let km_block_pct = 100.0 * km_block_w / km_games.max(1) as f64;
    let km_byst_pct = 100.0 * (km_byst_w / 3.0) / km_games.max(1) as f64;
    println!(
        "\n=== KINGMAKING PARADOX ({km_games} games: 1 Blocker vs 3 GTO-Eval) ===\nBlocker Win Rate: {km_block_pct:.2}% | Each GTO Bystander: {km_byst_pct:.2}% (25.0% parity)"
    );

    // ------------------------------------------------------------------------
    // 3. PURE 4-PLAYER HYBRID IS-MCTS + 4P DCFR GTO SELF-PLAY TELEMETRY
    // ------------------------------------------------------------------------
    let t_sp = Instant::now();
    println!(
        "\nRunning {GTO_SELFPLAY_GAMES} Pure 4-Player Hybrid GTO Self-Play games ({} GTO seats) across {threads} threads...",
        GTO_SELFPLAY_GAMES * 4
    );
    let sp_per_t = GTO_SELFPLAY_GAMES / threads;
    let sp_rem = GTO_SELFPLAY_GAMES % threads;
    let mut sp_handles = Vec::new();
    for tid in 0..threads {
        let count = sp_per_t + if tid < sp_rem { 1 } else { 0 };
        sp_handles.push(thread::spawn(move || {
            let mut gt = GtoTelemetry::default();
            for g in 0..count {
                let seed = 42_000_000 + (tid as u64) * 100_000 + (g as u64) + 1;
                simulate_pure_gto_game(seed, &mut gt);
            }
            gt
        }));
    }
    let mut gto_tel = GtoTelemetry::default();
    for h in sp_handles {
        gto_tel.merge(&h.join().unwrap());
    }
    let sp_sec = t_sp.elapsed().as_secs_f64();
    println!(
        "Completed {} pure 4p GTO self-play games ({} real IS-MCTS + 4p DCFR decisions) in {:.1}s!",
        gto_tel.games, gto_tel.total_main_decisions, sp_sec
    );
    println!(
        "Pure GTO Seat Order: P1={:.2}% P2={:.2}% P3={:.2}% P4={:.2}% | Avg Win Round={:.2}",
        100.0 * gto_tel.seat_wins[0] / gto_tel.games as f64,
        100.0 * gto_tel.seat_wins[1] / gto_tel.games as f64,
        100.0 * gto_tel.seat_wins[2] / gto_tel.games as f64,
        100.0 * gto_tel.seat_wins[3] / gto_tel.games as f64,
        gto_tel.round_sum / gto_tel.games as f64
    );
    println!(
        "P1 Turn 1: Hot3={:.1}% Off3={:.1}% Take2={:.1}% ResT1={:.1}% ResT2={:.1}% ResT3={:.1}% Blind={:.1}%",
        100.0 * gto_tel.p1_t1_acts[0] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[1] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[2] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[3] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[4] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[5] as f64 / gto_tel.games as f64,
        100.0 * gto_tel.p1_t1_acts[6] as f64 / gto_tel.games as f64,
    );
    println!(
        "GTO Winners: VP={:.2} | Cards={:.2} (T1:{:.2} T2:{:.2} T3:{:.2}) | Nobles={:.2} | Res={:.2} | MaxCol={:.2}",
        gto_tel.win_vp / gto_tel.winner_seats.max(1.0),
        gto_tel.win_cards / gto_tel.winner_seats.max(1.0),
        gto_tel.win_t1 / gto_tel.winner_seats.max(1.0),
        gto_tel.win_t2 / gto_tel.winner_seats.max(1.0),
        gto_tel.win_t3 / gto_tel.winner_seats.max(1.0),
        gto_tel.win_nobles / gto_tel.winner_seats.max(1.0),
        gto_tel.win_reserves / gto_tel.winner_seats.max(1.0),
        gto_tel.win_maxcol / gto_tel.winner_seats.max(1.0),
    );
    println!(
        "GTO NEVER/RARELY DOES: BlindRes={:.3}% | T1Res={:.2}% | T1Take2={:.2}% | ZeroGoldRes={:.2}% | FarRes(def>=6)={:.2}% | Clunky5GemT1={:.2}% of T1s | Late0VPT1={:.2}% of T1s | HandCapDiscard={:.2}% of turns",
        100.0 * gto_tel.blind_reserves as f64 / gto_tel.total_main_decisions.max(1) as f64,
        100.0 * gto_tel.turn1_reserves as f64 / (gto_tel.games * 4).max(1) as f64,
        100.0 * gto_tel.turn1_take2 as f64 / (gto_tel.games * 4).max(1) as f64,
        100.0 * gto_tel.zero_gold_reserves as f64 / gto_tel.total_main_decisions.max(1) as f64,
        100.0 * gto_tel.far_reserves_def6 as f64 / gto_tel.total_main_decisions.max(1) as f64,
        100.0 * gto_tel.clunky_5gem_0vp_t1_buys as f64 / gto_tel.total_t1_buys.max(1) as f64,
        100.0 * gto_tel.late_0vp_t1_buys as f64 / gto_tel.total_t1_buys.max(1) as f64,
        100.0 * gto_tel.discard_events as f64 / gto_tel.total_main_decisions.max(1) as f64,
    );

    // ------------------------------------------------------------------------
    // 4. 100-GAME FULL HYBRID GTO CHAMPIONSHIP VS TOP 3 ARCHETYPES
    // ------------------------------------------------------------------------
    // Pick the top 3 non-identical human archetypes (excluding GtoEval1Ply if we want 1 GTO vs top 3 diverse human styles,
    // OR include Top 3 overall including GtoEval1Ply! Actually including Top 3 overall tests search+DCFR even against its own 1-ply backbone!)
    let top3 = [
        Strategy::ALL[strat_order[0]],
        Strategy::ALL[strat_order[1]],
        Strategy::ALL[strat_order[2]],
    ];
    println!(
        "\nRunning {GTO_CHAMP_GAMES}-game Hybrid GTO Championship (IS-MCTS + 4p DCFR + Max^n) vs Top 3 ({}, {}, {})...",
        top3[0].short_name(),
        top3[1].short_name(),
        top3[2].short_name()
    );
    let t_ch = Instant::now();
    let ch_per_t = GTO_CHAMP_GAMES / threads;
    let ch_rem = GTO_CHAMP_GAMES % threads;
    let mut ch_handles = Vec::new();
    for tid in 0..threads {
        let count = ch_per_t + if tid < ch_rem { 1 } else { 0 };
        let top3_c = top3;
        ch_handles.push(thread::spawn(move || {
            let mut gto_w = 0.0f64;
            let mut opp_w = [0.0f64; 3];
            let mut rng = Rng::from_seed(777_000 + tid as u64);
            for g in 0..count {
                let gidx = tid * 100 + g;
                let gto_seat = gidx % 4;
                let mut state = GameState::new(ExpansionConfig::default(), 77_000_000 + gidx as u64);
                let mut t1_cnt = [0u8; 4];
                let mut seat_map = [0usize; 4]; // 99 = GTO, 0/1/2 = top3
                let mut oi = 0;
                for s in 0..4 {
                    if s == gto_seat {
                        seat_map[s] = 99;
                    } else {
                        seat_map[s] = oi;
                        oi += 1;
                    }
                }
                let mut steps = 0;
                while !state.is_terminal() && steps < 500 {
                    let p = state.current_player;
                    let act = if seat_map[p] == 99 {
                        let cfg = SolveConfig {
                            simulations: 400,
                            cfr_iterations: 200,
                            threads: 1,
                            use_endgame_solver: true,
                            seed: 88_000 + gidx as u64 * 1000 + steps as u64,
                        };
                        let rep = solve_hybrid(&state, None, &cfg);
                        rep.best_action().unwrap_or_else(|| legal_actions(&state)[0])
                    } else {
                        choose_strategy_action(&state, top3_c[seat_map[p]], t1_cnt[p], &mut rng)
                    };
                    if state.phase == TurnPhase::MainAction {
                        match act {
                            Action::BuyVisible { slot, .. } => {
                                if let Some(cid) = state.board[slot as usize].card_id {
                                    if card_by_id(cid).tier == 0 {
                                        t1_cnt[p] += 1;
                                    }
                                }
                            }
                            Action::BuyReserved { idx, .. } => {
                                if card_by_id(state.players[p].reserved[idx as usize].card_id).tier == 0 {
                                    t1_cnt[p] += 1;
                                }
                            }
                            _ => {}
                        }
                    }
                    apply_action(&mut state, act);
                    steps += 1;
                }
                let payoffs = state.terminal_payoffs();
                for s in 0..4 {
                    if seat_map[s] == 99 {
                        gto_w += payoffs[s];
                    } else {
                        opp_w[seat_map[s]] += payoffs[s];
                    }
                }
            }
            (gto_w, opp_w, count as u64)
        }));
    }
    let mut champ_gto_w = 0.0f64;
    let mut champ_opp_w = [0.0f64; 3];
    let mut champ_n = 0u64;
    for h in ch_handles {
        let (gw, ow, n) = h.join().unwrap();
        champ_gto_w += gw;
        for i in 0..3 {
            champ_opp_w[i] += ow[i];
        }
        champ_n += n;
    }
    println!(
        "\n=== HYBRID GTO CHAMPIONSHIP ({champ_n} games, {:.1}s) ===\nHybrid GTO Solver: {:.1}% | {}: {:.1}% | {}: {:.1}% | {}: {:.1}%",
        t_ch.elapsed().as_secs_f64(),
        100.0 * champ_gto_w / champ_n as f64,
        top3[0].short_name(),
        100.0 * champ_opp_w[0] / champ_n as f64,
        top3[1].short_name(),
        100.0 * champ_opp_w[1] / champ_n as f64,
        top3[2].short_name(),
        100.0 * champ_opp_w[2] / champ_n as f64,
    );

    // ------------------------------------------------------------------------
    // 5. SERIALIZE CLEAN JSON TO ../docs/study_100k_results.json
    // ------------------------------------------------------------------------
    use splendor_engine::json::Json;

    let r2 = |v: f64| (v * 100.0).round() / 100.0;
    let r3 = |v: f64| (v * 1000.0).round() / 1000.0;

    let lb_json: Vec<Json> = strat_order
        .iter()
        .enumerate()
        .map(|(rank, &si)| {
            let g = total.strat_games[si].max(1) as f64;
            let wr = total.strat_wins[si] / g;
            Json::obj(vec![
                ("rank", Json::Num((rank + 1) as f64)),
                ("name", Json::Str(Strategy::ALL[si].name().into())),
                ("short_name", Json::Str(Strategy::ALL[si].short_name().into())),
                ("games", Json::Num(total.strat_games[si] as f64)),
                ("win_rate", Json::Num(r2(wr * 100.0))),
                ("elo", Json::Num(compute_elo(wr) as f64)),
                ("avg_vp", Json::Num(r2(total.strat_vp[si] / g))),
                ("avg_cards", Json::Num(r2(total.strat_cards[si] / g))),
                ("avg_t1", Json::Num(r2(total.strat_t1[si] / g))),
                ("avg_t2", Json::Num(r2(total.strat_t2[si] / g))),
                ("avg_t3", Json::Num(r2(total.strat_t3[si] / g))),
                ("avg_nobles", Json::Num(r2(total.strat_nobles[si] / g))),
                ("avg_reserves", Json::Num(r2(total.strat_reserves[si] / g))),
            ])
        })
        .collect();

    let seat_100k_json: Vec<Json> = (0..NUM_PLAYERS)
        .map(|p| {
            Json::obj(vec![
                ("seat", Json::Str(format!("P{}", p + 1))),
                ("win_rate", Json::Num(r2(100.0 * total.seat_wins[p] / total.games as f64))),
                ("avg_vp", Json::Num(r2(total.seat_vp[p] / total.games as f64))),
            ])
        })
        .collect();

    let gto_seat_json: Vec<Json> = (0..NUM_PLAYERS)
        .map(|p| {
            Json::obj(vec![
                ("seat", Json::Str(format!("P{}", p + 1))),
                ("win_rate", Json::Num(r2(100.0 * gto_tel.seat_wins[p] / gto_tel.games.max(1) as f64))),
                ("avg_vp", Json::Num(r2(gto_tel.seat_vp[p] / gto_tel.games.max(1) as f64))),
            ])
        })
        .collect();

    let t1_labels = [
        "Take 3 (Board-Hot)",
        "Take 3 (Off-Color)",
        "Take 2 Same",
        "Reserve T1",
        "Reserve T2",
        "Reserve T3",
        "Blind Reserve Deck",
    ];
    let p1_t1_json: Vec<Json> = (0..7)
        .map(|i| {
            Json::obj(vec![
                ("label", Json::Str(t1_labels[i].into())),
                ("count", Json::Num(gto_tel.p1_t1_acts[i] as f64)),
                ("pct", Json::Num(r2(100.0 * gto_tel.p1_t1_acts[i] as f64 / gto_tel.games.max(1) as f64))),
                ("all_seats_pct", Json::Num(r2(100.0 * gto_tel.all_t1_acts[i] as f64 / (gto_tel.games * 4).max(1) as f64))),
            ])
        })
        .collect();

    let act_labels = ["Take 3", "Take 2", "Buy T1", "Buy T2", "Buy T3", "Reserve Vis", "Blind Reserve"];
    let phase_names = ["Early (R1–8)", "Mid (R9–16)", "Endgame (R17+)"];
    let phase_json: Vec<Json> = (0..3)
        .map(|ph| {
            let sum: u64 = gto_tel.phase_acts[ph].iter().sum::<u64>().max(1);
            let mut entries = vec![
                ("phase", Json::Str(phase_names[ph].into())),
                ("decisions", Json::Num(sum as f64)),
                ("pure_pct", Json::Num(r2(100.0 * gto_tel.pure_move_cnt[ph] as f64 / (gto_tel.pure_move_cnt[ph] + gto_tel.mixed_move_cnt[ph]).max(1) as f64))),
                ("mixed_pct", Json::Num(r2(100.0 * gto_tel.mixed_move_cnt[ph] as f64 / sum as f64))),
            ];
            let mix: Vec<Json> = (0..7)
                .map(|a| {
                    Json::obj(vec![
                        ("action", Json::Str(act_labels[a].into())),
                        ("pct", Json::Num(r2(100.0 * gto_tel.phase_acts[ph][a] as f64 / sum as f64))),
                    ])
                })
                .collect();
            entries.push(("mix", Json::Arr(mix)));
            Json::obj(entries)
        })
        .collect();

    let p1_early_sum = gto_tel.p1_early_acts.iter().sum::<u64>().max(1) as f64;
    let p1_early_json: Vec<Json> = (0..7)
        .map(|a| {
            Json::obj(vec![
                ("action", Json::Str(act_labels[a].into())),
                ("pct", Json::Num(r2(100.0 * gto_tel.p1_early_acts[a] as f64 / p1_early_sum))),
            ])
        })
        .collect();

    let t1_curve_100k: Vec<Json> = (0..10)
        .map(|k| {
            let lbl = if k == 9 { "9+".into() } else { k.to_string() };
            let c = total.t1_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(total.t1_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * total.t1_wins[k] / c))),
            ])
        })
        .collect();

    let t1_curve_gto: Vec<Json> = (0..10)
        .map(|k| {
            let lbl = if k == 9 { "9+".into() } else { k.to_string() };
            let c = gto_tel.gto_t1_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(gto_tel.gto_t1_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * gto_tel.gto_t1_wins[k] / c))),
                ("share_of_winners", Json::Num(r2(100.0 * gto_tel.gto_t1_wins[k] / gto_tel.winner_seats.max(1.0)))),
            ])
        })
        .collect();

    let clunky_json: Vec<Json> = (0..4)
        .map(|k| {
            let lbl = if k == 3 { "3+".into() } else { k.to_string() };
            let c = total.clunky_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(total.clunky_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * total.clunky_wins[k] / c))),
            ])
        })
        .collect();

    let noble_100k_json: Vec<Json> = (0..3)
        .map(|k| {
            let lbl = if k == 2 { "2+".into() } else { k.to_string() };
            let c = total.noble_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(total.noble_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * total.noble_wins[k] / c))),
                ("share_of_winners", Json::Num(r2(100.0 * total.noble_wins[k] / total.games as f64))),
            ])
        })
        .collect();

    let maxcol_json: Vec<Json> = (0..5)
        .map(|k| {
            let lbl = if k == 4 { "5+".into() } else { (k + 1).to_string() };
            let c = total.maxcol_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(total.maxcol_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * total.maxcol_wins[k] / c))),
            ])
        })
        .collect();

    let res_json: Vec<Json> = (0..5)
        .map(|k| {
            let lbl = if k == 4 { "4+".into() } else { k.to_string() };
            let c = total.res_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(total.res_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * total.res_wins[k] / c))),
            ])
        })
        .collect();

    let w_tot = gto_tel.winner_seats.max(1.0);
    let l_tot = gto_tel.loser_seats.max(1.0);
    let md_tot = gto_tel.total_main_decisions.max(1) as f64;
    let t1_buys_tot = gto_tel.total_t1_buys.max(1) as f64;

    let root = Json::obj(vec![
        ("total_100k_games", Json::Num(total.games as f64)),
        ("sim_100k_seconds", Json::Num(r2(sim_100k_sec))),
        ("avg_100k_round", Json::Num(r2(total.round_sum / total.games as f64))),
        ("tiebreak_100k_pct", Json::Num(r2(100.0 * total.tiebreak_games as f64 / total.games as f64))),
        ("shared_ties_100k_pct", Json::Num(r2(100.0 * total.shared_ties as f64 / total.games as f64))),
        ("leaderboard", Json::Arr(lb_json)),
        ("seat_order_100k", Json::Arr(seat_100k_json)),
        ("t1_curve_100k", Json::Arr(t1_curve_100k)),
        ("clunky_5gem_100k", Json::Arr(clunky_json)),
        ("noble_stats_100k", Json::Arr(noble_100k_json)),
        ("color_conc_100k", Json::Arr(maxcol_json)),
        ("reserve_100k", Json::Arr(res_json)),
        (
            "kingmaking_study",
            Json::obj(vec![
                ("games", Json::Num(km_games as f64)),
                ("blocker_win_rate", Json::Num(r2(km_block_pct))),
                ("bystander_gto_win_rate", Json::Num(r2(km_byst_pct))),
            ]),
        ),
        (
            "gto_selfplay",
            Json::obj(vec![
                ("games", Json::Num(gto_tel.games as f64)),
                ("seats", Json::Num((gto_tel.games * 4) as f64)),
                ("main_decisions", Json::Num(gto_tel.total_main_decisions as f64)),
                ("sim_seconds", Json::Num(r2(sp_sec))),
                ("avg_winning_round", Json::Num(r2(gto_tel.round_sum / gto_tel.games.max(1) as f64))),
                ("tiebreak_pct", Json::Num(r2(100.0 * gto_tel.tiebreak_games as f64 / gto_tel.games.max(1) as f64))),
                ("shared_ties_pct", Json::Num(r2(100.0 * gto_tel.shared_ties as f64 / gto_tel.games.max(1) as f64))),
                (
                    "winning_vp_pcts",
                    Json::obj(vec![
                        ("15", Json::Num(r2(100.0 * gto_tel.win_vp_buckets[0] as f64 / gto_tel.games.max(1) as f64))),
                        ("16", Json::Num(r2(100.0 * gto_tel.win_vp_buckets[1] as f64 / gto_tel.games.max(1) as f64))),
                        ("17", Json::Num(r2(100.0 * gto_tel.win_vp_buckets[2] as f64 / gto_tel.games.max(1) as f64))),
                        ("18+", Json::Num(r2(100.0 * gto_tel.win_vp_buckets[3] as f64 / gto_tel.games.max(1) as f64))),
                    ]),
                ),
                ("seat_order", Json::Arr(gto_seat_json)),
                ("p1_turn1", Json::Arr(p1_t1_json)),
                ("p1_early_r1_5", Json::Arr(p1_early_json)),
                ("p1_first_buy_avg_round", Json::Num(r2(gto_tel.p1_first_buy_round_sum / gto_tel.p1_first_buy_cnt.max(1) as f64))),
                ("p1_first_buy_t1_pct", Json::Num(r2(100.0 * gto_tel.p1_first_buy_was_t1 as f64 / gto_tel.p1_first_buy_cnt.max(1) as f64))),
                ("p1_first_buy_avg_cost", Json::Num(r2(gto_tel.p1_first_buy_cost_sum / gto_tel.p1_first_buy_cnt.max(1) as f64))),
                ("phase_profile", Json::Arr(phase_json)),
                ("t1_curve_gto", Json::Arr(t1_curve_gto)),
                ("first_t1_round", Json::Num(r2(gto_tel.first_t1_round_sum / gto_tel.first_t1_cnt.max(1) as f64))),
                ("first_t2_round", Json::Num(r2(gto_tel.first_t2_round_sum / gto_tel.first_t2_cnt.max(1) as f64))),
                ("first_t3_round", Json::Num(r2(gto_tel.first_t3_round_sum / gto_tel.first_t3_cnt.max(1) as f64))),
                (
                    "winners",
                    Json::obj(vec![
                        ("avg_vp", Json::Num(r2(gto_tel.win_vp / w_tot))),
                        ("avg_cards", Json::Num(r2(gto_tel.win_cards / w_tot))),
                        ("avg_t1", Json::Num(r2(gto_tel.win_t1 / w_tot))),
                        ("avg_t2", Json::Num(r2(gto_tel.win_t2 / w_tot))),
                        ("avg_t3", Json::Num(r2(gto_tel.win_t3 / w_tot))),
                        ("avg_nobles", Json::Num(r2(gto_tel.win_nobles / w_tot))),
                        ("avg_reserves", Json::Num(r2(gto_tel.win_reserves / w_tot))),
                        ("avg_maxcol", Json::Num(r2(gto_tel.win_maxcol / w_tot))),
                        ("zero_noble_pct", Json::Num(r2(100.0 * gto_tel.zero_noble_winners / w_tot))),
                        ("one_noble_pct", Json::Num(r2(100.0 * gto_tel.one_noble_winners / w_tot))),
                        ("two_plus_noble_pct", Json::Num(r2(100.0 * gto_tel.two_noble_winners / w_tot))),
                    ]),
                ),
                (
                    "losers",
                    Json::obj(vec![
                        ("avg_vp", Json::Num(r2(gto_tel.lose_vp / l_tot))),
                        ("avg_cards", Json::Num(r2(gto_tel.lose_cards / l_tot))),
                        ("avg_t1", Json::Num(r2(gto_tel.lose_t1 / l_tot))),
                        ("avg_t2", Json::Num(r2(gto_tel.lose_t2 / l_tot))),
                        ("avg_t3", Json::Num(r2(gto_tel.lose_t3 / l_tot))),
                        ("avg_nobles", Json::Num(r2(gto_tel.lose_nobles / l_tot))),
                        ("avg_reserves", Json::Num(r2(gto_tel.lose_reserves / l_tot))),
                        ("avg_maxcol", Json::Num(r2(gto_tel.lose_maxcol / l_tot))),
                    ]),
                ),
                (
                    "never_does",
                    Json::obj(vec![
                        ("blind_reserve_pct_of_turns", Json::Num(r3(100.0 * gto_tel.blind_reserves as f64 / md_tot))),
                        ("turn1_reserve_pct", Json::Num(r2(100.0 * gto_tel.turn1_reserves as f64 / (gto_tel.games * 4).max(1) as f64))),
                        ("turn1_take2_pct", Json::Num(r2(100.0 * gto_tel.turn1_take2 as f64 / (gto_tel.games * 4).max(1) as f64))),
                        ("zero_gold_reserve_pct_of_turns", Json::Num(r3(100.0 * gto_tel.zero_gold_reserves as f64 / md_tot))),
                        ("far_reserve_def6_pct_of_turns", Json::Num(r3(100.0 * gto_tel.far_reserves_def6 as f64 / md_tot))),
                        ("clunky_5gem_0vp_pct_of_t1", Json::Num(r2(100.0 * gto_tel.clunky_5gem_0vp_t1_buys as f64 / t1_buys_tot))),
                        ("late_0vp_t1_pct_of_t1", Json::Num(r2(100.0 * gto_tel.late_0vp_t1_buys as f64 / t1_buys_tot))),
                        ("hand_cap_discard_pct_of_turns", Json::Num(r2(100.0 * gto_tel.discard_events as f64 / md_tot))),
                        ("take3_hot_share_pct", Json::Num(r2(100.0 * gto_tel.take3_hot_total as f64 / gto_tel.take3_total.max(1) as f64))),
                        ("rainbow_endgame_pct", Json::Num(r2(100.0 * gto_tel.rainbow_endgames as f64 / (gto_tel.games * 4).max(1) as f64))),
                    ]),
                ),
                (
                    "dcfr_metrics",
                    Json::obj(vec![
                        ("mean_nash_gap_pct", Json::Num(r3(100.0 * gto_tel.nash_gap_sum / gto_tel.nash_gap_cnt.max(1) as f64))),
                        ("endgame_exact_calls", Json::Num(gto_tel.endgame_exact_calls as f64)),
                        ("endgame_forced_wins", Json::Num(gto_tel.endgame_forced_wins as f64)),
                    ]),
                ),
            ]),
        ),
        (
            "gto_championship",
            Json::obj(vec![
                ("games", Json::Num(champ_n as f64)),
                ("gto_win_rate", Json::Num(r2(100.0 * champ_gto_w / champ_n as f64))),
                (
                    "opponents",
                    Json::Arr(vec![
                        Json::obj(vec![
                            ("name", Json::Str(top3[0].short_name().into())),
                            ("win_rate", Json::Num(r2(100.0 * champ_opp_w[0] / champ_n as f64))),
                        ]),
                        Json::obj(vec![
                            ("name", Json::Str(top3[1].short_name().into())),
                            ("win_rate", Json::Num(r2(100.0 * champ_opp_w[1] / champ_n as f64))),
                        ]),
                        Json::obj(vec![
                            ("name", Json::Str(top3[2].short_name().into())),
                            ("win_rate", Json::Num(r2(100.0 * champ_opp_w[2] / champ_n as f64))),
                        ]),
                    ]),
                ),
            ]),
        ),
    ]);

    let out_path = "../docs/study_100k_results.json";
    let mut f = File::create(out_path).expect("create json");
    f.write_all(root.to_string().as_bytes()).expect("write json");
    println!("\nSaved complete Hybrid GTO + 100k empirical dataset -> {out_path}");
}
