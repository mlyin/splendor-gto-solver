use splendor_engine::data::card_by_id;
use splendor_engine::eval::{card_token_deficit, evaluate_heuristic_4p};
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{Action, ExpansionConfig, TurnPhase, NUM_PLAYERS};
use std::thread;
use std::time::Instant;

const GAMES: usize = 360;

#[derive(Default)]
struct Rec {
    games: usize,
    game_first_t3_res_rounds: Vec<u16>,
    seat_first_t3_res_rounds: Vec<u16>,
    seat_first_t3_res_deficits: Vec<u8>,
    seat_first_t3_res_bonuses: Vec<usize>,
    seat_first_t3_res_vps: Vec<u8>,
    seat_first_t3_card_pts: Vec<u8>,
    seat_first_t3_bought: usize,
    seat_with_t3_res_wins: f64,
    seat_with_t3_res_cnt: usize,
    seat_no_t3_res_wins: f64,
    seat_no_t3_res_cnt: usize,
    blind_t3_res: usize,
}

fn main() {
    let t0 = Instant::now();
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);
    let per = GAMES / threads;
    let rem = GAMES % threads;

    let mut handles = Vec::new();
    for tid in 0..threads {
        let count = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut r = Rec::default();
            for g in 0..count {
                let seed = 42_000_000 + (tid as u64) * 100_000 + (g as u64) + 1;
                let mut rng = Rng::from_seed(seed ^ 0xD1B5_4A32_D192_ED03);
                let mut state = GameState::new(ExpansionConfig::default(), seed);

                let mut game_got = false;
                let mut seat_first_cid: [Option<u8>; NUM_PLAYERS] = [None; NUM_PLAYERS];
                let mut seat_bought_first = [false; NUM_PLAYERS];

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
                        rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0])
                    } else {
                        let mut best_a = legal[0];
                        let mut best_v = f64::NEG_INFINITY;
                        for &a in &legal {
                            let mut nxt = state.clone();
                            let _ = apply_action(&mut nxt, a);
                            let v = evaluate_heuristic_4p(&nxt)[p];
                            if v > best_v {
                                best_v = v;
                                best_a = a;
                            }
                        }
                        best_a
                    };

                    if phase == TurnPhase::MainAction {
                        match act {
                            Action::ReserveVisible(slot) => {
                                if let Some(cid) = state.board[slot as usize].card_id {
                                    let card = card_by_id(cid);
                                    if card.tier == 2 {
                                        if !game_got {
                                            game_got = true;
                                            r.game_first_t3_res_rounds.push(round as u16);
                                        }
                                        if seat_first_cid[p].is_none() {
                                            seat_first_cid[p] = Some(cid);
                                            r.seat_first_t3_res_rounds.push(round as u16);
                                            r.seat_first_t3_res_deficits.push(card_token_deficit(&state.players[p], card, false));
                                            r.seat_first_t3_res_bonuses.push(state.players[p].card_count());
                                            r.seat_first_t3_res_vps.push(state.players[p].total_points());
                                            r.seat_first_t3_card_pts.push(card.points);
                                        }
                                    }
                                }
                            }
                            Action::ReserveDeck(d) if d == 2 => {
                                r.blind_t3_res += 1;
                                if !game_got {
                                    game_got = true;
                                    r.game_first_t3_res_rounds.push(round as u16);
                                }
                                if seat_first_cid[p].is_none() {
                                    seat_first_cid[p] = state.decks[2].last().copied();
                                    r.seat_first_t3_res_rounds.push(round as u16);
                                    r.seat_first_t3_res_bonuses.push(state.players[p].card_count());
                                    r.seat_first_t3_res_vps.push(state.players[p].total_points());
                                }
                            }
                            Action::BuyReserved { idx, .. } => {
                                let cid = state.players[p].reserved[idx as usize].card_id;
                                if seat_first_cid[p] == Some(cid) {
                                    seat_bought_first[p] = true;
                                }
                            }
                            _ => {}
                        }
                    }

                    let _ = apply_action(&mut state, act);
                    steps += 1;
                }

                r.games += 1;
                let payoffs = state.terminal_payoffs();
                for p in 0..NUM_PLAYERS {
                    if seat_first_cid[p].is_some() {
                        r.seat_with_t3_res_cnt += 1;
                        r.seat_with_t3_res_wins += payoffs[p];
                        if seat_bought_first[p] {
                            r.seat_first_t3_bought += 1;
                        }
                    } else {
                        r.seat_no_t3_res_cnt += 1;
                        r.seat_no_t3_res_wins += payoffs[p];
                    }
                }
            }
            r
        }));
    }

    let mut tot = Rec::default();
    for h in handles {
        let r = h.join().unwrap();
        tot.games += r.games;
        tot.game_first_t3_res_rounds.extend(r.game_first_t3_res_rounds);
        tot.seat_first_t3_res_rounds.extend(r.seat_first_t3_res_rounds);
        tot.seat_first_t3_res_deficits.extend(r.seat_first_t3_res_deficits);
        tot.seat_first_t3_res_bonuses.extend(r.seat_first_t3_res_bonuses);
        tot.seat_first_t3_res_vps.extend(r.seat_first_t3_res_vps);
        tot.seat_first_t3_card_pts.extend(r.seat_first_t3_card_pts);
        tot.seat_first_t3_bought += r.seat_first_t3_bought;
        tot.seat_with_t3_res_wins += r.seat_with_t3_res_wins;
        tot.seat_with_t3_res_cnt += r.seat_with_t3_res_cnt;
        tot.seat_no_t3_res_wins += r.seat_no_t3_res_wins;
        tot.seat_no_t3_res_cnt += r.seat_no_t3_res_cnt;
        tot.blind_t3_res += r.blind_t3_res;
    }

    let stats_u16 = |mut v: Vec<u16>| {
        v.sort();
        let n = v.len();
        let mean = v.iter().map(|&x| x as f64).sum::<f64>() / n.max(1) as f64;
        let q25 = v.get(n / 4).copied().unwrap_or(0);
        let med = v.get(n / 2).copied().unwrap_or(0);
        let q75 = v.get(3 * n / 4).copied().unwrap_or(0);
        let min = v.first().copied().unwrap_or(0);
        let max = v.last().copied().unwrap_or(0);
        (n, mean, min, q25, med, q75, max)
    };

    let (gn, gmean, gmin, g25, gmed, g75, gmax) = stats_u16(tot.game_first_t3_res_rounds);
    let (sn, smean, smin, s25, smed, s75, smax) = stats_u16(tot.seat_first_t3_res_rounds);
    let avg_def = tot.seat_first_t3_res_deficits.iter().map(|&x| x as f64).sum::<f64>() / tot.seat_first_t3_res_deficits.len().max(1) as f64;
    let avg_bon = tot.seat_first_t3_res_bonuses.iter().map(|&x| x as f64).sum::<f64>() / tot.seat_first_t3_res_bonuses.len().max(1) as f64;
    let avg_vp = tot.seat_first_t3_res_vps.iter().map(|&x| x as f64).sum::<f64>() / tot.seat_first_t3_res_vps.len().max(1) as f64;
    let avg_cpts = tot.seat_first_t3_card_pts.iter().map(|&x| x as f64).sum::<f64>() / tot.seat_first_t3_card_pts.len().max(1) as f64;

    println!("Done {} pure 4p Hybrid GTO games in {:.1}s", tot.games, t0.elapsed().as_secs_f64());
    println!("Games with >=1 T3 reserve: {}/{} ({:.1}%)", gn, tot.games, 100.0 * gn as f64 / tot.games as f64);
    println!("  Table-wide FIRST T3 reserve round: mean={:.2}, median={}, IQR=[{}..{}], range=[{}..{}]", gmean, gmed, g25, g75, gmin, gmax);
    println!("Seats with >=1 T3 reserve: {}/{} ({:.1}%)", sn, tot.games * 4, 100.0 * sn as f64 / (tot.games * 4) as f64);
    println!("  Per-player FIRST T3 reserve round: mean={:.2}, median={}, IQR=[{}..{}], range=[{}..{}]", smean, smed, s25, s75, smin, smax);
    println!("  At first T3 reserve: avg player bonuses={:.2}, avg player VP={:.2}, avg card VP={:.2}, avg gem deficit={:.2}", avg_bon, avg_vp, avg_cpts, avg_def);
    println!("  First reserved T3 actually bought later: {}/{} ({:.1}%)", tot.seat_first_t3_bought, sn, 100.0 * tot.seat_first_t3_bought as f64 / sn.max(1) as f64);
    println!("  Win rate WITH >=1 T3 reserve: {:.2}% | WITHOUT any T3 reserve: {:.2}%",
        100.0 * tot.seat_with_t3_res_wins / tot.seat_with_t3_res_cnt.max(1) as f64,
        100.0 * tot.seat_no_t3_res_wins / tot.seat_no_t3_res_cnt.max(1) as f64);
    println!("  Blind T3 deck reserves total: {}", tot.blind_t3_res);
}
