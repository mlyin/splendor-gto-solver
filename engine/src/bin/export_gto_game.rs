use splendor_engine::data::card_by_id;
use splendor_engine::eval::evaluate_heuristic_4p;
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{Action, ExpansionConfig, TurnPhase, NUM_COLORS, NUM_PLAYERS};
use std::fs::File;
use std::io::Write;
use std::time::Instant;

struct StepRecord {
    step_idx: usize,
    round: u16,
    player: usize,
    bank_gems: [u8; NUM_COLORS],
    bank_gold: u8,
    deck_counts: [usize; 3],
    nobles: Vec<u8>,
    board_cards: [Option<u8>; 12], // Base 4p: T1 (0..4), T2 (6..10), T3 (12..16) mapped to 0..12
    players: Vec<Json>,
    solver_mode: String,
    endgame_exact: bool,
    nash_gap_pct: f64,
    root_equity: [f64; NUM_PLAYERS],
    top_moves: Vec<Json>,
    chosen_desc: String,
    chosen_kind: String,
    chosen_slot12: i32,
    chosen_mask: u8,
    chosen_color: i32,
    chosen_card_id: i32,
    coach_summary: String,
    coach_note: String,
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

fn describe_card_action(state: &GameState, act: Action) -> String {
    match act {
        Action::BuyVisible { slot, .. } => {
            let tier = slot / 6 + 1;
            let pos = slot % 6 + 1;
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                format!(
                    "Buy T{}-{} ({} · {} VP)",
                    tier,
                    pos,
                    c.bonus_color.map(|bc| bc.name()).unwrap_or("?"),
                    c.points
                )
            } else {
                act.describe()
            }
        }
        Action::ReserveVisible(slot) => {
            let tier = slot / 6 + 1;
            let pos = slot % 6 + 1;
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                format!(
                    "Reserve T{}-{} ({} · {} VP) + Gold",
                    tier,
                    pos,
                    c.bonus_color.map(|bc| bc.name()).unwrap_or("?"),
                    c.points
                )
            } else {
                act.describe()
            }
        }
        Action::BuyReserved { idx, .. } => {
            let cid = state.players[state.current_player].reserved[idx as usize].card_id;
            let c = card_by_id(cid);
            format!(
                "Buy Reserved T{} ({} · {} VP)",
                c.tier + 1,
                c.bonus_color.map(|bc| bc.name()).unwrap_or("?"),
                c.points
            )
        }
        _ => act.describe(),
    }
}

fn snapshot_players(state: &GameState) -> Vec<Json> {
    (0..NUM_PLAYERS)
        .map(|p| {
            let pl = &state.players[p];
            Json::obj(vec![
                ("gems", Json::Arr(pl.gems.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("gold", Json::Num(pl.gold as f64)),
                ("bonuses", Json::Arr(pl.bonuses.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("points", Json::Num(pl.total_points() as f64)),
                ("cards", Json::Num(pl.card_count() as f64)),
                ("nobles", Json::Arr(pl.nobles.iter().map(|&n| Json::Num(n as f64)).collect())),
                ("reserved", Json::Arr(pl.reserved.iter().map(|rc| Json::Num(rc.card_id as f64)).collect())),
            ])
        })
        .collect()
}

fn play_and_record(seed: u64) -> (Vec<StepRecord>, GameState, usize, bool, bool, bool) {
    let mut rng = Rng::from_seed(seed ^ 0x517C_C1B7_2722_0A95);
    let mut state = GameState::new(ExpansionConfig::default(), seed);
    let mut records = Vec::new();
    let mut had_t3_res = false;
    let mut had_t3_buy = false;
    let mut had_noble = false;
    let mut steps = 0usize;

    while !state.is_terminal() && steps < 500 {
        let p = state.current_player;
        let phase = state.phase;
        let legal = legal_actions(&state);

        if phase != TurnPhase::MainAction {
            // Auto-resolve DiscardGem / ClaimNoble micro-phase cleanly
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
            simulations: 420,
            cfr_iterations: 220,
            threads: 4,
            use_endgame_solver: true,
            seed: seed.wrapping_mul(37).wrapping_add(steps as u64 * 19),
        };
        let rep = solve_hybrid(&state, None, &cfg);
        let chosen = rep.best_action().unwrap_or(legal[0]);

        let mut board_cards = [None; 12];
        for t in 0..3 {
            for col in 0..4 {
                board_cards[t * 4 + col] = state.board[t * 6 + col].card_id;
            }
        }

        let (ckind, cslot, cmask, ccol, ccid) = match chosen {
            Action::TakeDistinct(m) => ("take3", -1, m, -1, -1),
            Action::TakeTwo(c) => ("take2", -1, 0, c as i32, -1),
            Action::BuyVisible { slot, .. } => {
                let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
                if cid >= 0 && card_by_id(cid as u8).tier == 2 {
                    had_t3_buy = true;
                }
                ("buy_vis", slot18_to_12(slot), 0, -1, cid)
            }
            Action::BuyReserved { idx, .. } => {
                let cid = state.players[p].reserved[idx as usize].card_id;
                if card_by_id(cid).tier == 2 {
                    had_t3_buy = true;
                }
                ("buy_res", -1, 0, -1, cid as i32)
            }
            Action::ReserveVisible(slot) => {
                let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
                if cid >= 0 && card_by_id(cid as u8).tier == 2 {
                    had_t3_res = true;
                }
                ("res_vis", slot18_to_12(slot), 0, -1, cid)
            }
            Action::ReserveDeck(d) => ("res_deck", -1, 0, d as i32, -1),
            _ => ("other", -1, 0, -1, -1),
        };

        let top_moves: Vec<Json> = rep
            .moves
            .iter()
            .take(5)
            .map(|m| {
                Json::obj(vec![
                    ("desc", Json::Str(describe_card_action(&state, m.action))),
                    ("freq_pct", Json::Num((m.gto_frequency * 1000.0).round() / 10.0)),
                    ("ev_pct", Json::Num((m.ev_win_prob * 1000.0).round() / 10.0)),
                    ("delta_ev_pct", Json::Num((m.delta_ev * 1000.0).round() / 10.0)),
                    ("sims", Json::Num(m.mcts_visits as f64)),
                ])
            })
            .collect();

        let coach_note = rep
            .coach_reasons
            .first()
            .cloned()
            .unwrap_or_else(|| "Maximizes 4-player win equity on the simplex.".into());

        records.push(StepRecord {
            step_idx: records.len(),
            round: state.round as u16,
            player: p,
            bank_gems: state.bank_gems,
            bank_gold: state.bank_gold,
            deck_counts: [state.decks[0].len(), state.decks[1].len(), state.decks[2].len()],
            nobles: state.nobles.clone(),
            board_cards,
            players: snapshot_players(&state),
            solver_mode: rep.solver_mode.clone(),
            endgame_exact: rep.endgame_exact,
            nash_gap_pct: (rep.epsilon_nash_gap * 10000.0).round() / 100.0,
            root_equity: rep.root_equity,
            top_moves,
            chosen_desc: describe_card_action(&state, chosen),
            chosen_kind: ckind.into(),
            chosen_slot12: cslot,
            chosen_mask: cmask,
            chosen_color: ccol,
            chosen_card_id: ccid,
            coach_summary: rep.coach_summary.clone(),
            coach_note,
        });

        let prev_nobles: usize = state.players.iter().map(|pl| pl.nobles.len()).sum();
        let _ = apply_action(&mut state, chosen);
        let after_nobles: usize = state.players.iter().map(|pl| pl.nobles.len()).sum();
        if after_nobles > prev_nobles {
            had_noble = true;
        }
        steps += 1;
        let _ = rng.next_f64();
    }

    let rnd = state.round as usize;
    (records, state, rnd, had_t3_res, had_t3_buy, had_noble)
}

fn main() {
    let t0 = Instant::now();
    let mut best_seed = 0u64;
    let mut best_score = -1.0f64;
    let mut best_pack = None;

    for seed in 201..215u64 {
        let (recs, final_st, rnd, has_t3r, has_t3b, has_nob) = play_and_record(seed);
        let p1_take3 = recs.first().map(|r| r.chosen_kind == "take3").unwrap_or(false);
        let mut pts: Vec<u8> = final_st.players.iter().map(|pl| pl.total_points()).collect();
        pts.sort();
        let close = pts[3].saturating_sub(pts[2]) <= 3;
        let mut sc = 0.0;
        if p1_take3 { sc += 3.0; }
        if has_t3r { sc += 2.5; }
        if has_t3b { sc += 3.0; }
        if has_nob { sc += 3.0; }
        if close { sc += 2.0; }
        if (22..=29).contains(&rnd) { sc += 2.5; }
        println!(
            "Seed {seed}: rounds={rnd} moves={} p1_t3={p1_take3} t3_res={has_t3r} t3_buy={has_t3b} noble={has_nob} final_vp={:?} score={sc:.1}",
            recs.len(),
            final_st.players.iter().map(|pl| pl.total_points()).collect::<Vec<_>>()
        );
        if sc > best_score {
            best_score = sc;
            best_seed = seed;
            best_pack = Some((recs, final_st));
        }
    }

    let (recs, final_st) = best_pack.unwrap();
    let payoffs = final_st.terminal_payoffs();
    let winner = payoffs
        .iter()
        .enumerate()
        .max_by(|a, b| a.1.total_cmp(b.1))
        .map(|(i, _)| i)
        .unwrap_or(0);

    let steps_json: Vec<Json> = recs
        .into_iter()
        .map(|r| {
            Json::obj(vec![
                ("step", Json::Num(r.step_idx as f64)),
                ("round", Json::Num(r.round as f64)),
                ("player", Json::Num(r.player as f64)),
                ("bank_gems", Json::Arr(r.bank_gems.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("bank_gold", Json::Num(r.bank_gold as f64)),
                ("deck_counts", Json::Arr(r.deck_counts.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("nobles", Json::Arr(r.nobles.iter().map(|&v| Json::Num(v as f64)).collect())),
                ("board_cards", Json::Arr(r.board_cards.iter().map(|c| c.map(|id| Json::Num(id as f64)).unwrap_or(Json::Null)).collect())),
                ("players", Json::Arr(r.players)),
                ("solver_mode", Json::Str(r.solver_mode)),
                ("endgame_exact", Json::Bool(r.endgame_exact)),
                ("nash_gap_pct", Json::Num(r.nash_gap_pct)),
                ("root_equity", Json::Arr(r.root_equity.iter().map(|&e| Json::Num((e * 1000.0).round() / 10.0)).collect())),
                ("top_moves", Json::Arr(r.top_moves)),
                ("chosen_desc", Json::Str(r.chosen_desc)),
                ("chosen_kind", Json::Str(r.chosen_kind)),
                ("chosen_slot12", Json::Num(r.chosen_slot12 as f64)),
                ("chosen_mask", Json::Num(r.chosen_mask as f64)),
                ("chosen_color", Json::Num(r.chosen_color as f64)),
                ("chosen_card_id", Json::Num(r.chosen_card_id as f64)),
                ("coach_summary", Json::Str(r.coach_summary)),
                ("coach_note", Json::Str(r.coach_note)),
            ])
        })
        .collect();

    let mut final_board = [None; 12];
    for t in 0..3 {
        for col in 0..4 {
            final_board[t * 4 + col] = final_st.board[t * 6 + col].card_id;
        }
    }

    let out = Json::obj(vec![
        ("seed", Json::Num(best_seed as f64)),
        ("total_rounds", Json::Num(final_st.round as f64)),
        ("winner", Json::Num(winner as f64)),
        ("final_payoffs", Json::Arr(payoffs.iter().map(|&v| Json::Num(v)).collect())),
        ("final_players", Json::Arr(snapshot_players(&final_st))),
        ("final_nobles", Json::Arr(final_st.nobles.iter().map(|&v| Json::Num(v as f64)).collect())),
        ("final_bank_gems", Json::Arr(final_st.bank_gems.iter().map(|&v| Json::Num(v as f64)).collect())),
        ("final_bank_gold", Json::Num(final_st.bank_gold as f64)),
        ("final_deck_counts", Json::Arr([final_st.decks[0].len(), final_st.decks[1].len(), final_st.decks[2].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
        ("final_board_cards", Json::Arr(final_board.iter().map(|c| c.map(|id| Json::Num(id as f64)).unwrap_or(Json::Null)).collect())),
        ("steps", Json::Arr(steps_json)),
    ]);

    let out_path = "../docs/gto_showcase_game.json";
    let mut f = File::create(out_path).expect("create json");
    f.write_all(out.to_string().as_bytes()).expect("write json");
    println!(
        "\nSelected best showcase game: seed={best_seed}, winner=P{}, rounds={} ({:.1}s) -> {out_path}",
        winner + 1,
        final_st.round,
        t0.elapsed().as_secs_f64()
    );
}
