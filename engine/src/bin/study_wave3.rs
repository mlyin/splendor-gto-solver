//! Wave 3 Flagship Empirical Studies (Upgraded Hybrid GTO Solver):
//!   1. 1,000-Game Pure 4p Base Hybrid GTO Study -> overnight_pack/studies/base_1000_gto.json
//!   2. 4 x 160-Game Expansion Hybrid GTO Studies (Cities, Trading Posts, The Orient, Strongholds)
//!      -> overnight_pack/studies/expansions_gto_study.json

use splendor_engine::data::{card_by_id, city_by_id, noble_by_id};
use splendor_engine::eval::{card_token_deficit, evaluate_heuristic_4p};
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{
    Action, ExpansionConfig, OrientPower, TradingPost, TurnPhase, NUM_COLORS, NUM_PLAYERS,
};
use std::env;
use std::fs::File;
use std::io::Write;
use std::thread;
use std::time::Instant;

const BASE_GAMES: usize = 1000;
const EXP_GAMES: usize = 160;

fn r2(v: f64) -> f64 {
    (v * 100.0).round() / 100.0
}

fn r3(v: f64) -> f64 {
    (v * 1000.0).round() / 1000.0
}

fn is_board_hot_take3(state: &GameState, mask: u8) -> bool {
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
            let tw = match card.tier { 0 => 1.45, 1 => 1.05, _ => 0.45 };
            let b_align = card.bonus_color.map(|bc| 0.85 + 0.25 * (noble_w[bc as usize] - 1.0)).unwrap_or(1.0);
            let tot: u8 = card.cost.iter().sum();
            let cheap = if card.tier == 0 && tot <= 4 { 1.35 } else { 1.0 };
            for c in 0..NUM_COLORS {
                if card.cost[c] > 0 {
                    dem[c] += (card.cost[c] as f64) * tw * b_align * cheap;
                }
            }
        }
    }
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

fn choose_micro_action(state: &GameState, legal: &[Action]) -> Action {
    if legal.len() == 1 {
        return legal[0];
    }
    let p = state.current_player;
    let mut ba = legal[0];
    let mut bv = f64::NEG_INFINITY;
    for &a in legal {
        let mut nx = state.clone();
        if apply_action(&mut nx, a).is_ok() {
            let v = evaluate_heuristic_4p(&nx)[p];
            if v > bv {
                bv = v;
                ba = a;
            }
        }
    }
    ba
}

// ============================================================================
// PART 1: 1,000-GAME PURE 4P BASE HYBRID GTO STUDY
// ============================================================================

#[derive(Default)]
struct BaseTel {
    games: u64,
    completed_rounds_vec: Vec<u16>,
    seat_wins: [f64; 4],
    seat_vp: [f64; 4],
    tiebreak_games: u64,
    shared_tie_games: u64,

    total_main_decisions: u64,
    pure_decisions: [u64; 3],
    mixed_decisions: [u64; 3],
    phase_acts: [[u64; 7]; 3], // 0:T3, 1:T2, 2:BuyT1, 3:BuyT2, 4:BuyT3, 5:ResVis, 6:BlindRes
    p1_t1_acts: [u64; 7],      // 0:Hot3, 1:Off3, 2:T2, 3:ResT1, 4:ResT2, 5:ResT3, 6:Blind
    all_t1_acts: [u64; 7],

    nash_gap_sum: f64,
    endgame_exact_calls: u64,
    endgame_forced_wins: u64,

    // "Never / Rarely Does"
    blind_reserves: u64,
    zero_gold_reserves: u64,
    far_reserves_def6: u64,
    discard_events: u64,
    total_t1_buys: u64,
    clunky_5gem_0vp_t1: u64,
    late_0vp_t1_r15: u64,
    r17_t1_buys: u64,
    take3_total: u64,
    take3_hot: u64,
    rainbow_endgame_seats: u64,

    // First-reserved T3 tracking (with fixed blind card ID)
    table_first_t3_res_sum: f64,
    table_first_t3_res_cnt: u64,
    seat_first_t3_res_cnt: u64,
    seat_first_t3_res_round_sum: f64,
    seat_first_t3_res_def_sum: f64,
    seat_first_t3_res_def_cnt: u64,
    seat_first_t3_bought: u64,

    // Winners vs Losers anatomy
    win_seats: f64,
    win_vp: f64,
    win_cards: f64,
    win_t1: f64,
    win_t2: f64,
    win_t3: f64,
    win_nobles: f64,
    win_reserves: f64,
    win_maxcol: f64,
    win_0_nob: f64,
    win_1_nob: f64,
    win_2p_nob: f64,
    win_vp_buckets: [u64; 4], // 15, 16, 17, 18+

    lose_seats: f64,
    lose_vp: f64,
    lose_cards: f64,
    lose_t1: f64,
    lose_t2: f64,
    lose_t3: f64,
    lose_nobles: f64,
    lose_reserves: f64,
    lose_maxcol: f64,

    // T1 count win curve (0..=8, 9+)
    t1_cnt: [u64; 10],
    t1_wins: [f64; 10],
}

impl BaseTel {
    fn merge(&mut self, o: BaseTel) {
        self.games += o.games;
        self.completed_rounds_vec.extend(o.completed_rounds_vec);
        for i in 0..4 {
            self.seat_wins[i] += o.seat_wins[i];
            self.seat_vp[i] += o.seat_vp[i];
            self.win_vp_buckets[i] += o.win_vp_buckets[i];
        }
        self.tiebreak_games += o.tiebreak_games;
        self.shared_tie_games += o.shared_tie_games;
        self.total_main_decisions += o.total_main_decisions;
        for ph in 0..3 {
            self.pure_decisions[ph] += o.pure_decisions[ph];
            self.mixed_decisions[ph] += o.mixed_decisions[ph];
            for a in 0..7 {
                self.phase_acts[ph][a] += o.phase_acts[ph][a];
            }
        }
        for a in 0..7 {
            self.p1_t1_acts[a] += o.p1_t1_acts[a];
            self.all_t1_acts[a] += o.all_t1_acts[a];
        }
        self.nash_gap_sum += o.nash_gap_sum;
        self.endgame_exact_calls += o.endgame_exact_calls;
        self.endgame_forced_wins += o.endgame_forced_wins;
        self.blind_reserves += o.blind_reserves;
        self.zero_gold_reserves += o.zero_gold_reserves;
        self.far_reserves_def6 += o.far_reserves_def6;
        self.discard_events += o.discard_events;
        self.total_t1_buys += o.total_t1_buys;
        self.clunky_5gem_0vp_t1 += o.clunky_5gem_0vp_t1;
        self.late_0vp_t1_r15 += o.late_0vp_t1_r15;
        self.r17_t1_buys += o.r17_t1_buys;
        self.take3_total += o.take3_total;
        self.take3_hot += o.take3_hot;
        self.rainbow_endgame_seats += o.rainbow_endgame_seats;
        self.table_first_t3_res_sum += o.table_first_t3_res_sum;
        self.table_first_t3_res_cnt += o.table_first_t3_res_cnt;
        self.seat_first_t3_res_cnt += o.seat_first_t3_res_cnt;
        self.seat_first_t3_res_round_sum += o.seat_first_t3_res_round_sum;
        self.seat_first_t3_res_def_sum += o.seat_first_t3_res_def_sum;
        self.seat_first_t3_res_def_cnt += o.seat_first_t3_res_def_cnt;
        self.seat_first_t3_bought += o.seat_first_t3_bought;
        self.win_seats += o.win_seats;
        self.win_vp += o.win_vp;
        self.win_cards += o.win_cards;
        self.win_t1 += o.win_t1;
        self.win_t2 += o.win_t2;
        self.win_t3 += o.win_t3;
        self.win_nobles += o.win_nobles;
        self.win_reserves += o.win_reserves;
        self.win_maxcol += o.win_maxcol;
        self.win_0_nob += o.win_0_nob;
        self.win_1_nob += o.win_1_nob;
        self.win_2p_nob += o.win_2p_nob;
        self.lose_seats += o.lose_seats;
        self.lose_vp += o.lose_vp;
        self.lose_cards += o.lose_cards;
        self.lose_t1 += o.lose_t1;
        self.lose_t2 += o.lose_t2;
        self.lose_t3 += o.lose_t3;
        self.lose_nobles += o.lose_nobles;
        self.lose_reserves += o.lose_reserves;
        self.lose_maxcol += o.lose_maxcol;
        for k in 0..10 {
            self.t1_cnt[k] += o.t1_cnt[k];
            self.t1_wins[k] += o.t1_wins[k];
        }
    }
}

fn simulate_base_game(seed: u64, tel: &mut BaseTel) {
    let mut rng = Rng::from_seed(seed ^ 0xD1B5_4A32_D192_ED03);
    let mut state = GameState::new(ExpansionConfig::default(), seed);
    let mut seat_res_cnt = [0u16; 4];
    let mut game_got_t3 = false;
    let mut seat_first_t3_cid: [Option<u8>; 4] = [None; 4];
    let mut seat_bought_first_t3 = [false; 4];
    let mut steps = 0usize;

    while !state.is_terminal() && steps < 600 {
        let p = state.current_player;
        let legal = legal_actions(&state);
        if legal.is_empty() {
            break;
        }
        if state.phase != TurnPhase::MainAction {
            if state.phase == TurnPhase::DiscardGem {
                tel.discard_events += 1;
            }
            let act = choose_micro_action(&state, &legal);
            let _ = apply_action(&mut state, act);
            steps += 1;
            continue;
        }

        let cfg = SolveConfig {
            simulations: 200,
            cfr_iterations: 120,
            threads: 1,
            use_endgame_solver: true,
            seed: seed.wrapping_mul(31).wrapping_add(steps as u64 * 17),
        };
        let rep = solve_hybrid(&state, None, &cfg);
        let act = rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0]);

        let rnd = state.round;
        let ph = if rnd <= 8 { 0 } else if rnd <= 16 { 1 } else { 2 };
        tel.total_main_decisions += 1;
        tel.nash_gap_sum += rep.epsilon_nash_gap;
        if rep.endgame_exact {
            tel.endgame_exact_calls += 1;
        }
        if rep.forced_win {
            tel.endgame_forced_wins += 1;
        }
        let top_freq = rep.moves.first().map(|m| m.gto_frequency).unwrap_or(1.0);
        if top_freq >= 0.90 {
            tel.pure_decisions[ph] += 1;
        } else if top_freq <= 0.75 {
            tel.mixed_decisions[ph] += 1;
        }

        // Turn 1 telemetry
        if rnd == 1 {
            let idx = match act {
                Action::TakeDistinct(m) => if is_board_hot_take3(&state, m) { 0 } else { 1 },
                Action::TakeTwo(_) => 2,
                Action::ReserveVisible(slot) => {
                    let t = state.board[slot as usize].card_id.map(|id| card_by_id(id).tier).unwrap_or(0);
                    3 + (t as usize).min(2)
                }
                Action::ReserveDeck(_) => 6,
                _ => 1,
            };
            tel.all_t1_acts[idx] += 1;
            if p == 0 {
                tel.p1_t1_acts[idx] += 1;
            }
        }

        // Action-type telemetry
        match act {
            Action::TakeDistinct(m) => {
                tel.phase_acts[ph][0] += 1;
                tel.take3_total += 1;
                if is_board_hot_take3(&state, m) {
                    tel.take3_hot += 1;
                }
            }
            Action::TakeTwo(_) => {
                tel.phase_acts[ph][1] += 1;
            }
            Action::BuyVisible { slot, .. } => {
                if let Some(cid) = state.board[slot as usize].card_id {
                    let c = card_by_id(cid);
                    tel.phase_acts[ph][2 + (c.tier as usize).min(2)] += 1;
                    if c.tier == 0 {
                        tel.total_t1_buys += 1;
                        let cost_sum: u8 = c.cost.iter().sum();
                        if cost_sum >= 5 && c.points == 0 {
                            tel.clunky_5gem_0vp_t1 += 1;
                        }
                        if rnd >= 15 && c.points == 0 {
                            tel.late_0vp_t1_r15 += 1;
                        }
                        if rnd >= 17 {
                            tel.r17_t1_buys += 1;
                        }
                    }
                }
            }
            Action::BuyReserved { idx, .. } => {
                let cid = state.players[p].reserved[idx as usize].card_id;
                let c = card_by_id(cid);
                tel.phase_acts[ph][2 + (c.tier as usize).min(2)] += 1;
                if seat_first_t3_cid[p] == Some(cid) {
                    seat_bought_first_t3[p] = true;
                }
                if c.tier == 0 {
                    tel.total_t1_buys += 1;
                    let cost_sum: u8 = c.cost.iter().sum();
                    if cost_sum >= 5 && c.points == 0 {
                        tel.clunky_5gem_0vp_t1 += 1;
                    }
                    if rnd >= 15 && c.points == 0 {
                        tel.late_0vp_t1_r15 += 1;
                    }
                    if rnd >= 17 {
                        tel.r17_t1_buys += 1;
                    }
                }
            }
            Action::ReserveVisible(slot) => {
                tel.phase_acts[ph][5] += 1;
                seat_res_cnt[p] += 1;
                if state.bank_gold == 0 {
                    tel.zero_gold_reserves += 1;
                }
                if let Some(cid) = state.board[slot as usize].card_id {
                    let c = card_by_id(cid);
                    let def = card_token_deficit(&state.players[p], c, false);
                    if def >= 6 {
                        tel.far_reserves_def6 += 1;
                    }
                    if c.tier == 2 {
                        if !game_got_t3 {
                            game_got_t3 = true;
                            tel.table_first_t3_res_sum += rnd as f64;
                            tel.table_first_t3_res_cnt += 1;
                        }
                        if seat_first_t3_cid[p].is_none() {
                            seat_first_t3_cid[p] = Some(cid);
                            tel.seat_first_t3_res_cnt += 1;
                            tel.seat_first_t3_res_round_sum += rnd as f64;
                            tel.seat_first_t3_res_def_sum += def as f64;
                            tel.seat_first_t3_res_def_cnt += 1;
                        }
                    }
                }
            }
            Action::ReserveDeck(d) => {
                tel.phase_acts[ph][6] += 1;
                tel.blind_reserves += 1;
                seat_res_cnt[p] += 1;
                if state.bank_gold == 0 {
                    tel.zero_gold_reserves += 1;
                }
                if d == 2 {
                    if !game_got_t3 {
                        game_got_t3 = true;
                        tel.table_first_t3_res_sum += rnd as f64;
                        tel.table_first_t3_res_cnt += 1;
                    }
                    if seat_first_t3_cid[p].is_none() {
                        seat_first_t3_cid[p] = state.decks[2].last().copied();
                        tel.seat_first_t3_res_cnt += 1;
                        tel.seat_first_t3_res_round_sum += rnd as f64;
                    }
                }
            }
            _ => {}
        }

        let _ = apply_action(&mut state, act);
        steps += 1;
    }

    tel.games += 1;
    // Note: state.round increments before GameOver (rules.rs), so completed rounds = round - 1
    tel.completed_rounds_vec.push(state.round.saturating_sub(1));

    let payoffs = state.terminal_payoffs();
    let max_vp = state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0);
    let tied_vp_cnt = state.players.iter().filter(|pl| pl.total_points() == max_vp).count();
    let winner_cnt = payoffs.iter().filter(|&&w| w > 0.0).count();
    if tied_vp_cnt > 1 && winner_cnt == 1 {
        tel.tiebreak_games += 1;
    }
    if winner_cnt > 1 {
        tel.shared_tie_games += 1;
    }

    let vp_b = if max_vp <= 15 { 0 } else if max_vp == 16 { 1 } else if max_vp == 17 { 2 } else { 3 };
    tel.win_vp_buckets[vp_b] += 1;

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let w = payoffs[p];
        tel.seat_wins[p] += w;
        tel.seat_vp[p] += pl.total_points() as f64;

        let mut t1 = 0usize;
        let mut t2 = 0usize;
        let mut t3 = 0usize;
        for &cid in &pl.purchased {
            match card_by_id(cid).tier {
                0 => t1 += 1,
                1 => t2 += 1,
                _ => t3 += 1,
            }
        }
        let max_col = pl.bonuses.iter().copied().max().unwrap_or(0);
        let min_col = pl.bonuses.iter().copied().min().unwrap_or(0);
        if max_col.saturating_sub(min_col) <= 1 && pl.card_count() >= 5 {
            tel.rainbow_endgame_seats += 1;
        }
        if seat_bought_first_t3[p] {
            tel.seat_first_t3_bought += 1;
        }

        let k = t1.min(9);
        tel.t1_cnt[k] += 1;
        tel.t1_wins[k] += w;

        if w > 0.0 {
            tel.win_seats += w;
            tel.win_vp += w * pl.total_points() as f64;
            tel.win_cards += w * pl.card_count() as f64;
            tel.win_t1 += w * t1 as f64;
            tel.win_t2 += w * t2 as f64;
            tel.win_t3 += w * t3 as f64;
            tel.win_nobles += w * pl.nobles.len() as f64;
            tel.win_reserves += w * seat_res_cnt[p] as f64;
            tel.win_maxcol += w * max_col as f64;
            match pl.nobles.len() {
                0 => tel.win_0_nob += w,
                1 => tel.win_1_nob += w,
                _ => tel.win_2p_nob += w,
            }
        }
        let l = 1.0 - w;
        if l > 0.0 {
            tel.lose_seats += l;
            tel.lose_vp += l * pl.total_points() as f64;
            tel.lose_cards += l * pl.card_count() as f64;
            tel.lose_t1 += l * t1 as f64;
            tel.lose_t2 += l * t2 as f64;
            tel.lose_t3 += l * t3 as f64;
            tel.lose_nobles += l * pl.nobles.len() as f64;
            tel.lose_reserves += l * seat_res_cnt[p] as f64;
            tel.lose_maxcol += l * max_col as f64;
        }
    }
}

fn run_base_1000_study(threads: usize) {
    let t0 = Instant::now();
    println!("Running {BASE_GAMES}-game Pure 4p Base Upgraded Hybrid GTO study across {threads} threads...");
    let per = BASE_GAMES / threads;
    let rem = BASE_GAMES % threads;
    let mut handles = Vec::new();
    for tid in 0..threads {
        let cnt = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut tel = BaseTel::default();
            for g in 0..cnt {
                let seed = 91_000_000u64 + (tid as u64) * 100_000 + (g as u64) + 1;
                simulate_base_game(seed, &mut tel);
            }
            tel
        }));
    }
    let mut tot = BaseTel::default();
    for h in handles {
        tot.merge(h.join().unwrap());
    }
    let secs = t0.elapsed().as_secs_f64();

    tot.completed_rounds_vec.sort_unstable();
    let n_r = tot.completed_rounds_vec.len().max(1);
    let mean_completed_round = tot.completed_rounds_vec.iter().map(|&x| x as f64).sum::<f64>() / n_r as f64;
    let med_round = tot.completed_rounds_vec[n_r / 2];
    let q25_round = tot.completed_rounds_vec[n_r / 4];
    let q75_round = tot.completed_rounds_vec[3 * n_r / 4];

    let g = tot.games.max(1) as f64;
    let d_all = tot.total_main_decisions.max(1) as f64;
    let ws = tot.win_seats.max(1.0);
    let ls = tot.lose_seats.max(1.0);

    println!(
        "Completed {} Pure 4p Base GTO games ({} decisions) in {:.1}s | Completed Rounds mean={:.2} (med={}, IQR=[{}..{}])",
        tot.games, tot.total_main_decisions, secs, mean_completed_round, med_round, q25_round, q75_round
    );
    println!(
        "  P1 Turn-1 Hot-Take3: {:.2}% | Seat Order: P1={:.2}% P2={:.2}% P3={:.2}% P4={:.2}%",
        100.0 * tot.p1_t1_acts[0] as f64 / g,
        100.0 * tot.seat_wins[0] / g,
        100.0 * tot.seat_wins[1] / g,
        100.0 * tot.seat_wins[2] / g,
        100.0 * tot.seat_wins[3] / g,
    );
    println!(
        "  Winners: VP={:.2} Cards={:.2} (T1:{:.2} T2:{:.2} T3:{:.2}) Nob={:.2} (0-Nob:{:.1}%) Res={:.2} | First-T3 conv={:.2}%",
        tot.win_vp / ws, tot.win_cards / ws, tot.win_t1 / ws, tot.win_t2 / ws, tot.win_t3 / ws,
        tot.win_nobles / ws, 100.0 * tot.win_0_nob / ws, tot.win_reserves / ws,
        100.0 * tot.seat_first_t3_bought as f64 / tot.seat_first_t3_res_cnt.max(1) as f64
    );

    let t1_labels = ["Take 3 (Board-Hot)", "Take 3 (Off-Color)", "Take 2 Same", "Reserve T1", "Reserve T2", "Reserve T3", "Blind Reserve Deck"];
    let p1_t1_json: Vec<Json> = (0..7)
        .map(|i| Json::obj(vec![
            ("label", Json::Str(t1_labels[i].into())),
            ("count", Json::Num(tot.p1_t1_acts[i] as f64)),
            ("pct", Json::Num(r2(100.0 * tot.p1_t1_acts[i] as f64 / g))),
            ("all_seats_pct", Json::Num(r2(100.0 * tot.all_t1_acts[i] as f64 / (g * 4.0)))),
        ]))
        .collect();

    let act_labels = ["Take 3", "Take 2", "Buy T1", "Buy T2", "Buy T3", "Reserve Vis", "Blind Reserve"];
    let phase_names = ["Early (R1-8)", "Mid (R9-16)", "Endgame (R17+)"];
    let phase_json: Vec<Json> = (0..3)
        .map(|ph| {
            let sum = tot.phase_acts[ph].iter().sum::<u64>().max(1) as f64;
            let mix: Vec<Json> = (0..7)
                .map(|a| Json::obj(vec![
                    ("action", Json::Str(act_labels[a].into())),
                    ("pct", Json::Num(r2(100.0 * tot.phase_acts[ph][a] as f64 / sum))),
                ]))
                .collect();
            Json::obj(vec![
                ("phase", Json::Str(phase_names[ph].into())),
                ("decisions", Json::Num(sum)),
                ("pure_pct_of_all", Json::Num(r2(100.0 * tot.pure_decisions[ph] as f64 / sum))),
                ("mixed_pct_of_all", Json::Num(r2(100.0 * tot.mixed_decisions[ph] as f64 / sum))),
                ("mix", Json::Arr(mix)),
            ])
        })
        .collect();

    let t1_curve: Vec<Json> = (0..10)
        .map(|k| {
            let lbl = if k == 9 { "9+".into() } else { k.to_string() };
            let c = tot.t1_cnt[k].max(1) as f64;
            Json::obj(vec![
                ("label", Json::Str(lbl)),
                ("count", Json::Num(tot.t1_cnt[k] as f64)),
                ("win_rate", Json::Num(r2(100.0 * tot.t1_wins[k] / c))),
                ("share_of_winners", Json::Num(r2(100.0 * tot.t1_wins[k] / ws))),
            ])
        })
        .collect();

    let seat_json: Vec<Json> = (0..4)
        .map(|p| Json::obj(vec![
            ("seat", Json::Str(format!("P{}", p + 1))),
            ("win_rate", Json::Num(r2(100.0 * tot.seat_wins[p] / g))),
            ("avg_vp", Json::Num(r2(tot.seat_vp[p] / g))),
        ]))
        .collect();

    let out = Json::obj(vec![
        ("study", Json::Str("1,000-Game Pure 4-Player Base Upgraded Hybrid GTO Study".into())),
        ("solver_version", Json::Str("Wave 2 Upgraded (Bank Scarcity + Info-Safe Full-Orbit CFR + Endgame Tie-Break/Noble Sniping)".into())),
        ("config", Json::Str("200 SO-ISMCTS sims + 120 3-world Full-Orbit DCFR + Exact Max^n Endgame".into())),
        ("games", Json::Num(g)),
        ("seats", Json::Num(g * 4.0)),
        ("main_decisions", Json::Num(d_all)),
        ("sim_seconds", Json::Num(r2(secs))),
        ("avg_completed_rounds", Json::Num(r2(mean_completed_round))),
        ("median_completed_rounds", Json::Num(med_round as f64)),
        ("iqr_completed_rounds", Json::Arr(vec![Json::Num(q25_round as f64), Json::Num(q75_round as f64)])),
        ("tiebreak_pct", Json::Num(r2(100.0 * tot.tiebreak_games as f64 / g))),
        ("shared_ties_pct", Json::Num(r2(100.0 * tot.shared_tie_games as f64 / g))),
        ("seat_order", Json::Arr(seat_json)),
        ("p1_turn1", Json::Arr(p1_t1_json)),
        ("phase_profile", Json::Arr(phase_json)),
        ("t1_curve_gto", Json::Arr(t1_curve)),
        ("winners", Json::obj(vec![
            ("avg_vp", Json::Num(r2(tot.win_vp / ws))),
            ("avg_cards", Json::Num(r2(tot.win_cards / ws))),
            ("avg_t1", Json::Num(r2(tot.win_t1 / ws))),
            ("avg_t2", Json::Num(r2(tot.win_t2 / ws))),
            ("avg_t3", Json::Num(r2(tot.win_t3 / ws))),
            ("avg_nobles", Json::Num(r2(tot.win_nobles / ws))),
            ("avg_reserves", Json::Num(r2(tot.win_reserves / ws))),
            ("avg_maxcol", Json::Num(r2(tot.win_maxcol / ws))),
            ("zero_noble_pct", Json::Num(r2(100.0 * tot.win_0_nob / ws))),
            ("one_noble_pct", Json::Num(r2(100.0 * tot.win_1_nob / ws))),
            ("two_plus_noble_pct", Json::Num(r2(100.0 * tot.win_2p_nob / ws))),
        ])),
        ("losers", Json::obj(vec![
            ("avg_vp", Json::Num(r2(tot.lose_vp / ls))),
            ("avg_cards", Json::Num(r2(tot.lose_cards / ls))),
            ("avg_t1", Json::Num(r2(tot.lose_t1 / ls))),
            ("avg_t2", Json::Num(r2(tot.lose_t2 / ls))),
            ("avg_t3", Json::Num(r2(tot.lose_t3 / ls))),
            ("avg_nobles", Json::Num(r2(tot.lose_nobles / ls))),
            ("avg_reserves", Json::Num(r2(tot.lose_reserves / ls))),
            ("avg_maxcol", Json::Num(r2(tot.lose_maxcol / ls))),
        ])),
        ("winning_vp_pcts", Json::obj(vec![
            ("15", Json::Num(r2(100.0 * tot.win_vp_buckets[0] as f64 / g))),
            ("16", Json::Num(r2(100.0 * tot.win_vp_buckets[1] as f64 / g))),
            ("17", Json::Num(r2(100.0 * tot.win_vp_buckets[2] as f64 / g))),
            ("18+", Json::Num(r2(100.0 * tot.win_vp_buckets[3] as f64 / g))),
        ])),
        ("t3_reserve_conversion", Json::obj(vec![
            ("table_first_t3_round", Json::Num(r2(tot.table_first_t3_res_sum / tot.table_first_t3_res_cnt.max(1) as f64))),
            ("seat_first_t3_round", Json::Num(r2(tot.seat_first_t3_res_round_sum / tot.seat_first_t3_res_cnt.max(1) as f64))),
            ("seats_with_t3_reserve", Json::Num(tot.seat_first_t3_res_cnt as f64)),
            ("first_t3_bought", Json::Num(tot.seat_first_t3_bought as f64)),
            ("conversion_pct", Json::Num(r2(100.0 * tot.seat_first_t3_bought as f64 / tot.seat_first_t3_res_cnt.max(1) as f64))),
            ("avg_visible_deficit", Json::Num(r2(tot.seat_first_t3_res_def_sum / tot.seat_first_t3_res_def_cnt.max(1) as f64))),
        ])),
        ("never_does", Json::obj(vec![
            ("blind_reserve_pct_of_turns", Json::Num(r3(100.0 * tot.blind_reserves as f64 / d_all))),
            ("zero_gold_reserve_pct_of_turns", Json::Num(r3(100.0 * tot.zero_gold_reserves as f64 / d_all))),
            ("far_reserve_def6_pct_of_turns", Json::Num(r3(100.0 * tot.far_reserves_def6 as f64 / d_all))),
            ("hand_cap_discard_pct_of_turns", Json::Num(r2(100.0 * tot.discard_events as f64 / d_all))),
            ("clunky_5gem_0vp_pct_of_t1", Json::Num(r2(100.0 * tot.clunky_5gem_0vp_t1 as f64 / tot.total_t1_buys.max(1) as f64))),
            ("late_0vp_t1_r15_pct_of_t1", Json::Num(r2(100.0 * tot.late_0vp_t1_r15 as f64 / tot.total_t1_buys.max(1) as f64))),
            ("r17_plus_t1_share_pct", Json::Num(r2(100.0 * tot.r17_t1_buys as f64 / tot.total_t1_buys.max(1) as f64))),
            ("take3_hot_share_pct", Json::Num(r2(100.0 * tot.take3_hot as f64 / tot.take3_total.max(1) as f64))),
            ("rainbow_endgame_pct", Json::Num(r2(100.0 * tot.rainbow_endgame_seats as f64 / (g * 4.0)))),
        ])),
        ("dcfr_metrics", Json::obj(vec![
            ("mean_local_root_gap_pct", Json::Num(r3(100.0 * tot.nash_gap_sum / d_all))),
            ("endgame_exact_calls", Json::Num(tot.endgame_exact_calls as f64)),
            ("endgame_forced_wins", Json::Num(tot.endgame_forced_wins as f64)),
        ])),
    ]);

    let out_path = "../overnight_pack/studies/base_1000_gto.json";
    let mut f = File::create(out_path).expect("create base_1000_gto.json");
    f.write_all(out.to_string().as_bytes()).expect("write");
    println!("Wrote {out_path}!");
}

// ============================================================================
// PART 2: 4 x 160-GAME EXPANSION HYBRID GTO STUDIES
// ============================================================================

#[derive(Default)]
struct ExpTel {
    games: u64,
    decisions: u64,
    completed_round_sum: f64,
    seat_wins: [f64; 4],
    seat_vp: [f64; 4],
    win_seats: f64,
    win_vp: f64,
    win_cards: f64,
    win_t1: f64,
    win_t2: f64,
    win_t3: f64,
    win_reserves: f64,
    lose_seats: f64,
    lose_vp: f64,
    lose_cards: f64,
    take3_cnt: u64,
    take2_cnt: u64,
    buy_cnt: u64,
    res_cnt: u64,

    // Cities-specific
    city_appeared: [u64; 14],
    city_claimed: [u64; 14],
    city_won: [f64; 14],
    multi_city_tie_games: u64,
    city_win_vp_sum: f64,
    city_win_cnt: f64,

    // Trading Posts-specific
    tp_unlock_seats: [u64; 5],
    tp_unlock_wins: [f64; 5],
    tp_no_unlock_seats: [u64; 5],
    tp_no_unlock_wins: [f64; 5],
    tp_bonus_gems_buy: u64,
    tp_bonus_gems_take2: u64,
    tp_win_coats: f64,
    tp_lose_coats: f64,

    // Orient-specific (power idx: 0=Satchel, 1=DoubleGold, 2=DoubleBonus, 3=ReserveNoble, 4=SatchelCascade1, 5=DiscardBonuses, 6=Cascade2)
    orient_buys_by_power: [u64; 7],
    orient_seat_has: [u64; 7],
    orient_seat_has_wins: [f64; 7],
    orient_seat_no: [u64; 7],
    orient_seat_no_wins: [f64; 7],
    orient_win_cards: f64,
    orient_lose_cards: f64,
    orient_reserved_nobles_total: u64,
    orient_reserved_nobles_claimed: u64,

    // Strongholds-specific
    sh_placements: u64,
    sh_moves: u64,
    sh_removals: u64,
    sh_reached_2_towers: u64,
    sh_2_tower_broken_by_opp: u64,
    sh_reached_3_towers: u64,
    sh_conquest_buys: u64,
    sh_conquest_skipped: u64,
    sh_seats_with_conquest: u64,
    sh_seats_with_conquest_wins: f64,
    sh_seats_no_conquest: u64,
    sh_seats_no_conquest_wins: f64,
    sh_seats_with_removal: u64,
    sh_seats_with_removal_wins: f64,
    sh_win_removals: f64,
    sh_lose_removals: f64,
    sh_placements_by_tier: [u64; 3],
}

impl ExpTel {
    fn merge(&mut self, o: ExpTel) {
        self.games += o.games;
        self.decisions += o.decisions;
        self.completed_round_sum += o.completed_round_sum;
        for i in 0..4 {
            self.seat_wins[i] += o.seat_wins[i];
            self.seat_vp[i] += o.seat_vp[i];
        }
        self.win_seats += o.win_seats;
        self.win_vp += o.win_vp;
        self.win_cards += o.win_cards;
        self.win_t1 += o.win_t1;
        self.win_t2 += o.win_t2;
        self.win_t3 += o.win_t3;
        self.win_reserves += o.win_reserves;
        self.lose_seats += o.lose_seats;
        self.lose_vp += o.lose_vp;
        self.lose_cards += o.lose_cards;
        self.take3_cnt += o.take3_cnt;
        self.take2_cnt += o.take2_cnt;
        self.buy_cnt += o.buy_cnt;
        self.res_cnt += o.res_cnt;

        for i in 0..14 {
            self.city_appeared[i] += o.city_appeared[i];
            self.city_claimed[i] += o.city_claimed[i];
            self.city_won[i] += o.city_won[i];
        }
        self.multi_city_tie_games += o.multi_city_tie_games;
        self.city_win_vp_sum += o.city_win_vp_sum;
        self.city_win_cnt += o.city_win_cnt;

        for i in 0..5 {
            self.tp_unlock_seats[i] += o.tp_unlock_seats[i];
            self.tp_unlock_wins[i] += o.tp_unlock_wins[i];
            self.tp_no_unlock_seats[i] += o.tp_no_unlock_seats[i];
            self.tp_no_unlock_wins[i] += o.tp_no_unlock_wins[i];
        }
        self.tp_bonus_gems_buy += o.tp_bonus_gems_buy;
        self.tp_bonus_gems_take2 += o.tp_bonus_gems_take2;
        self.tp_win_coats += o.tp_win_coats;
        self.tp_lose_coats += o.tp_lose_coats;

        for i in 0..7 {
            self.orient_buys_by_power[i] += o.orient_buys_by_power[i];
            self.orient_seat_has[i] += o.orient_seat_has[i];
            self.orient_seat_has_wins[i] += o.orient_seat_has_wins[i];
            self.orient_seat_no[i] += o.orient_seat_no[i];
            self.orient_seat_no_wins[i] += o.orient_seat_no_wins[i];
        }
        self.orient_win_cards += o.orient_win_cards;
        self.orient_lose_cards += o.orient_lose_cards;
        self.orient_reserved_nobles_total += o.orient_reserved_nobles_total;
        self.orient_reserved_nobles_claimed += o.orient_reserved_nobles_claimed;

        self.sh_placements += o.sh_placements;
        self.sh_moves += o.sh_moves;
        self.sh_removals += o.sh_removals;
        self.sh_reached_2_towers += o.sh_reached_2_towers;
        self.sh_2_tower_broken_by_opp += o.sh_2_tower_broken_by_opp;
        self.sh_reached_3_towers += o.sh_reached_3_towers;
        self.sh_conquest_buys += o.sh_conquest_buys;
        self.sh_conquest_skipped += o.sh_conquest_skipped;
        self.sh_seats_with_conquest += o.sh_seats_with_conquest;
        self.sh_seats_with_conquest_wins += o.sh_seats_with_conquest_wins;
        self.sh_seats_no_conquest += o.sh_seats_no_conquest;
        self.sh_seats_no_conquest_wins += o.sh_seats_no_conquest_wins;
        self.sh_seats_with_removal += o.sh_seats_with_removal;
        self.sh_seats_with_removal_wins += o.sh_seats_with_removal_wins;
        self.sh_win_removals += o.sh_win_removals;
        self.sh_lose_removals += o.sh_lose_removals;
        for t in 0..3 {
            self.sh_placements_by_tier[t] += o.sh_placements_by_tier[t];
        }
    }
}

fn orient_power_idx(p: OrientPower) -> Option<usize> {
    match p {
        OrientPower::Satchel => Some(0),
        OrientPower::DoubleGold => Some(1),
        OrientPower::DoubleBonus => Some(2),
        OrientPower::ReserveNoble => Some(3),
        OrientPower::SatchelCascade1 => Some(4),
        OrientPower::DiscardBonuses(_) => Some(5),
        OrientPower::Cascade2 => Some(6),
        OrientPower::None => None,
    }
}

fn simulate_expansion_game(exp: ExpansionConfig, seed: u64, tel: &mut ExpTel) {
    let mut rng = Rng::from_seed(seed ^ 0xA1B2_C3D4_E5F6_7891);
    let mut state = GameState::new(exp, seed);
    if exp.cities {
        for &cid in &state.cities {
            tel.city_appeared[cid as usize] += 1;
        }
    }

    let mut seat_res_cnt = [0u16; 4];
    let mut seat_orient_mask = [0u8; 4];
    let mut seat_orient_cnt = [0u16; 4];
    let mut seat_res_nobles: [Vec<u8>; 4] = Default::default();
    let mut seat_conquests = [0u16; 4];
    let mut seat_removals = [0u16; 4];
    let mut steps = 0usize;

    while !state.is_terminal() && steps < 900 {
        let p = state.current_player;
        let legal = legal_actions(&state);
        if legal.is_empty() {
            break;
        }
        let phase = state.phase;
        let act = if phase == TurnPhase::MainAction {
            let cfg = SolveConfig {
                simulations: 200,
                cfr_iterations: 120,
                threads: 1,
                use_endgame_solver: true,
                seed: seed.wrapping_mul(37).wrapping_add(steps as u64 * 19 + 5),
            };
            let rep = solve_hybrid(&state, None, &cfg);
            tel.decisions += 1;
            rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0])
        } else {
            choose_micro_action(&state, &legal)
        };

        // Track expansion-specific mechanics
        match act {
            Action::TakeDistinct(_) if phase == TurnPhase::MainAction => tel.take3_cnt += 1,
            Action::TakeTwo(_) if phase == TurnPhase::MainAction => tel.take2_cnt += 1,
            Action::BuyVisible { slot, .. } => {
                tel.buy_cnt += 1;
                if let Some(cid) = state.board[slot as usize].card_id {
                    let c = card_by_id(cid);
                    if c.is_orient {
                        seat_orient_cnt[p] += 1;
                        if let Some(pi) = orient_power_idx(c.power) {
                            tel.orient_buys_by_power[pi] += 1;
                            seat_orient_mask[p] |= 1 << pi;
                        }
                    }
                }
            }
            Action::BuyReserved { idx, .. } => {
                tel.buy_cnt += 1;
                let cid = state.players[p].reserved[idx as usize].card_id;
                let c = card_by_id(cid);
                if c.is_orient {
                    seat_orient_cnt[p] += 1;
                    if let Some(pi) = orient_power_idx(c.power) {
                        tel.orient_buys_by_power[pi] += 1;
                        seat_orient_mask[p] |= 1 << pi;
                    }
                }
            }
            Action::ReserveVisible(_) | Action::ReserveDeck(_) => {
                tel.res_cnt += 1;
                seat_res_cnt[p] += 1;
            }
            Action::TakeBonusGem(_) => {
                if matches!(phase, TurnPhase::TpBonusGemOnBuy { .. }) {
                    tel.tp_bonus_gems_buy += 1;
                } else if matches!(phase, TurnPhase::TpBonusGemOnTake2 { .. }) {
                    tel.tp_bonus_gems_take2 += 1;
                }
            }
            Action::ReserveNoble(n_idx) => {
                if let Some(&nid) = state.nobles.get(n_idx as usize) {
                    tel.orient_reserved_nobles_total += 1;
                    seat_res_nobles[p].push(nid);
                }
            }
            Action::PlaceStronghold(slot) => {
                tel.sh_placements += 1;
                let tier = (slot / 6) as usize;
                if tier < 3 {
                    tel.sh_placements_by_tier[tier] += 1;
                }
                let prev = if state.board[slot as usize].stronghold_owner == Some(p as u8) {
                    state.board[slot as usize].stronghold_count
                } else {
                    0
                };
                if prev == 1 {
                    tel.sh_reached_2_towers += 1;
                } else if prev == 2 {
                    tel.sh_reached_3_towers += 1;
                }
            }
            Action::MoveStronghold { to, .. } => {
                tel.sh_moves += 1;
                let prev = if state.board[to as usize].stronghold_owner == Some(p as u8) {
                    state.board[to as usize].stronghold_count
                } else {
                    0
                };
                if prev == 1 {
                    tel.sh_reached_2_towers += 1;
                } else if prev == 2 {
                    tel.sh_reached_3_towers += 1;
                }
            }
            Action::RemoveStronghold(slot) => {
                tel.sh_removals += 1;
                seat_removals[p] += 1;
                if state.board[slot as usize].stronghold_count >= 2 {
                    tel.sh_2_tower_broken_by_opp += 1;
                }
            }
            Action::ConquestBuy { .. } => {
                tel.sh_conquest_buys += 1;
                seat_conquests[p] += 1;
            }
            Action::SkipConquest => {
                tel.sh_conquest_skipped += 1;
            }
            _ => {}
        }

        let _ = apply_action(&mut state, act);
        steps += 1;
    }

    tel.games += 1;
    tel.completed_round_sum += state.round.saturating_sub(1) as f64;
    let payoffs = state.terminal_payoffs();

    if exp.cities {
        let city_holders = state.players.iter().filter(|pl| pl.claimed_city.is_some()).count();
        if city_holders >= 2 {
            tel.multi_city_tie_games += 1;
        }
    }

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let w = payoffs[p];
        let l = 1.0 - w;
        tel.seat_wins[p] += w;
        tel.seat_vp[p] += pl.total_points() as f64;

        let mut t1 = 0usize;
        let mut t2 = 0usize;
        let mut t3 = 0usize;
        for &cid in &pl.purchased {
            match card_by_id(cid).tier {
                0 => t1 += 1,
                1 => t2 += 1,
                _ => t3 += 1,
            }
        }
        if w > 0.0 {
            tel.win_seats += w;
            tel.win_vp += w * pl.total_points() as f64;
            tel.win_cards += w * pl.card_count() as f64;
            tel.win_t1 += w * t1 as f64;
            tel.win_t2 += w * t2 as f64;
            tel.win_t3 += w * t3 as f64;
            tel.win_reserves += w * seat_res_cnt[p] as f64;
        }
        if l > 0.0 {
            tel.lose_seats += l;
            tel.lose_vp += l * pl.total_points() as f64;
            tel.lose_cards += l * pl.card_count() as f64;
        }

        if exp.cities {
            if let Some(cid) = pl.claimed_city {
                tel.city_claimed[cid as usize] += 1;
                tel.city_won[cid as usize] += w;
                if w > 0.0 {
                    tel.city_win_vp_sum += w * pl.total_points() as f64;
                    tel.city_win_cnt += w;
                }
            }
        }

        if exp.trading_posts {
            let coats = pl.coat_of_arms_count() as f64;
            tel.tp_win_coats += w * coats;
            tel.tp_lose_coats += l * coats;
            for ti in 0..5 {
                if (pl.trading_posts_mask & (1 << ti)) != 0 {
                    tel.tp_unlock_seats[ti] += 1;
                    tel.tp_unlock_wins[ti] += w;
                } else {
                    tel.tp_no_unlock_seats[ti] += 1;
                    tel.tp_no_unlock_wins[ti] += w;
                }
            }
        }

        if exp.orient {
            tel.orient_win_cards += w * seat_orient_cnt[p] as f64;
            tel.orient_lose_cards += l * seat_orient_cnt[p] as f64;
            for &rn in &seat_res_nobles[p] {
                if pl.nobles.contains(&rn) {
                    tel.orient_reserved_nobles_claimed += 1;
                }
            }
            for pi in 0..7 {
                if (seat_orient_mask[p] & (1 << pi)) != 0 {
                    tel.orient_seat_has[pi] += 1;
                    tel.orient_seat_has_wins[pi] += w;
                } else {
                    tel.orient_seat_no[pi] += 1;
                    tel.orient_seat_no_wins[pi] += w;
                }
            }
        }

        if exp.strongholds {
            tel.sh_win_removals += w * seat_removals[p] as f64;
            tel.sh_lose_removals += l * seat_removals[p] as f64;
            if seat_conquests[p] > 0 {
                tel.sh_seats_with_conquest += 1;
                tel.sh_seats_with_conquest_wins += w;
            } else {
                tel.sh_seats_no_conquest += 1;
                tel.sh_seats_no_conquest_wins += w;
            }
            if seat_removals[p] > 0 {
                tel.sh_seats_with_removal += 1;
                tel.sh_seats_with_removal_wins += w;
            }
        }
    }
}

fn run_single_expansion_study(name: &str, exp: ExpansionConfig, seed_base: u64, threads: usize) -> Json {
    let t0 = Instant::now();
    println!("Running {EXP_GAMES}-game {name} Hybrid GTO study across {threads} threads...");
    let per = EXP_GAMES / threads;
    let rem = EXP_GAMES % threads;
    let mut handles = Vec::new();
    for tid in 0..threads {
        let cnt = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut tel = ExpTel::default();
            for g in 0..cnt {
                let seed = seed_base + (tid as u64) * 10_000 + (g as u64) + 1;
                simulate_expansion_game(exp, seed, &mut tel);
            }
            tel
        }));
    }
    let mut tot = ExpTel::default();
    for h in handles {
        tot.merge(h.join().unwrap());
    }
    let secs = t0.elapsed().as_secs_f64();
    let g = tot.games.max(1) as f64;
    let seats = g * 4.0;
    let ws = tot.win_seats.max(1.0);
    let ls = tot.lose_seats.max(1.0);
    let dec = tot.decisions.max(1) as f64;

    println!(
        "  [{name}] {EXP_GAMES} games ({} decisions) in {:.1}s | avg completed round={:.2} | win VP={:.2} cards={:.2} | P1={:.1}% P2={:.1}% P3={:.1}% P4={:.1}%",
        tot.decisions, secs, tot.completed_round_sum / g, tot.win_vp / ws, tot.win_cards / ws,
        100.0 * tot.seat_wins[0] / g, 100.0 * tot.seat_wins[1] / g,
        100.0 * tot.seat_wins[2] / g, 100.0 * tot.seat_wins[3] / g
    );

    let seat_json: Vec<Json> = (0..4)
        .map(|p| Json::obj(vec![
            ("seat", Json::Str(format!("P{}", p + 1))),
            ("win_rate", Json::Num(r2(100.0 * tot.seat_wins[p] / g))),
            ("avg_vp", Json::Num(r2(tot.seat_vp[p] / g))),
        ]))
        .collect();

    let mut fields = vec![
        ("name", Json::Str(name.into())),
        ("games", Json::Num(g)),
        ("seats", Json::Num(seats)),
        ("main_decisions", Json::Num(dec)),
        ("sim_seconds", Json::Num(r2(secs))),
        ("avg_completed_rounds", Json::Num(r2(tot.completed_round_sum / g))),
        ("seat_order", Json::Arr(seat_json)),
        ("action_mix_pct", Json::obj(vec![
            ("take3", Json::Num(r2(100.0 * tot.take3_cnt as f64 / dec))),
            ("take2", Json::Num(r2(100.0 * tot.take2_cnt as f64 / dec))),
            ("buy", Json::Num(r2(100.0 * tot.buy_cnt as f64 / dec))),
            ("reserve", Json::Num(r2(100.0 * tot.res_cnt as f64 / dec))),
        ])),
        ("winners", Json::obj(vec![
            ("avg_vp", Json::Num(r2(tot.win_vp / ws))),
            ("avg_cards", Json::Num(r2(tot.win_cards / ws))),
            ("avg_t1", Json::Num(r2(tot.win_t1 / ws))),
            ("avg_t2", Json::Num(r2(tot.win_t2 / ws))),
            ("avg_t3", Json::Num(r2(tot.win_t3 / ws))),
            ("avg_reserves", Json::Num(r2(tot.win_reserves / ws))),
        ])),
        ("losers", Json::obj(vec![
            ("avg_vp", Json::Num(r2(tot.lose_vp / ls))),
            ("avg_cards", Json::Num(r2(tot.lose_cards / ls))),
        ])),
    ];

    if exp.cities {
        let mut city_rows = Vec::new();
        for cid in 0..14u8 {
            let ct = city_by_id(cid);
            let app = tot.city_appeared[cid as usize];
            let clm = tot.city_claimed[cid as usize];
            city_rows.push(Json::obj(vec![
                ("id", Json::Num(cid as f64)),
                ("name", Json::Str(ct.name.into())),
                ("points_req", Json::Num(ct.points_req as f64)),
                ("appeared", Json::Num(app as f64)),
                ("claimed", Json::Num(clm as f64)),
                ("claim_rate_when_present_pct", Json::Num(r2(100.0 * clm as f64 / app.max(1) as f64))),
                ("win_rate_when_claimed_pct", Json::Num(r2(100.0 * tot.city_won[cid as usize] / clm.max(1) as f64))),
            ]));
        }
        fields.push(("cities_insights", Json::obj(vec![
            ("multi_city_tie_games_pct", Json::Num(r2(100.0 * tot.multi_city_tie_games as f64 / g))),
            ("avg_city_winner_vp", Json::Num(r2(tot.city_win_vp_sum / tot.city_win_cnt.max(1.0)))),
            ("by_city_tile", Json::Arr(city_rows)),
        ])));
    }

    if exp.trading_posts {
        let mut tp_rows = Vec::new();
        for tp in TradingPost::ALL {
            let ti = tp as usize;
            let u = tot.tp_unlock_seats[ti];
            let nu = tot.tp_no_unlock_seats[ti];
            tp_rows.push(Json::obj(vec![
                ("id", Json::Num(ti as f64)),
                ("name", Json::Str(tp.name().into())),
                ("unlock_rate_pct", Json::Num(r2(100.0 * u as f64 / seats))),
                ("wr_with_power_pct", Json::Num(r2(100.0 * tot.tp_unlock_wins[ti] / u.max(1) as f64))),
                ("wr_without_power_pct", Json::Num(r2(100.0 * tot.tp_no_unlock_wins[ti] / nu.max(1) as f64))),
            ]));
        }
        fields.push(("trading_posts_insights", Json::obj(vec![
            ("winner_avg_coats", Json::Num(r2(tot.tp_win_coats / ws))),
            ("loser_avg_coats", Json::Num(r2(tot.tp_lose_coats / ls))),
            ("avg_bonus_gems_on_buy_per_game", Json::Num(r2(tot.tp_bonus_gems_buy as f64 / g))),
            ("avg_bonus_gems_on_take2_per_game", Json::Num(r2(tot.tp_bonus_gems_take2 as f64 / g))),
            ("by_power", Json::Arr(tp_rows)),
        ])));
    }

    if exp.orient {
        let pnames = ["Satchel", "DoubleGold", "DoubleBonus", "ReserveNoble", "SatchelCascade1", "DiscardBonuses", "Cascade2"];
        let mut orows = Vec::new();
        for pi in 0..7 {
            let h = tot.orient_seat_has[pi];
            let nh = tot.orient_seat_no[pi];
            orows.push(Json::obj(vec![
                ("power", Json::Str(pnames[pi].into())),
                ("total_buys", Json::Num(tot.orient_buys_by_power[pi] as f64)),
                ("buys_per_game", Json::Num(r2(tot.orient_buys_by_power[pi] as f64 / g))),
                ("seat_adoption_pct", Json::Num(r2(100.0 * h as f64 / seats))),
                ("wr_with_power_pct", Json::Num(r2(100.0 * tot.orient_seat_has_wins[pi] / h.max(1) as f64))),
                ("wr_without_power_pct", Json::Num(r2(100.0 * tot.orient_seat_no_wins[pi] / nh.max(1) as f64))),
            ]));
        }
        fields.push(("orient_insights", Json::obj(vec![
            ("winner_avg_orient_cards", Json::Num(r2(tot.orient_win_cards / ws))),
            ("loser_avg_orient_cards", Json::Num(r2(tot.orient_lose_cards / ls))),
            ("reserved_nobles_total", Json::Num(tot.orient_reserved_nobles_total as f64)),
            ("reserved_nobles_claimed_pct", Json::Num(r2(100.0 * tot.orient_reserved_nobles_claimed as f64 / tot.orient_reserved_nobles_total.max(1) as f64))),
            ("by_power", Json::Arr(orows)),
        ])));
    }

    if exp.strongholds {
        let trap_rate = 100.0 * tot.sh_2_tower_broken_by_opp as f64 / tot.sh_reached_2_towers.max(1) as f64;
        let conv_rate = 100.0 * tot.sh_conquest_buys as f64 / tot.sh_reached_2_towers.max(1) as f64;
        fields.push(("strongholds_insights", Json::obj(vec![
            ("placements_per_game", Json::Num(r2(tot.sh_placements as f64 / g))),
            ("moves_per_game", Json::Num(r2(tot.sh_moves as f64 / g))),
            ("removals_per_game", Json::Num(r2(tot.sh_removals as f64 / g))),
            ("reached_2_towers_total", Json::Num(tot.sh_reached_2_towers as f64)),
            ("broken_at_2plus_towers_total", Json::Num(tot.sh_2_tower_broken_by_opp as f64)),
            ("reached_3_towers_total", Json::Num(tot.sh_reached_3_towers as f64)),
            ("conquest_buys_total", Json::Num(tot.sh_conquest_buys as f64)),
            ("conquest_buys_per_game", Json::Num(r2(tot.sh_conquest_buys as f64 / g))),
            ("conquest_trap_disruption_pct", Json::Num(r2(trap_rate))),
            ("two_tower_to_conquest_conv_pct", Json::Num(r2(conv_rate))),
            ("wr_with_conquest_pct", Json::Num(r2(100.0 * tot.sh_seats_with_conquest_wins / tot.sh_seats_with_conquest.max(1) as f64))),
            ("wr_without_conquest_pct", Json::Num(r2(100.0 * tot.sh_seats_no_conquest_wins / tot.sh_seats_no_conquest.max(1) as f64))),
            ("seats_with_conquest", Json::Num(tot.sh_seats_with_conquest as f64)),
            ("winner_avg_removals", Json::Num(r2(tot.sh_win_removals / ws))),
            ("loser_avg_removals", Json::Num(r2(tot.sh_lose_removals / ls))),
            ("placements_by_tier_pct", Json::Arr(vec![
                Json::Num(r2(100.0 * tot.sh_placements_by_tier[0] as f64 / tot.sh_placements.max(1) as f64)),
                Json::Num(r2(100.0 * tot.sh_placements_by_tier[1] as f64 / tot.sh_placements.max(1) as f64)),
                Json::Num(r2(100.0 * tot.sh_placements_by_tier[2] as f64 / tot.sh_placements.max(1) as f64)),
            ])),
        ])));
    }

    Json::obj(fields)
}

fn run_expansions_study(threads: usize) {
    let t0 = Instant::now();
    let cities = run_single_expansion_study("Cities", ExpansionConfig { cities: true, ..Default::default() }, 61_000_000, threads);
    let tp = run_single_expansion_study("Trading Posts", ExpansionConfig { trading_posts: true, ..Default::default() }, 62_000_000, threads);
    let orient = run_single_expansion_study("The Orient", ExpansionConfig { orient: true, ..Default::default() }, 63_000_000, threads);
    let strongholds = run_single_expansion_study("Strongholds", ExpansionConfig { strongholds: true, ..Default::default() }, 64_000_000, threads);

    let out = Json::obj(vec![
        ("study", Json::Str("4 x 160-Game Expansion Hybrid GTO Studies (Cities, Trading Posts, The Orient, Strongholds)".into())),
        ("solver_version", Json::Str("Wave 2 Upgraded Hybrid GTO (200 SO-ISMCTS + 120 3-World Full-Orbit DCFR + Exact Max^n)".into())),
        ("games_per_expansion", Json::Num(EXP_GAMES as f64)),
        ("total_expansion_games", Json::Num((EXP_GAMES * 4) as f64)),
        ("total_sim_seconds", Json::Num(r2(t0.elapsed().as_secs_f64()))),
        ("cities", cities),
        ("trading_posts", tp),
        ("orient", orient),
        ("strongholds", strongholds),
    ]);

    let out_path = "../overnight_pack/studies/expansions_gto_study.json";
    let mut f = File::create(out_path).expect("create expansions_gto_study.json");
    f.write_all(out.to_string().as_bytes()).expect("write");
    println!("Wrote {out_path} in {:.1}s total!", t0.elapsed().as_secs_f64());
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let mode = args.get(1).map(|s| s.as_str()).unwrap_or("all");
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);

    match mode {
        "expansions" => run_expansions_study(threads),
        "base" => run_base_1000_study(threads),
        _ => {
            run_expansions_study(threads);
            run_base_1000_study(threads);
        }
    }
}
