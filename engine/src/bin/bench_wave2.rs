use splendor_engine::data::{card_by_id, noble_by_id};
use splendor_engine::eval::{card_token_deficit, softmax_4};
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, compute_payment, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{
    Action, ExpansionConfig, TurnPhase, NUM_COLORS, NUM_PLAYERS, STANDARD_WIN_POINTS,
    TOTAL_BOARD_SLOTS,
};
use std::thread;
use std::time::Instant;

/// Exact frozen commit-967a190 Base 4p evaluator so GTO Eval 1-Ply stays 100% frozen during A/B testing!
fn evaluate_heuristic_4p_frozen(state: &GameState) -> [f64; NUM_PLAYERS] {
    if state.is_terminal() {
        return state.terminal_payoffs();
    }
    let mut scores = [0.0f64; NUM_PLAYERS];
    let game_progress = (state.round as f64 / 22.0).clamp(0.0, 1.0);

    let mut color_demand = [1.0f64; NUM_COLORS];
    for &nid in &state.nobles {
        let n = noble_by_id(nid);
        for c in 0..NUM_COLORS {
            if n.req[c] > 0 {
                color_demand[c] += 0.35;
            }
        }
    }
    let mut raw_cost_demand = [0.2f64; NUM_COLORS];
    for slot in 0..TOTAL_BOARD_SLOTS {
        if let Some(cid) = state.board[slot].card_id {
            let card = card_by_id(cid);
            let tier_w = match card.tier {
                0 => 1.45,
                1 => 1.05,
                _ => 0.45,
            };
            let b_align = card
                .bonus_color
                .map(|bc| 0.85 + 0.25 * (color_demand[bc as usize] - 1.0))
                .unwrap_or(1.0);
            let tot_cost: u8 = card.cost.iter().sum();
            let cheap_mult = if card.tier == 0 && tot_cost <= 4 { 1.35 } else { 1.0 };
            for c in 0..NUM_COLORS {
                if card.cost[c] > 0 {
                    raw_cost_demand[c] += (card.cost[c] as f64) * tier_w * b_align * cheap_mult;
                    if slot >= 6 {
                        color_demand[c] += (card.cost[c] as f64) * 0.04;
                    }
                }
            }
        }
    }
    let avg_cost_d = (raw_cost_demand.iter().sum::<f64>() / 5.0).max(1e-6);
    let mut gem_color_mult = [1.0f64; NUM_COLORS];
    for c in 0..NUM_COLORS {
        gem_color_mult[c] = (raw_cost_demand[c] / avg_cost_d).clamp(0.78, 1.24);
    }

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let pts = pl.total_points() as f64;
        let mut s = pts * 4.4;
        let target = STANDARD_WIN_POINTS as f64;
        if pts >= target {
            s += 42.0 + (pts - target) * 5.0;
        } else if pts >= 10.0 {
            s += (pts - 9.0) * (pts - 9.0) * 0.9;
        }

        let engine_weight = 2.65 - 0.85 * game_progress;
        for c in 0..NUM_COLORS {
            let b = pl.bonuses[c] as f64;
            let eff_b = if b <= 5.0 { b } else { 5.0 + (b - 5.0) * 0.45 };
            s += eff_b * engine_weight * (0.85 + 0.12 * color_demand[c].min(3.0));
        }

        let gem_sum = pl.gems.iter().sum::<u8>() as f64;
        let base_eff = if gem_sum <= 6.0 {
            gem_sum * 0.34
        } else {
            6.0 * 0.34 + (gem_sum - 6.0) * 0.18
        };
        let eff_gems = if gem_sum > 0.0 {
            let mut w_sum = 0.0;
            for c in 0..NUM_COLORS {
                w_sum += (pl.gems[c] as f64) * gem_color_mult[c];
            }
            base_eff * (w_sum / gem_sum)
        } else {
            0.0
        };
        s += eff_gems + (pl.gold as f64) * 0.46;

        let mut best_ready = 0.0f64;
        for slot in 0..TOTAL_BOARD_SLOTS {
            if let Some(cid) = state.board[slot].card_id {
                let card = card_by_id(cid);
                let def = card_token_deficit(pl, card, false);
                if def == 0 {
                    best_ready = best_ready.max((card.points as f64) * 0.35 + 0.25);
                } else if def == 1 && pl.card_count() <= 3 {
                    best_ready = best_ready.max((card.points as f64) * 0.12 + 0.10);
                }
            }
        }
        s += best_ready;

        for rc in &pl.reserved {
            let card = card_by_id(rc.card_id);
            let def = card_token_deficit(pl, card, false);
            if def <= 3 {
                s += (card.points as f64) * 0.30 / (1.0 + 0.5 * def as f64);
            } else if def >= 6 {
                s -= 0.30;
            }
        }

        let mut best_noble = 0.0f64;
        for &nid in &state.nobles {
            let n = noble_by_id(nid);
            let mut dist = 0u8;
            for c in 0..NUM_COLORS {
                dist += n.req[c].saturating_sub(pl.bonuses[c]);
            }
            if dist <= 3 {
                best_noble = best_noble.max((4.0 - dist as f64) * 1.35);
            }
        }
        s += best_noble;

        if pts >= 10.0 {
            s -= (pl.card_count() as f64) * 0.12;
        }
        if p == state.current_player {
            s += if state.final_round { 2.2 } else { 0.95 };
        }
        if state.final_round && p >= state.current_player {
            s += 2.6;
        }
        scores[p] = s;
    }

    let max_pts = state
        .players
        .iter()
        .map(|p| p.total_points())
        .max()
        .unwrap_or(0) as f64;
    let temp = if state.final_round {
        3.2
    } else {
        (6.6 - max_pts * 0.20).clamp(3.8, 6.6)
    };
    softmax_4(&scores, temp)
}

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
enum Opp {
    OverBuilder8 = 0,
    FrozenGtoEval1Ply = 1,
    NobleHunter = 2,
}

fn choose_frozen_opp_action(state: &GameState, opp: Opp, t1_bought: u8, rng: &mut Rng) -> Action {
    let legal = legal_actions(state);
    if legal.len() == 1 {
        return legal[0];
    }
    let p = state.current_player;
    if opp == Opp::FrozenGtoEval1Ply {
        let mut best_act = legal[0];
        let mut best_val = f64::NEG_INFINITY;
        for &act in &legal {
            let mut next = state.clone();
            let _ = apply_action(&mut next, act);
            let eq = evaluate_heuristic_4p_frozen(&next)[p] + rng.next_f64() * 1e-4;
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
            let def = card_token_deficit(pl, card, false);
            if def == 0 || def > 10 {
                continue;
            }
            let tier_pref = match opp {
                Opp::OverBuilder8 => {
                    if t1_bought < 8 {
                        if card.tier == 0 { 2.7 } else { 0.35 }
                    } else if card.tier >= 1 {
                        2.4 + (card.points as f64) * 0.8
                    } else {
                        0.25
                    }
                }
                Opp::NobleHunter => {
                    let n_align = card.bonus_color.map(|bc| noble_need[bc as usize]).unwrap_or(0.0);
                    let tier_b = if cur_bonuses < 7 && card.tier == 0 { 1.3 } else { 1.0 };
                    tier_b * (0.65 + n_align * 1.35 + (card.points as f64) * 0.55)
                }
                Opp::FrozenGtoEval1Ply => unreachable!(),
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
                let triggers_noble = b_col.map(|c| (noble_one_away_mask & (1 << c)) != 0).unwrap_or(false);
                let eff_vp = card.points + if triggers_noble { 3 } else { 0 };
                let gold_spent = compute_payment(state, p, card, double_golds)
                    .map(|pp| pp.gold_spent as f64)
                    .unwrap_or(0.0);
                let mut v = match opp {
                    Opp::OverBuilder8 => {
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
                    Opp::NobleHunter => {
                        let mut b = 5.2 + (eff_vp as f64) * 3.2;
                        if let Some(c) = b_col {
                            b += noble_need[c] * 2.4;
                        }
                        if card.tier >= 1 {
                            b += 1.5;
                        }
                        b
                    }
                    Opp::FrozenGtoEval1Ply => unreachable!(),
                };
                if cur_pts + eff_vp >= 15 {
                    v += 30.0 + (eff_vp as f64) * 2.5;
                }
                v - gold_spent * 0.18
            }
            Action::BuyReserved { idx, double_golds } => {
                let cid = pl.reserved[idx as usize].card_id;
                let card = card_by_id(cid);
                let b_col = card.bonus_color.map(|bc| bc as usize);
                let triggers_noble = b_col.map(|c| (noble_one_away_mask & (1 << c)) != 0).unwrap_or(false);
                let eff_vp = card.points + if triggers_noble { 3 } else { 0 };
                let gold_spent = compute_payment(state, p, card, double_golds)
                    .map(|pp| pp.gold_spent as f64)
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
                let mut v = 1.85 + wanted_gems[c as usize].min(5.5) * 0.88;
                if pl.total_tokens() + 2 > 10 {
                    v -= 2.2;
                }
                v
            }
            Action::ReserveVisible(slot) => {
                let cid = state.board[slot as usize].card_id.unwrap();
                let card = card_by_id(cid);
                let my_def = card_token_deficit(pl, card, false);
                let mut v = 0.25 + if state.bank_gold > 0 { 0.95 } else { -1.4 };
                if card.points >= 2 && my_def <= 2 && state.bank_gold > 0 {
                    v += 1.5 + (card.points as f64) * 0.45;
                } else {
                    v -= 2.2;
                }
                if pl.total_tokens() >= 10 {
                    v -= 1.6;
                }
                v
            }
            Action::ReserveDeck(_) => {
                if state.bank_gold > 0 && pl.total_tokens() < 10 { -0.4 } else { -2.5 }
            }
            Action::DiscardToken(t) => {
                if (t as usize) < NUM_COLORS { -wanted_gems[t as usize] } else { -6.0 }
            }
            Action::ClaimNoble(ni) => 10.0 - (ni as f64) * 0.01,
            _ => -10.0,
        };
        sc += rng.next_f64() * 1e-4;
        if sc > best_score {
            best_score = sc;
            best_act = act;
        }
    }
    best_act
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

fn run_turn1_calibration(label: &str, seeds: Vec<u64>) -> f64 {
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);
    let n = seeds.len();
    let chunk = (n + threads - 1) / threads;
    let mut handles = Vec::new();
    for ch in seeds.chunks(chunk) {
        let batch = ch.to_vec();
        handles.push(thread::spawn(move || {
            let mut hot = 0usize;
            let mut off = 0usize;
            let mut t2 = 0usize;
            let mut res = 0usize;
            for seed in batch {
                let state = GameState::new(ExpansionConfig::default(), seed);
                let mut rng = Rng::from_seed(seed ^ 0xD1B5_4A32_D192_ED03);
                let cfg = SolveConfig {
                    simulations: 220,
                    cfr_iterations: 160,
                    threads: 1,
                    use_endgame_solver: true,
                    seed: seed.wrapping_mul(31),
                };
                let rep = solve_hybrid(&state, None, &cfg);
                let act = rep.sample_gto_action(rng.next_f64()).unwrap();
                match act {
                    Action::TakeDistinct(m) => {
                        if is_board_hot_take3(&state, m) { hot += 1; } else { off += 1; }
                    }
                    Action::TakeTwo(_) => t2 += 1,
                    _ => res += 1,
                }
            }
            (hot, off, t2, res)
        }));
    }
    let (mut hot, mut off, mut t2, mut res) = (0, 0, 0, 0);
    for h in handles {
        let (a, b, c, d) = h.join().unwrap();
        hot += a; off += b; t2 += c; res += d;
    }
    let pct = 100.0 * hot as f64 / n as f64;
    println!(
        "[Turn-1 Calibration: {} ({} deals)] Hot-Take3={}/{} ({:.2}%) | Off3={} | Take2={} | Res={}",
        label, n, hot, n, pct, off, t2, res
    );
    pct
}

fn main() {
    let t0 = Instant::now();
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);

    // 1. Hidden-deck invariance check (100 deals)
    let mut leaks = 0usize;
    for i in 0..100u64 {
        let seed = 42_000_001 + i;
        let s1 = GameState::new(ExpansionConfig::default(), seed);
        let mut s2 = s1.clone();
        for d in 0..3 { s2.decks[d].reverse(); }
        let cfg = SolveConfig { simulations: 220, cfr_iterations: 160, threads: 1, use_endgame_solver: true, seed: seed * 31 };
        let r1 = solve_hybrid(&s1, None, &cfg);
        let r2 = solve_hybrid(&s2, None, &cfg);
        if r1.best_action() != r2.best_action() || (r1.root_equity[0] - r2.root_equity[0]).abs() > 1e-9 {
            leaks += 1;
        }
    }
    println!("[Hidden-Deck Invariance] {}/100 leaked (target: 0/100)", leaks);

    // 2. Turn-1 calibration gates (Original 360 + Fresh 1440)
    let orig_seeds: Vec<u64> = (0..360)
        .map(|i| 42_000_001u64 + (i % 14) as u64 * 100_000 + (i / 14) as u64)
        .collect();
    let fresh_seeds: Vec<u64> = (0..1440).map(|i| 51_000_000u64 + i as u64).collect();
    let pct_orig = run_turn1_calibration("Original 360", orig_seeds);
    let pct_fresh = run_turn1_calibration("Fresh 1440", fresh_seeds);

    // 3. Balanced Rotated 4p Championship (480 games = 120 boards x 4 seats x all 6 opponent perms) vs FROZEN baseline opponents
    const BOARDS: usize = 120;
    const TOTAL_GAMES: usize = BOARDS * 4;
    const PERMS: [[Opp; 3]; 6] = [
        [Opp::OverBuilder8, Opp::FrozenGtoEval1Ply, Opp::NobleHunter],
        [Opp::OverBuilder8, Opp::NobleHunter, Opp::FrozenGtoEval1Ply],
        [Opp::FrozenGtoEval1Ply, Opp::OverBuilder8, Opp::NobleHunter],
        [Opp::FrozenGtoEval1Ply, Opp::NobleHunter, Opp::OverBuilder8],
        [Opp::NobleHunter, Opp::OverBuilder8, Opp::FrozenGtoEval1Ply],
        [Opp::NobleHunter, Opp::FrozenGtoEval1Ply, Opp::OverBuilder8],
    ];

    println!("\nRunning {TOTAL_GAMES}-game Balanced Rotated 4p Championship vs FROZEN Baseline Opponents across {threads} threads...");
    let t_ch = Instant::now();
    let per = TOTAL_GAMES / threads;
    let rem = TOTAL_GAMES % threads;
    let mut handles = Vec::new();
    for tid in 0..threads {
        let start_g = tid * per + tid.min(rem);
        let count = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut gto_w = 0.0f64;
            let mut opp_w = [0.0f64; 3];
            let mut seat_w = [0.0f64; 4];
            let mut seat_n = [0usize; 4];
            for g in start_g..(start_g + count) {
                let board_idx = g / 4;
                let hybrid_seat = g % 4;
                let board_seed = 86_000_000u64 + 600 + board_idx as u64;
                let perm = PERMS[board_idx % 6];
                let mut state = GameState::new(ExpansionConfig::default(), board_seed);
                let mut t1_cnt = [0u8; 4];
                let mut seat_role = [None::<Opp>; 4];
                let mut oi = 0;
                for s in 0..4 {
                    if s != hybrid_seat {
                        seat_role[s] = Some(perm[oi]);
                        oi += 1;
                    }
                }
                let mut opp_rngs = [
                    Rng::from_seed(board_seed.wrapping_mul(13) + 1),
                    Rng::from_seed(board_seed.wrapping_mul(13) + 2),
                    Rng::from_seed(board_seed.wrapping_mul(13) + 3),
                ];
                let mut steps = 0usize;
                while !state.is_terminal() && steps < 500 {
                    let p = state.current_player;
                    let act = match seat_role[p] {
                        None => {
                            let cfg = SolveConfig {
                                simulations: 400,
                                cfr_iterations: 200,
                                threads: 1,
                                use_endgame_solver: true,
                                seed: 88_000 + (g as u64) * 1000 + steps as u64,
                            };
                            let rep = solve_hybrid(&state, None, &cfg);
                            rep.best_action().unwrap_or_else(|| legal_actions(&state)[0])
                        }
                        Some(role) => choose_frozen_opp_action(&state, role, t1_cnt[p], &mut opp_rngs[role as usize]),
                    };
                    if state.phase == TurnPhase::MainAction {
                        match act {
                            Action::BuyVisible { slot, .. } => {
                                if let Some(cid) = state.board[slot as usize].card_id {
                                    if card_by_id(cid).tier == 0 { t1_cnt[p] += 1; }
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
                    let _ = apply_action(&mut state, act);
                    steps += 1;
                }
                let payoffs = state.terminal_payoffs();
                gto_w += payoffs[hybrid_seat];
                seat_w[hybrid_seat] += payoffs[hybrid_seat];
                seat_n[hybrid_seat] += 1;
                for s in 0..4 {
                    if let Some(role) = seat_role[s] {
                        opp_w[role as usize] += payoffs[s];
                    }
                }
            }
            (gto_w, opp_w, seat_w, seat_n)
        }));
    }

    let (mut gto_w, mut opp_w, mut seat_w, mut seat_n) = (0.0, [0.0; 3], [0.0; 4], [0usize; 4]);
    for h in handles {
        let (gw, ow, sw, sn) = h.join().unwrap();
        gto_w += gw;
        for i in 0..3 { opp_w[i] += ow[i]; }
        for i in 0..4 { seat_w[i] += sw[i]; seat_n[i] += sn[i]; }
    }
    let wr = 100.0 * gto_w / TOTAL_GAMES as f64;
    println!(
        "\n=== WAVE 2 UPGRADED HYBRID GTO CHAMPIONSHIP ({TOTAL_GAMES} rotated games, {:.1}s) ===",
        t_ch.elapsed().as_secs_f64()
    );
    println!(
        "Upgraded Hybrid GTO: {:.2}% ({:.1}/{TOTAL_GAMES}) | Over-Builder: {:.2}% | Frozen GTO Eval 1-Ply: {:.2}% | Noble Hunter: {:.2}%",
        wr,
        gto_w,
        100.0 * opp_w[0] / TOTAL_GAMES as f64,
        100.0 * opp_w[1] / TOTAL_GAMES as f64,
        100.0 * opp_w[2] / TOTAL_GAMES as f64,
    );
    println!(
        "By Seat: P1={:.1}% ({:.1}/{}) | P2={:.1}% ({:.1}/{}) | P3={:.1}% ({:.1}/{}) | P4={:.1}% ({:.1}/{})",
        100.0 * seat_w[0] / seat_n[0] as f64, seat_w[0], seat_n[0],
        100.0 * seat_w[1] / seat_n[1] as f64, seat_w[1], seat_n[1],
        100.0 * seat_w[2] / seat_n[2] as f64, seat_w[2], seat_n[2],
        100.0 * seat_w[3] / seat_n[3] as f64, seat_w[3], seat_n[3],
    );
    println!(
        "\nGATE VERDICT: Leaks={}/100 | Orig360={:.2}% (>=90%?) | Fresh1440={:.2}% (>=90%?) | ChampWR={:.2}% (vs 45.68% rotated / 44.0% orig baseline) | Total {:.1}s",
        leaks, pct_orig, pct_fresh, wr, t0.elapsed().as_secs_f64()
    );
}
