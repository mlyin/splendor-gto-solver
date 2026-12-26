use splendor_engine::eval::{encode_features, heuristic_action_priors};
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::solver::nn_bridge::NeuralModel;
use splendor_engine::state::GameState;
use splendor_engine::types::{ExpansionConfig, NUM_PLAYERS, POLICY_SIZE};
use std::env;
use std::fs::File;
use std::io::{BufWriter, Write};
use std::time::Instant;

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        print_help();
        return;
    }

    match args[1].as_str() {
        "solve" => cmd_solve(&args[2..]),
        "selfplay" => cmd_selfplay(&args[2..]),
        "arena" => cmd_arena(&args[2..]),
        "bench" => cmd_bench(&args[2..]),
        _ => print_help(),
    }
}

fn print_help() {
    println!("Splendor 4-Player Hybrid GTO Solver CLI");
    println!("Usage:");
    println!("  splendor-cli solve [--preset NAME] [--sims N] [--cfr N] [--weights PATH] [--seed S]");
    println!("  splendor-cli selfplay --games N --out PATH [--sims N] [--weights PATH] [--expansions MODE] [--seed S]");
    println!("  splendor-cli arena --games N [--sims N] [--weights PATH] [--expansions MODE]");
    println!("  splendor-cli bench [--sims N]");
    println!("Expansion modes: base | cities | trading_posts | orient | strongholds | all | mixed");
}

fn parse_flag(args: &[String], key: &str) -> Option<String> {
    for i in 0..args.len() {
        if args[i] == key && i + 1 < args.len() {
            return Some(args[i + 1].clone());
        }
    }
    None
}

fn expansion_from_mode(mode: &str, game_idx: usize) -> ExpansionConfig {
    match mode {
        "base" => ExpansionConfig::default(),
        "cities" => ExpansionConfig {
            cities: true,
            ..Default::default()
        },
        "trading_posts" => ExpansionConfig {
            trading_posts: true,
            ..Default::default()
        },
        "orient" => ExpansionConfig {
            orient: true,
            ..Default::default()
        },
        "strongholds" => ExpansionConfig {
            strongholds: true,
            ..Default::default()
        },
        "all" => ExpansionConfig::all(),
        "mixed" | _ => match game_idx % 6 {
            0 => ExpansionConfig::default(),
            1 => ExpansionConfig {
                cities: true,
                ..Default::default()
            },
            2 => ExpansionConfig {
                trading_posts: true,
                ..Default::default()
            },
            3 => ExpansionConfig {
                orient: true,
                ..Default::default()
            },
            4 => ExpansionConfig {
                strongholds: true,
                ..Default::default()
            },
            _ => ExpansionConfig::all(),
        },
    }
}

fn cmd_solve(args: &[String]) {
    let preset = parse_flag(args, "--preset").unwrap_or_else(|| "base_opening".into());
    let sims: usize = parse_flag(args, "--sims")
        .and_then(|s| s.parse().ok())
        .unwrap_or(1600);
    let cfr: usize = parse_flag(args, "--cfr")
        .and_then(|s| s.parse().ok())
        .unwrap_or(400);
    let seed: u64 = parse_flag(args, "--seed")
        .and_then(|s| s.parse().ok())
        .unwrap_or(2026);
    let model = parse_flag(args, "--weights").map(|p| {
        NeuralModel::load_from_path(&p).expect("Failed to load neural weights")
    });

    let state = GameState::preset(&preset, seed);
    let cfg = SolveConfig {
        simulations: sims,
        cfr_iterations: cfr,
        threads: 4,
        use_endgame_solver: true,
        seed,
    };
    let report = solve_hybrid(&state, model.as_ref(), &cfg);

    println!("=== 4-Player Splendor GTO Analysis [{}] ===", preset);
    println!(
        "Mode: {} | Time: {} ms | Sims/Nodes: {} | CFR Iters: {} | Eps-Nash Gap: {:.3}%",
        report.solver_mode,
        report.elapsed_ms,
        report.total_simulations,
        report.cfr_iterations,
        report.epsilon_nash_gap * 100.0
    );
    println!(
        "4p Equity: P1 {:.1}% | P2 {:.1}% | P3 {:.1}% | P4 {:.1}%",
        report.root_equity[0] * 100.0,
        report.root_equity[1] * 100.0,
        report.root_equity[2] * 100.0,
        report.root_equity[3] * 100.0
    );
    println!("\nTop GTO Moves:");
    for (i, m) in report.moves.iter().take(8).enumerate() {
        let tags = if m.tags.is_empty() {
            String::new()
        } else {
            format!(" [{}]", m.tags.join(", "))
        };
        println!(
            "  {:>2}. {:<30} | GTO {:>5.1}% | EV {:>5.1}% | dEV {:>+5.1}% | Visits {:>4}{}",
            i + 1,
            m.action.describe(),
            m.gto_frequency * 100.0,
            m.ev_win_prob * 100.0,
            m.delta_ev * 100.0,
            m.mcts_visits,
            tags
        );
    }
}

/// High-speed self-play generator producing training trajectories (features, GTO policy, CFR regrets, 4p outcome)
/// for PyTorch Policy+Value+Regret training (`training/train_selfplay.py` and `training/train_deep_cfr.py`).
fn cmd_selfplay(args: &[String]) {
    let games: usize = parse_flag(args, "--games")
        .and_then(|s| s.parse().ok())
        .unwrap_or(12);
    let out_path = parse_flag(args, "--out").unwrap_or_else(|| "selfplay.jsonl".into());
    let sims: usize = parse_flag(args, "--sims")
        .and_then(|s| s.parse().ok())
        .unwrap_or(200);
    let seed: u64 = parse_flag(args, "--seed")
        .and_then(|s| s.parse().ok())
        .unwrap_or(100);
    let mode = parse_flag(args, "--expansions").unwrap_or_else(|| "mixed".into());
    let model = parse_flag(args, "--weights").map(|p| {
        NeuralModel::load_from_path(&p).expect("Failed to load neural weights")
    });

    let file = File::create(&out_path).expect("Failed to create output file");
    let mut writer = BufWriter::new(file);
    let start = Instant::now();
    let mut total_samples = 0usize;

    for g in 0..games {
        let exp = expansion_from_mode(&mode, g);
        let mut state = GameState::new(exp, seed + (g as u64) * 997);
        let mut rng = Rng::from_seed(seed ^ ((g as u64 + 1) * 0x517cc1b727220a95));

        struct StepSample {
            player: usize,
            features: Vec<f32>,
            policy_sparse: Vec<(usize, f64)>,
            regret_sparse: Vec<(usize, f64)>,
            mcts_value_rel: [f64; NUM_PLAYERS],
        }
        let mut trajectory: Vec<StepSample> = Vec::new();
        let mut steps = 0usize;

        while !state.is_terminal() && steps < 350 {
            let legal = legal_actions(&state);
            if legal.is_empty() {
                break;
            }
            if legal.len() == 1 {
                let _ = apply_action(&mut state, legal[0]);
                steps += 1;
                continue;
            }

            let cfg = SolveConfig {
                simulations: sims,
                cfr_iterations: 80,
                threads: 4,
                use_endgame_solver: false,
                seed: rng.next_u64(),
            };
            let report = solve_hybrid(&state, model.as_ref(), &cfg);
            let cp = state.current_player;
            let feats = encode_features(&state).to_vec();

            // Build sparse policy and regret targets over 256 action indices
            let mut pol_map = [0.0f64; POLICY_SIZE];
            let mut reg_map = [0.0f64; POLICY_SIZE];
            for m in &report.moves {
                let idx = m.action.policy_index();
                pol_map[idx] += m.gto_frequency;
                if m.regret > reg_map[idx] {
                    reg_map[idx] = m.regret;
                }
            }
            let policy_sparse: Vec<(usize, f64)> = pol_map
                .iter()
                .enumerate()
                .filter(|(_, &v)| v > 1e-4)
                .map(|(i, &v)| (i, v))
                .collect();
            let regret_sparse: Vec<(usize, f64)> = reg_map
                .iter()
                .enumerate()
                .filter(|(_, &v)| v > 1e-5)
                .map(|(i, &v)| (i, v))
                .collect();

            let mut mcts_rel = [0.0; NUM_PLAYERS];
            for rel in 0..NUM_PLAYERS {
                mcts_rel[rel] = report.root_equity[(cp + rel) % NUM_PLAYERS];
            }

            trajectory.push(StepSample {
                player: cp,
                features: feats,
                policy_sparse,
                regret_sparse,
                mcts_value_rel: mcts_rel,
            });

            // Sample from GTO mixed strategy (with slight early exploration)
            let chosen = report
                .sample_gto_action(rng.next_f64())
                .unwrap_or(legal[0]);
            if apply_action(&mut state, chosen).is_err() {
                break;
            }
            steps += 1;
        }

        let terminal_payoffs = state.terminal_payoffs();
        let n_traj = trajectory.len();
        for sample in trajectory {
            // Rotate terminal payoff relative to sample.player
            let mut z_rel = [0.0; NUM_PLAYERS];
            for rel in 0..NUM_PLAYERS {
                let abs_p = (sample.player + rel) % NUM_PLAYERS;
                // Blend 70% true terminal win + 30% solver equity for low-variance 4-player value targets!
                z_rel[rel] = 0.70 * terminal_payoffs[abs_p] + 0.30 * sample.mcts_value_rel[rel];
            }

            let row = Json::obj(vec![
                (
                    "features",
                    Json::Arr(sample.features.iter().map(|&v| Json::Num(v as f64)).collect()),
                ),
                (
                    "policy",
                    Json::Arr(
                        sample
                            .policy_sparse
                            .iter()
                            .map(|&(i, p)| Json::Arr(vec![Json::Num(i as f64), Json::Num(p)]))
                            .collect(),
                    ),
                ),
                (
                    "regrets",
                    Json::Arr(
                        sample
                            .regret_sparse
                            .iter()
                            .map(|&(i, r)| Json::Arr(vec![Json::Num(i as f64), Json::Num(r)]))
                            .collect(),
                    ),
                ),
                (
                    "value",
                    Json::Arr(z_rel.iter().map(|&v| Json::Num(v)).collect()),
                ),
                ("expansions_mask", Json::Num(exp.mask() as f64)),
            ]);
            writeln!(writer, "{}", row.to_string()).expect("Write failed");
            total_samples += 1;
        }
        eprintln!(
            "  [selfplay] game {}/{}: mode={} rounds={} samples={}",
            g + 1,
            games,
            exp.mask(),
            state.round,
            n_traj
        );
    }

    writer.flush().ok();
    println!(
        "Generated {} self-play games ({} training samples) to {} in {:.2}s",
        games,
        total_samples,
        out_path,
        start.elapsed().as_secs_f64()
    );
}

/// Arena tournament: Seat 0 runs Hybrid GTO Solver vs 3 strong Heuristic opponents across games.
fn cmd_arena(args: &[String]) {
    let games: usize = parse_flag(args, "--games")
        .and_then(|s| s.parse().ok())
        .unwrap_or(8);
    let sims: usize = parse_flag(args, "--sims")
        .and_then(|s| s.parse().ok())
        .unwrap_or(400);
    let mode = parse_flag(args, "--expansions").unwrap_or_else(|| "mixed".into());
    let model = parse_flag(args, "--weights").map(|p| {
        NeuralModel::load_from_path(&p).expect("Failed to load neural weights")
    });

    let mut gto_score = 0.0;
    let start = Instant::now();

    for g in 0..games {
        let exp = expansion_from_mode(&mode, g);
        let gto_seat = g % NUM_PLAYERS; // Rotate seat fairly across 0..4!
        let mut state = GameState::new(exp, 7000 + g as u64);
        let mut rng = Rng::from_seed(9000 + g as u64);
        let mut steps = 0usize;

        while !state.is_terminal() && steps < 400 {
            let legal = legal_actions(&state);
            if legal.is_empty() {
                break;
            }
            let chosen = if legal.len() == 1 {
                legal[0]
            } else if state.current_player == gto_seat {
                let cfg = SolveConfig {
                    simulations: sims,
                    cfr_iterations: 200,
                    threads: 4,
                    use_endgame_solver: true,
                    seed: rng.next_u64(),
                };
                let rep = solve_hybrid(&state, model.as_ref(), &cfg);
                rep.best_action().unwrap_or(legal[0])
            } else {
                // Strong greedy heuristic opponent
                let priors = heuristic_action_priors(&state, &legal);
                let best_i = priors
                    .iter()
                    .enumerate()
                    .max_by(|a, b| a.1.partial_cmp(b.1).unwrap_or(std::cmp::Ordering::Equal))
                    .map(|(i, _)| i)
                    .unwrap_or(0);
                legal[best_i]
            };
            if apply_action(&mut state, chosen).is_err() {
                break;
            }
            steps += 1;
        }
        let payoffs = state.terminal_payoffs();
        gto_score += payoffs[gto_seat];
        println!(
            "Game {:>2}/{}: mode={:?} gto_seat=P{} rounds={} pts=[{},{},{},{}] gto_payoff={:.2}",
            g + 1,
            games,
            exp.mask(),
            gto_seat + 1,
            state.round,
            state.players[0].total_points(),
            state.players[1].total_points(),
            state.players[2].total_points(),
            state.players[3].total_points(),
            payoffs[gto_seat]
        );
    }

    println!(
        "\nArena Summary ({} games, {:.2}s): Hybrid GTO Win Rate = {:.1}% (baseline 4p parity = 25.0%)",
        games,
        start.elapsed().as_secs_f64(),
        (gto_score / games as f64) * 100.0
    );
}

fn cmd_bench(args: &[String]) {
    let sims: usize = parse_flag(args, "--sims")
        .and_then(|s| s.parse().ok())
        .unwrap_or(2000);
    for preset in ["base_opening", "orient_cascade", "strongholds_conquest", "cities_endgame", "all_expansions"] {
        let state = GameState::preset(preset, 42);
        let cfg = SolveConfig {
            simulations: sims,
            cfr_iterations: 400,
            threads: 4,
            use_endgame_solver: true,
            seed: 42,
        };
        let rep = solve_hybrid(&state, None, &cfg);
        println!(
            "{:<22} | {:<32} | {:>4}ms | sims/nodes={:<6} | best={} ({:.1}% GTO, {:.1}% EV)",
            preset,
            rep.solver_mode,
            rep.elapsed_ms,
            rep.total_simulations,
            rep.moves[0].action.describe(),
            rep.moves[0].gto_frequency * 100.0,
            rep.moves[0].ev_win_prob * 100.0,
        );
    }
}
