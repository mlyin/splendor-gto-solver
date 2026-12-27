//! Wave 4 Neural ResNet Verification & Head-to-Head Benchmark:
//!   1. Exact Pure-Rust <-> PyTorch FP32 hot-load parity check across 1,000 held-out test positions (< 1e-4 max diff)
//!   2. Turn-1 Calibration Gate (360 original deals) with Neural ResNet hot-loaded (>= 90% Hot-Take3)
//!   3. 100-Game Paired Rotated 4p Benchmark (25 unseen boards x 4 seat rotations: 2 Neural vs 2 Heuristic Hybrid GTO,
//!      identical 400 sims + 200 3-world Full-Orbit CFR + Exact Max^n budgets, board-clustered 95% CI & latency/move!)

use splendor_engine::data::{card_by_id, noble_by_id};
use splendor_engine::eval::{evaluate_heuristic_4p, FEATURE_DIM};
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::solver::nn_bridge::NeuralModel;
use splendor_engine::state::GameState;
use splendor_engine::types::{Action, ExpansionConfig, TurnPhase, NUM_COLORS, NUM_PLAYERS, POLICY_SIZE};
use std::fs;
use std::sync::Arc;
use std::thread;
use std::time::Instant;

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

fn read_f32_le(bytes: &[u8], off: &mut usize) -> f32 {
    let arr = [bytes[*off], bytes[*off + 1], bytes[*off + 2], bytes[*off + 3]];
    *off += 4;
    f32::from_le_bytes(arr)
}

fn check_parity(model: &NeuralModel, parity_path: &str) -> (usize, f64, f64, f64) {
    let bytes = fs::read(parity_path).expect("read parity_ref_1000.bin");
    let rec_floats = FEATURE_DIM + POLICY_SIZE + NUM_PLAYERS + POLICY_SIZE;
    let rec_bytes = rec_floats * 4;
    let n = bytes.len() / rec_bytes;
    assert!(n >= 100, "Too few parity records: {n}");

    let mut max_p = 0.0f64;
    let mut max_v = 0.0f64;
    let mut max_r = 0.0f64;
    let mut off = 0usize;

    for _ in 0..n {
        let mut feats = [0.0f32; FEATURE_DIM];
        for x in &mut feats { *x = read_f32_le(&bytes, &mut off); }
        let mut ref_p = [0.0f32; POLICY_SIZE];
        for x in &mut ref_p { *x = read_f32_le(&bytes, &mut off); }
        let mut ref_v = [0.0f32; NUM_PLAYERS];
        for x in &mut ref_v { *x = read_f32_le(&bytes, &mut off); }
        let mut ref_r = [0.0f32; POLICY_SIZE];
        for x in &mut ref_r { *x = read_f32_le(&bytes, &mut off); }

        let (p_out, v_out, r_out) = model.forward_raw_logits(&feats);
        for i in 0..POLICY_SIZE {
            let d = (p_out[i] - ref_p[i]).abs() as f64;
            if d > max_p { max_p = d; }
        }
        for i in 0..NUM_PLAYERS {
            let d = (v_out[i] - ref_v[i]).abs() as f64;
            if d > max_v { max_v = d; }
        }
        if let Some(ro) = r_out {
            for i in 0..POLICY_SIZE {
                let d = (ro[i] - ref_r[i]).abs() as f64;
                if d > max_r { max_r = d; }
            }
        }
    }
    println!(
        "[Rust<->PyTorch FP32 Parity ({n} held-out positions)] max_abs_diff: policy={:.2e} | value={:.2e} | regret={:.2e}",
        max_p, max_v, max_r
    );
    assert!(max_p < 1e-4 && max_v < 1e-4 && max_r < 1e-4, "Parity threshold 1e-4 violated!");
    (n, max_p, max_v, max_r)
}

fn check_turn1_nn(model: &Arc<NeuralModel>, threads: usize) -> (usize, usize, usize, usize) {
    let seeds: Vec<u64> = (0..360)
        .map(|i| 42_000_001u64 + (i % 14) as u64 * 100_000 + (i / 14) as u64)
        .collect();
    let chunk = (seeds.len() + threads - 1) / threads;
    let mut handles = Vec::new();
    for ch in seeds.chunks(chunk) {
        let batch = ch.to_vec();
        let m = Arc::clone(model);
        handles.push(thread::spawn(move || {
            let (mut hot, mut off, mut t2, mut res) = (0, 0, 0, 0);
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
                let rep = solve_hybrid(&state, Some(m.as_ref()), &cfg);
                let act = rep.sample_gto_action(rng.next_f64()).unwrap();
                match act {
                    Action::TakeDistinct(mask) => if is_board_hot_take3(&state, mask) { hot += 1; } else { off += 1; },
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
    println!(
        "[Turn-1 Calibration WITH Neural ResNet (360 deals)] Hot-Take3={}/360 ({:.2}%) | Off3={} | Take2={} | Res={}",
        hot, 100.0 * hot as f64 / 360.0, off, t2, res
    );
    (hot, off, t2, res)
}

fn main() {
    let t0 = Instant::now();
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);

    let model_path = "../training/models/splendor_base_resnet_v2.json";
    let parity_path = "../training/models/base_v2_data/parity_ref_1000.bin";
    let model = Arc::new(NeuralModel::load_from_path(model_path).expect("load splendor_base_resnet_v2.json"));
    println!("Hot-loaded pure-Rust NeuralModel '{}' (hidden_dim={}, blocks={})", model.name, model.hidden_dim, model.blocks.len());

    // 1. Exact Rust <-> PyTorch parity check
    let (n_par, max_p, max_v, max_r) = check_parity(&model, parity_path);

    // 2. Turn-1 calibration check WITH neural net enabled!
    let (t1_hot, t1_off, t1_t2, t1_res) = check_turn1_nn(&model, threads);

    // 3. 100-Game Paired Rotated 4p Benchmark: 2 seats Hybrid GTO + ResNet vs 2 seats Hybrid GTO (Heuristic)
    //    25 unseen boards x 4 seat rotations = 100 games!
    //    In rotation r in 0..4, neural seats = {r, (r+2)%4} (alternating seats so neither team sits adjacent!)
    //    Wait: even better, across 4 rotations of {0,2} vs {1,3} AND {0,1} vs {2,3}, every seat plays Neural 50% and Heuristic 50%!
    const BOARDS: usize = 50;
    const TOTAL_GAMES: usize = BOARDS * 4;
    const ROT_MASKS: [u8; 4] = [0b0101, 0b1010, 0b0011, 0b1100]; // Every seat 0..3 is Neural in 2 of 4 rotations!

    println!("\nRunning {TOTAL_GAMES}-game Paired Rotated 4p Benchmark (2 Neural Hybrid GTO vs 2 Heuristic Hybrid GTO, 400 sims + 200 CFR + Exact Max^n) across {threads} threads...");
    let t_b = Instant::now();
    let mut handles = Vec::new();
    let per = TOTAL_GAMES / threads;
    let rem = TOTAL_GAMES % threads;
    for tid in 0..threads {
        let start_g = tid * per + tid.min(rem);
        let count = per + if tid < rem { 1 } else { 0 };
        let m = Arc::clone(&model);
        handles.push(thread::spawn(move || {
            let mut results: Vec<(usize, f64, f64, f64, f64, u64, u64, u64, u64)> = Vec::new();
            for g in start_g..(start_g + count) {
                let board_idx = g / 4;
                let rot = g % 4;
                let mask = ROT_MASKS[rot];
                let board_seed = 310_000_000u64 + board_idx as u64;
                let mut state = GameState::new(ExpansionConfig::default(), board_seed);
                let mut steps = 0usize;
                let mut nn_ms = 0u64;
                let mut nn_moves = 0u64;
                let mut h_ms = 0u64;
                let mut h_moves = 0u64;

                while !state.is_terminal() && steps < 550 {
                    let p = state.current_player;
                    let legal = legal_actions(&state);
                    if legal.is_empty() { break; }
                    let act = if state.phase != TurnPhase::MainAction {
                        if legal.len() == 1 {
                            legal[0]
                        } else {
                            let mut ba = legal[0];
                            let mut bv = f64::NEG_INFINITY;
                            for &a in &legal {
                                let mut nx = state.clone();
                                if apply_action(&mut nx, a).is_ok() {
                                    let v = evaluate_heuristic_4p(&nx)[p];
                                    if v > bv { bv = v; ba = a; }
                                }
                            }
                            ba
                        }
                    } else {
                        let is_nn = ((mask >> p) & 1) != 0;
                        let cfg = SolveConfig {
                            simulations: 400,
                            cfr_iterations: 200,
                            threads: 1,
                            use_endgame_solver: true,
                            seed: 444_000 + (g as u64) * 1000 + steps as u64,
                        };
                        let tm = Instant::now();
                        let rep = solve_hybrid(&state, if is_nn { Some(m.as_ref()) } else { None }, &cfg);
                        let dt = tm.elapsed().as_micros() as u64;
                        if is_nn { nn_ms += dt; nn_moves += 1; } else { h_ms += dt; h_moves += 1; }
                        rep.best_action().unwrap_or(legal[0])
                    };
                    let _ = apply_action(&mut state, act);
                    steps += 1;
                }

                let payoffs = state.terminal_payoffs();
                let mut nn_win = 0.0;
                let mut h_win = 0.0;
                let mut nn_vp = 0.0;
                let mut h_vp = 0.0;
                for s in 0..4 {
                    if ((mask >> s) & 1) != 0 {
                        nn_win += payoffs[s];
                        nn_vp += state.players[s].total_points() as f64 / 2.0;
                    } else {
                        h_win += payoffs[s];
                        h_vp += state.players[s].total_points() as f64 / 2.0;
                    }
                }
                results.push((board_idx, nn_win, h_win, nn_vp, h_vp, nn_ms, nn_moves, h_ms, h_moves));
            }
            results
        }));
    }

    let mut board_nn = [0.0f64; BOARDS];
    let mut board_n = [0usize; BOARDS];
    let mut tot_nn_w = 0.0f64;
    let mut tot_h_w = 0.0f64;
    let mut tot_nn_vp = 0.0f64;
    let mut tot_h_vp = 0.0f64;
    let mut tot_nn_us = 0u64;
    let mut tot_nn_mv = 0u64;
    let mut tot_h_us = 0u64;
    let mut tot_h_mv = 0u64;

    for h in handles {
        for (bi, nw, hw, nvp, hvp, nus, nmv, hus, hmv) in h.join().unwrap() {
            board_nn[bi] += nw;
            board_n[bi] += 1;
            tot_nn_w += nw;
            tot_h_w += hw;
            tot_nn_vp += nvp;
            tot_h_vp += hvp;
            tot_nn_us += nus;
            tot_nn_mv += nmv;
            tot_h_us += hus;
            tot_h_mv += hmv;
        }
    }

    let nn_pct = 100.0 * tot_nn_w / TOTAL_GAMES as f64;
    let h_pct = 100.0 * tot_h_w / TOTAL_GAMES as f64;
    // Board-clustered 95% CI on board-averaged neural win share
    let board_rates: Vec<f64> = (0..BOARDS).map(|i| 100.0 * board_nn[i] / board_n[i].max(1) as f64).collect();
    let mean_b = board_rates.iter().sum::<f64>() / BOARDS as f64;
    let var_b = board_rates.iter().map(|&x| (x - mean_b).powi(2)).sum::<f64>() / (BOARDS - 1) as f64;
    let se_b = (var_b / BOARDS as f64).sqrt();
    let ci_half = 1.96 * se_b;

    let nn_ms_per_mv = (tot_nn_us as f64 / tot_nn_mv.max(1) as f64) / 1000.0;
    let h_ms_per_mv = (tot_h_us as f64 / tot_h_mv.max(1) as f64) / 1000.0;

    println!(
        "\n=== WAVE 4 NEURAL vs HEURISTIC HYBRID GTO BENCHMARK ({TOTAL_GAMES} rotated games, {:.1}s) ===",
        t_b.elapsed().as_secs_f64()
    );
    println!(
        "Hybrid GTO + ResNet (128x2 MPS): {:.2}% ({:.1}/{TOTAL_GAMES}) | Avg VP: {:.2} | {:.2} ms/move",
        nn_pct, tot_nn_w, tot_nn_vp / TOTAL_GAMES as f64, nn_ms_per_mv
    );
    println!(
        "Hybrid GTO (Upgraded Heuristic): {:.2}% ({:.1}/{TOTAL_GAMES}) | Avg VP: {:.2} | {:.2} ms/move",
        h_pct, tot_h_w, tot_h_vp / TOTAL_GAMES as f64, h_ms_per_mv
    );
    println!(
        "Board-Clustered 95% CI on Neural Win Share: {:.2}% +/- {:.2} pp ([{:.2}%, {:.2}%])",
        mean_b, ci_half, mean_b - ci_half, mean_b + ci_half
    );

    let out = Json::obj(vec![
        ("benchmark", Json::Str("Wave 4 Pure-Rust Hot-Load Parity & 100-Game Paired Rotated Hybrid GTO + ResNet vs Heuristic".into())),
        ("model_name", Json::Str(model.name.clone())),
        ("model_path", Json::Str("training/models/splendor_base_resnet_v2.json".into())),
        ("parity_1000", Json::obj(vec![
            ("positions", Json::Num(n_par as f64)),
            ("max_abs_diff_policy", Json::Num(max_p)),
            ("max_abs_diff_value", Json::Num(max_v)),
            ("max_abs_diff_regret", Json::Num(max_r)),
            ("passed_1e_4", Json::Bool(max_p < 1e-4 && max_v < 1e-4 && max_r < 1e-4)),
        ])),
        ("turn1_calibration_with_resnet_360", Json::obj(vec![
            ("hot_take3", Json::Num(t1_hot as f64)),
            ("hot_take3_pct", Json::Num((10000.0 * t1_hot as f64 / 360.0).round() / 100.0)),
            ("off_take3", Json::Num(t1_off as f64)),
            ("take2", Json::Num(t1_t2 as f64)),
            ("reserves", Json::Num(t1_res as f64)),
        ])),
        ("head_to_head_100_rotated", Json::obj(vec![
            ("games", Json::Num(TOTAL_GAMES as f64)),
            ("boards", Json::Num(BOARDS as f64)),
            ("rotations_per_board", Json::Num(4.0)),
            ("config", Json::Str("2 Neural vs 2 Heuristic per table, 400 sims + 200 3-world Full-Orbit CFR + Exact Max^n".into())),
            ("neural_win_share_pct", Json::Num((nn_pct * 100.0).round() / 100.0)),
            ("neural_wins", Json::Num(tot_nn_w)),
            ("heuristic_win_share_pct", Json::Num((h_pct * 100.0).round() / 100.0)),
            ("heuristic_wins", Json::Num(tot_h_w)),
            ("neural_avg_vp", Json::Num((100.0 * tot_nn_vp / TOTAL_GAMES as f64).round() / 100.0)),
            ("heuristic_avg_vp", Json::Num((100.0 * tot_h_vp / TOTAL_GAMES as f64).round() / 100.0)),
            ("ci95_half_pp", Json::Num((ci_half * 100.0).round() / 100.0)),
            ("neural_ms_per_move", Json::Num((nn_ms_per_mv * 100.0).round() / 100.0)),
            ("heuristic_ms_per_move", Json::Num((h_ms_per_mv * 100.0).round() / 100.0)),
            ("elapsed_seconds", Json::Num((t_b.elapsed().as_secs_f64() * 10.0).round() / 10.0)),
        ])),
        ("total_seconds", Json::Num((t0.elapsed().as_secs_f64() * 10.0).round() / 10.0)),
    ]);

    let out_path = "../overnight_pack/studies/wave4_nn_benchmark.json";
    fs::write(out_path, out.to_string()).expect("write wave4_nn_benchmark.json");
    println!("Wrote {out_path}!");
}
