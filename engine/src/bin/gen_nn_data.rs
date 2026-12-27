//! High-speed 14-thread Base 4p Upgraded Hybrid GTO self-play trajectory generator
//! for Apple Silicon MPS ResNet training (`training/train_base_mps.py`).
//! Writes exact fixed-size little-endian binary records (3,216 bytes/sample):
//!   [features: f32 x 224][policy: f32 x 256][regrets: f32 x 256][value: f32 x 4][legal_mask: u8 x 256]

use splendor_engine::eval::{encode_features, evaluate_heuristic_4p, FEATURE_DIM};
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{ExpansionConfig, TurnPhase, NUM_PLAYERS, POLICY_SIZE};
use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::PathBuf;
use std::thread;
use std::time::Instant;

const TRAIN_GAMES: usize = 728; // 52 per thread across 14 cores (~80k positions)
const VAL_GAMES: usize = 56;    // 4 per thread (~6k positions)
const TEST_GAMES: usize = 56;   // 4 per thread (~6k positions)

struct SampleRec {
    features: [f32; FEATURE_DIM],
    policy: [f32; POLICY_SIZE],
    regrets: [f32; POLICY_SIZE],
    value: [f32; NUM_PLAYERS],
    legal_mask: [u8; POLICY_SIZE],
}

fn generate_split(name: &str, games: usize, seed_base: u64, out_path: &PathBuf) -> usize {
    let t0 = Instant::now();
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(8);
    let per = games / threads;
    let rem = games % threads;
    println!("Generating {name} split: {games} Base 4p Upgraded Hybrid GTO games across {threads} threads...");

    let mut handles = Vec::new();
    for tid in 0..threads {
        let count = per + if tid < rem { 1 } else { 0 };
        handles.push(thread::spawn(move || {
            let mut out: Vec<SampleRec> = Vec::with_capacity(count * 115);
            for g in 0..count {
                let seed = seed_base + (tid as u64) * 100_000 + (g as u64) + 1;
                let mut rng = Rng::from_seed(seed ^ 0x517C_C1B7_2722_0A95);
                let mut state = GameState::new(ExpansionConfig::default(), seed);

                struct StepTmp {
                    player: usize,
                    features: [f32; FEATURE_DIM],
                    policy: [f32; POLICY_SIZE],
                    regrets: [f32; POLICY_SIZE],
                    mcts_val_rel: [f64; NUM_PLAYERS],
                    legal_mask: [u8; POLICY_SIZE],
                }
                let mut traj: Vec<StepTmp> = Vec::with_capacity(120);
                let mut steps = 0usize;

                while !state.is_terminal() && steps < 500 {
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
                                if apply_action(&mut nx, a).is_ok() {
                                    let v = evaluate_heuristic_4p(&nx)[p];
                                    if v > bv {
                                        bv = v;
                                        ba = a;
                                    }
                                }
                            }
                            ba
                        };
                        let _ = apply_action(&mut state, act);
                        steps += 1;
                        continue;
                    }

                    let cfg = SolveConfig {
                        simulations: 240,
                        cfr_iterations: 140,
                        threads: 1,
                        use_endgame_solver: true,
                        seed: seed.wrapping_mul(37).wrapping_add(steps as u64 * 19 + 11),
                    };
                    let rep = solve_hybrid(&state, None, &cfg);
                    let feats = encode_features(&state);

                    let mut legal_mask = [0u8; POLICY_SIZE];
                    for &a in &legal {
                        legal_mask[a.policy_index()] = 1;
                    }
                    let mut policy = [0.0f32; POLICY_SIZE];
                    let mut regrets = [0.0f32; POLICY_SIZE];
                    let mut p_sum = 0.0f32;
                    for m in &rep.moves {
                        let idx = m.action.policy_index();
                        legal_mask[idx] = 1;
                        let fp = m.gto_frequency as f32;
                        policy[idx] += fp;
                        p_sum += fp;
                        if (m.regret as f32) > regrets[idx] {
                            regrets[idx] = m.regret as f32;
                        }
                    }
                    if p_sum > 1e-6 {
                        for x in &mut policy {
                            *x /= p_sum;
                        }
                    }

                    let mut mcts_val_rel = [0.0f64; NUM_PLAYERS];
                    for rel in 0..NUM_PLAYERS {
                        mcts_val_rel[rel] = rep.root_equity[(p + rel) % NUM_PLAYERS];
                    }

                    if p_sum > 1e-6 {
                        traj.push(StepTmp {
                            player: p,
                            features: feats,
                            policy,
                            regrets,
                            mcts_val_rel,
                            legal_mask,
                        });
                    }

                    let chosen = rep.sample_gto_action(rng.next_f64()).unwrap_or(legal[0]);
                    if apply_action(&mut state, chosen).is_err() {
                        break;
                    }
                    steps += 1;
                }

                // Reject unfinished games before assigning terminal payoffs!
                if !state.is_terminal() {
                    continue;
                }
                let term = state.terminal_payoffs();
                for s in traj {
                    let mut value = [0.0f32; NUM_PLAYERS];
                    let mut vsum = 0.0f32;
                    for rel in 0..NUM_PLAYERS {
                        let abs_p = (s.player + rel) % NUM_PLAYERS;
                        // Astra-recommended 60% true terminal payoff + 40% solver equity target!
                        let v = (0.60 * term[abs_p] + 0.40 * s.mcts_val_rel[rel]) as f32;
                        value[rel] = v;
                        vsum += v;
                    }
                    if vsum > 1e-6 {
                        for v in &mut value {
                            *v /= vsum;
                        }
                    }
                    out.push(SampleRec {
                        features: s.features,
                        policy: s.policy,
                        regrets: s.regrets,
                        value,
                        legal_mask: s.legal_mask,
                    });
                }
            }
            out
        }));
    }

    let file = File::create(out_path).expect("create split bin");
    let mut w = BufWriter::with_capacity(1 << 20, file);
    let mut total = 0usize;
    for h in handles {
        let recs = h.join().unwrap();
        for rec in recs {
            for &x in &rec.features {
                w.write_all(&x.to_le_bytes()).unwrap();
            }
            for &x in &rec.policy {
                w.write_all(&x.to_le_bytes()).unwrap();
            }
            for &x in &rec.regrets {
                w.write_all(&x.to_le_bytes()).unwrap();
            }
            for &x in &rec.value {
                w.write_all(&x.to_le_bytes()).unwrap();
            }
            w.write_all(&rec.legal_mask).unwrap();
            total += 1;
        }
    }
    w.flush().unwrap();
    println!(
        "  [{name}] wrote {total} samples ({:.1} MB) to {} in {:.1}s",
        (total * 3216) as f64 / (1024.0 * 1024.0),
        out_path.display(),
        t0.elapsed().as_secs_f64()
    );
    total
}

fn main() {
    let dir = PathBuf::from("../training/models/base_v2_data");
    fs::create_dir_all(&dir).expect("mkdir base_v2_data");
    let n_train = generate_split("train", TRAIN_GAMES, 210_000_000, &dir.join("train.bin"));
    let n_val = generate_split("val", VAL_GAMES, 220_000_000, &dir.join("val.bin"));
    let n_test = generate_split("test", TEST_GAMES, 230_000_000, &dir.join("test.bin"));
    println!("Done generating Wave 4 dataset: train={n_train}, val={n_val}, test={n_test} (total={})", n_train + n_val + n_test);
}
