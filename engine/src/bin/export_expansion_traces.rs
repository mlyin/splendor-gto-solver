use splendor_engine::data::{card_by_id, city_by_id, noble_by_id};
use splendor_engine::eval::evaluate_heuristic_4p;
use splendor_engine::json::Json;
use splendor_engine::rng::Rng;
use splendor_engine::rules::{apply_action, legal_actions};
use splendor_engine::solver::hybrid::{solve_hybrid, SolveConfig};
use splendor_engine::state::GameState;
use splendor_engine::types::{
    Action, Color, ExpansionConfig, OrientPower, TradingPost, TurnPhase, NUM_COLORS, NUM_PLAYERS,
};
use std::fs::File;
use std::io::Write;
use std::thread;
use std::time::Instant;

fn cap_color(c: Color) -> &'static str {
    match c {
        Color::White => "White",
        Color::Blue => "Blue",
        Color::Green => "Green",
        Color::Red => "Red",
        Color::Black => "Black",
    }
}

fn slot_label(slot: u8) -> String {
    let tier = slot / 6 + 1;
    let pos = slot % 6 + 1;
    if pos > 4 {
        format!("O{}-{}", tier, pos - 4)
    } else {
        format!("T{}-{}", tier, pos)
    }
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
        Action::TakeTwo(c) => format!("Take 2 {}", cap_color(Color::from_usize(c as usize).unwrap())),
        Action::BuyVisible { slot, double_golds } => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                let col = c.bonus_color.map(cap_color).unwrap_or("Orient");
                let dg = if double_golds > 0 { format!(" [{}x2G]", double_golds) } else { String::new() };
                format!("Buy {} ({} · {} VP){}", slot_label(slot), col, c.points, dg)
            } else {
                act.describe()
            }
        }
        Action::BuyReserved { idx, double_golds } => {
            let cid = state.players[p].reserved[idx as usize].card_id;
            let c = card_by_id(cid);
            let col = c.bonus_color.map(cap_color).unwrap_or("Orient");
            let dg = if double_golds > 0 { format!(" [{}x2G]", double_golds) } else { String::new() };
            format!("Buy Reserved T{} ({} · {} VP){}", c.tier + 1, col, c.points, dg)
        }
        Action::ReserveVisible(slot) => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let c = card_by_id(cid);
                let col = c.bonus_color.map(cap_color).unwrap_or("Orient");
                let g = if state.bank_gold > 0 { " + Gold" } else { "" };
                format!("Reserve {} ({} · {} VP){}", slot_label(slot), col, c.points, g)
            } else {
                act.describe()
            }
        }
        Action::ReserveDeck(d) => {
            if d < 3 {
                format!("Reserve T{} Deck (Blind)", d + 1)
            } else {
                format!("Reserve O{} Deck (Blind)", d - 2)
            }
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
                ("purchased", Json::Arr(pl.purchased.iter().map(|&id| Json::Num(id as f64)).collect())),
                ("nobles", Json::Arr(pl.nobles.iter().map(|&n| Json::Num(n as f64)).collect())),
                ("reserved", Json::Arr(pl.reserved.iter().map(|rc| Json::Num(rc.card_id as f64)).collect())),
                ("claimed_city", pl.claimed_city.map(|c| Json::Num(c as f64)).unwrap_or(Json::Null)),
                ("trading_posts_mask", Json::Num(pl.trading_posts_mask as f64)),
                ("double_gold_cards", Json::Num(pl.double_gold_cards as f64)),
                ("reserved_nobles", Json::Arr(pl.reserved_nobles.iter().map(|&n| Json::Num(n as f64)).collect())),
                ("strongholds_in_supply", Json::Num(pl.strongholds_in_supply as f64)),
            ])
        })
        .collect()
}

fn snapshot_board_cards(state: &GameState) -> Vec<Json> {
    if state.expansions.orient {
        // Full 18-slot board (3 tiers x 6 slots: 0..4 base, 4..6 orient)
        (0..18)
            .map(|s| state.board[s].card_id.map(|id| Json::Num(id as f64)).unwrap_or(Json::Null))
            .collect()
    } else {
        // 12-slot Base grid (T1 0..4, T2 6..10, T3 12..16)
        let mut out = Vec::with_capacity(12);
        for t in 0..3 {
            for col in 0..4 {
                out.push(
                    state.board[t * 6 + col]
                        .card_id
                        .map(|id| Json::Num(id as f64))
                        .unwrap_or(Json::Null),
                );
            }
        }
        out
    }
}

fn snapshot_board_strongholds(state: &GameState) -> Vec<Json> {
    let slots: Vec<usize> = if state.expansions.orient {
        (0..18).collect()
    } else {
        let mut v = Vec::with_capacity(12);
        for t in 0..3 {
            for col in 0..4 {
                v.push(t * 6 + col);
            }
        }
        v
    };
    slots
        .into_iter()
        .map(|s| {
            let bs = state.board[s];
            Json::obj(vec![
                ("owner", bs.stronghold_owner.map(|o| Json::Num(o as f64)).unwrap_or(Json::Null)),
                ("count", Json::Num(bs.stronghold_count as f64)),
            ])
        })
        .collect()
}

#[derive(Default)]
struct Excitement {
    city_claims: usize,
    tp_unlocks: usize,
    distinct_tp_mask: u8,
    tp_bonus_gems: usize,
    orient_buys: usize,
    orient_cascades: usize,
    orient_satchels: usize,
    orient_double_golds: usize,
    orient_discards: usize,
    orient_res_nobles: usize,
    sh_placements: usize,
    sh_removals: usize,
    sh_conquests: usize,
    t3_buys: usize,
}

fn play_and_record(exp: ExpansionConfig, seed: u64) -> (Vec<Json>, GameState, Excitement, f64) {
    let mut state = GameState::new(exp, seed);
    let mut exc = Excitement::default();
    let mut step_jsons: Vec<Json> = Vec::new();
    let mut raw_steps = 0usize;

    while !state.is_terminal() && raw_steps < 900 {
        let p = state.current_player;
        let legal = legal_actions(&state);
        if legal.is_empty() {
            break;
        }

        if state.phase != TurnPhase::MainAction {
            // Resolve micro-phase cleanly & attach event description to the most recent main step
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

            let ev_text: Option<String> = match act {
                Action::TakeBonusGem(c) => {
                    exc.tp_bonus_gems += 1;
                    Some(format!("TP Bonus Gem: +1 {}", cap_color(Color::from_usize(c as usize).unwrap())))
                }
                Action::PairSatchel(c) => {
                    exc.orient_satchels += 1;
                    Some(format!("Orient Satchel -> {}", cap_color(Color::from_usize(c as usize).unwrap())))
                }
                Action::CascadeTake(slot) => {
                    exc.orient_cascades += 1;
                    let card_txt = state.board[slot as usize]
                        .card_id
                        .map(|cid| {
                            let c = card_by_id(cid);
                            format!("{} ({} VP)", slot_label(slot), c.points)
                        })
                        .unwrap_or_else(|| slot_label(slot));
                    Some(format!("Orient Free Cascade -> {}", card_txt))
                }
                Action::ReserveNoble(idx) => {
                    exc.orient_res_nobles += 1;
                    let nid = state.nobles.get(idx as usize).copied().unwrap_or(0);
                    Some(format!("Orient Reserve Noble N{}", nid))
                }
                Action::PlaceStronghold(slot) => {
                    exc.sh_placements += 1;
                    let new_cnt = if state.board[slot as usize].stronghold_owner == Some(p as u8) {
                        state.board[slot as usize].stronghold_count + 1
                    } else {
                        1
                    };
                    Some(format!("Place Stronghold on {} ({}/3)", slot_label(slot), new_cnt))
                }
                Action::MoveStronghold { from, to } => {
                    Some(format!("Move Stronghold {} -> {}", slot_label(from), slot_label(to)))
                }
                Action::RemoveStronghold(slot) => {
                    exc.sh_removals += 1;
                    Some(format!("Remove Opponent Stronghold at {}", slot_label(slot)))
                }
                Action::ConquestBuy { slot, .. } => {
                    exc.sh_conquests += 1;
                    let card_txt = state.board[slot as usize]
                        .card_id
                        .map(|cid| {
                            let c = card_by_id(cid);
                            format!("{} ({} VP)", slot_label(slot), c.points)
                        })
                        .unwrap_or_else(|| slot_label(slot));
                    Some(format!("3/3 Stronghold Conquest Buy: {}!", card_txt))
                }
                Action::ClaimCity(idx) => {
                    let cid = state.cities.get(idx as usize).copied().unwrap_or(0);
                    Some(format!("Claim City: {}", city_by_id(cid).name))
                }
                Action::ClaimNoble(idx) => {
                    let nid = state.nobles.get(idx as usize).copied().unwrap_or(0);
                    Some(format!("Claim Noble N{} (+3 VP)", nid))
                }
                _ => None,
            };

            if let (Some(txt), Some(Json::Obj(last_step))) = (ev_text, step_jsons.last_mut()) {
                if let Some(Json::Arr(evs)) = last_step.get_mut("micro_events") {
                    evs.push(Json::Str(txt));
                }
            }
            let _ = apply_action(&mut state, act);
            raw_steps += 1;
            continue;
        }

        let cfg = SolveConfig {
            simulations: 360,
            cfr_iterations: 180,
            threads: 1,
            use_endgame_solver: true,
            seed: seed.wrapping_mul(37).wrapping_add(raw_steps as u64 * 19 + 3),
        };
        let rep = solve_hybrid(&state, None, &cfg);
        let chosen = rep.best_action().unwrap_or(legal[0]);

        let (ckind, cslot12, cslot18, cmask, ccol, ccid) = match chosen {
            Action::TakeDistinct(m) => ("take3", -1, -1, m, -1, -1),
            Action::TakeTwo(c) => ("take2", -1, -1, 0, c as i32, -1),
            Action::BuyVisible { slot, .. } => {
                let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
                if cid >= 0 {
                    let c = card_by_id(cid as u8);
                    if c.tier == 2 { exc.t3_buys += 1; }
                    if c.is_orient {
                        exc.orient_buys += 1;
                        match c.power {
                            OrientPower::DoubleGold => exc.orient_double_golds += 1,
                            OrientPower::DiscardBonuses(_) => exc.orient_discards += 1,
                            _ => {}
                        }
                    }
                }
                ("buy_vis", slot18_to_12(slot), slot as i32, 0, -1, cid)
            }
            Action::BuyReserved { idx, .. } => {
                let cid = state.players[p].reserved[idx as usize].card_id;
                let c = card_by_id(cid);
                if c.tier == 2 { exc.t3_buys += 1; }
                if c.is_orient {
                    exc.orient_buys += 1;
                    match c.power {
                        OrientPower::DoubleGold => exc.orient_double_golds += 1,
                        OrientPower::DiscardBonuses(_) => exc.orient_discards += 1,
                        _ => {}
                    }
                }
                ("buy_res", -1, -1, 0, -1, cid as i32)
            }
            Action::ReserveVisible(slot) => {
                let cid = state.board[slot as usize].card_id.map(|x| x as i32).unwrap_or(-1);
                ("res_vis", slot18_to_12(slot), slot as i32, 0, -1, cid)
            }
            Action::ReserveDeck(d) => ("res_deck", -1, -1, 0, d as i32, -1),
            _ => ("other", -1, -1, 0, -1, -1),
        };

        let top_moves: Vec<Json> = rep
            .moves
            .iter()
            .take(5)
            .map(|m| {
                Json::obj(vec![
                    ("desc", Json::Str(describe_action_rich(&state, m.action))),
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

        let prev_tp = state.players[p].trading_posts_mask;
        let prev_city = state.players[p].claimed_city;
        let prev_nobles = state.players[p].nobles.len();

        let step_idx = step_jsons.len();
        let mut micro_events: Vec<Json> = Vec::new();

        let mut next_state = state.clone();
        let _ = apply_action(&mut next_state, chosen);

        // Detect instant auto-claims (City, Noble, Trading Post)
        let new_tp = next_state.players[p].trading_posts_mask & !prev_tp;
        if new_tp != 0 {
            exc.distinct_tp_mask |= new_tp;
            for tp in TradingPost::ALL {
                if (new_tp & (1 << (tp as u8))) != 0 {
                    exc.tp_unlocks += 1;
                    micro_events.push(Json::Str(format!("Unlocked Trading Post: {}", tp.name())));
                }
            }
        }
        if next_state.players[p].claimed_city.is_some() && prev_city.is_none() {
            exc.city_claims += 1;
            let cid = next_state.players[p].claimed_city.unwrap();
            micro_events.push(Json::Str(format!("Claimed City: {}!", city_by_id(cid).name)));
        }
        if next_state.players[p].nobles.len() > prev_nobles {
            let nid = *next_state.players[p].nobles.last().unwrap();
            let _ = noble_by_id(nid);
            micro_events.push(Json::Str(format!("Claimed Noble N{} (+3 VP)!", nid)));
        }

        step_jsons.push(Json::obj(vec![
            ("step", Json::Num(step_idx as f64)),
            ("round", Json::Num(state.round as f64)),
            ("player", Json::Num(p as f64)),
            ("bank_gems", Json::Arr(state.bank_gems.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("bank_gold", Json::Num(state.bank_gold as f64)),
            ("deck_counts", Json::Arr([state.decks[0].len(), state.decks[1].len(), state.decks[2].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
            ("orient_deck_counts", Json::Arr([state.decks[3].len(), state.decks[4].len(), state.decks[5].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
            ("nobles", Json::Arr(state.nobles.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("cities", Json::Arr(state.cities.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("board_cards", Json::Arr(snapshot_board_cards(&state))),
            ("board_strongholds", Json::Arr(snapshot_board_strongholds(&state))),
            ("players", Json::Arr(snapshot_players(&state))),
            ("solver_mode", Json::Str(rep.solver_mode)),
            ("endgame_exact", Json::Bool(rep.endgame_exact)),
            ("nash_gap_pct", Json::Num((rep.epsilon_nash_gap * 10000.0).round() / 100.0)),
            ("root_equity", Json::Arr(rep.root_equity.iter().map(|&e| Json::Num((e * 1000.0).round() / 10.0)).collect())),
            ("top_moves", Json::Arr(top_moves)),
            ("chosen_desc", Json::Str(describe_action_rich(&state, chosen))),
            ("chosen_kind", Json::Str(ckind.into())),
            ("chosen_slot12", Json::Num(cslot12 as f64)),
            ("chosen_slot18", Json::Num(cslot18 as f64)),
            ("chosen_mask", Json::Num(cmask as f64)),
            ("chosen_color", Json::Num(ccol as f64)),
            ("chosen_card_id", Json::Num(ccid as f64)),
            ("coach_summary", Json::Str(rep.coach_summary)),
            ("coach_note", Json::Str(coach_note)),
            ("micro_events", Json::Arr(micro_events)),
        ]));

        state = next_state;
        raw_steps += 1;
    }

    let mut pts: Vec<u8> = state.players.iter().map(|pl| pl.total_points()).collect();
    pts.sort();
    let close_bonus = if pts[3].saturating_sub(pts[2]) <= 3 { 4.0 } else { 0.0 };
    let rnd_bonus = if (18..=28).contains(&state.round) { 3.0 } else { 0.0 };

    let score = if exp.cities {
        let multi_city = state.players.iter().filter(|pl| pl.claimed_city.is_some()).count();
        (exc.city_claims as f64) * 5.0
            + if multi_city >= 2 { 10.0 } else { 0.0 }
            + (exc.t3_buys as f64) * 2.0
            + close_bonus
            + rnd_bonus
    } else if exp.trading_posts {
        (exc.distinct_tp_mask.count_ones() as f64) * 5.0
            + (exc.tp_unlocks as f64) * 1.5
            + (exc.tp_bonus_gems as f64) * 0.4
            + close_bonus
            + rnd_bonus
    } else if exp.orient {
        (exc.orient_cascades as f64) * 8.0
            + (exc.orient_satchels as f64) * 3.0
            + (exc.orient_double_golds as f64) * 3.0
            + (exc.orient_discards as f64) * 6.0
            + (exc.orient_res_nobles as f64) * 4.0
            + (exc.orient_buys as f64) * 1.2
            + close_bonus
            + rnd_bonus
    } else {
        // Strongholds
        (exc.sh_conquests as f64) * 18.0
            + (exc.sh_removals as f64) * 2.5
            + (exc.sh_placements as f64) * 0.4
            + (exc.t3_buys as f64) * 2.0
            + close_bonus
            + rnd_bonus
    };

    (step_jsons, state, exc, score)
}

fn main() {
    let t0 = Instant::now();
    let specs: [(&str, ExpansionConfig, u64); 4] = [
        ("cities", ExpansionConfig { cities: true, ..Default::default() }, 301),
        ("trading_posts", ExpansionConfig { trading_posts: true, ..Default::default() }, 401),
        ("orient", ExpansionConfig { orient: true, ..Default::default() }, 501),
        ("strongholds", ExpansionConfig { strongholds: true, ..Default::default() }, 601),
    ];

    for (name, exp, base_seed) in specs {
        let t_exp = Instant::now();
        // Scan 14 seeds in parallel across 14 cores!
        let mut handles = Vec::new();
        for i in 0..14u64 {
            let seed = base_seed + i;
            handles.push(thread::spawn(move || {
                let (steps, final_st, exc, sc) = play_and_record(exp, seed);
                (seed, steps, final_st, exc, sc)
            }));
        }
        let mut best: Option<(u64, Vec<Json>, GameState, Excitement, f64)> = None;
        for h in handles {
            let item = h.join().unwrap();
            if best.as_ref().map(|b| item.4 > b.4).unwrap_or(true) {
                best = Some(item);
            }
        }
        let (seed, steps, final_st, exc, score) = best.unwrap();
        let payoffs = final_st.terminal_payoffs();
        let winner = payoffs
            .iter()
            .enumerate()
            .max_by(|a, b| a.1.total_cmp(b.1))
            .map(|(i, _)| i)
            .unwrap_or(0);

        let out = Json::obj(vec![
            ("expansion", Json::Str(name.into())),
            ("expansions", Json::obj(vec![
                ("cities", Json::Bool(exp.cities)),
                ("trading_posts", Json::Bool(exp.trading_posts)),
                ("orient", Json::Bool(exp.orient)),
                ("strongholds", Json::Bool(exp.strongholds)),
            ])),
            ("seed", Json::Num(seed as f64)),
            ("total_rounds", Json::Num(final_st.round as f64)),
            ("completed_rounds", Json::Num(final_st.round.saturating_sub(1) as f64)),
            ("winner", Json::Num(winner as f64)),
            ("final_payoffs", Json::Arr(payoffs.iter().map(|&v| Json::Num(v)).collect())),
            ("final_players", Json::Arr(snapshot_players(&final_st))),
            ("final_nobles", Json::Arr(final_st.nobles.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("final_cities", Json::Arr(final_st.cities.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("final_bank_gems", Json::Arr(final_st.bank_gems.iter().map(|&v| Json::Num(v as f64)).collect())),
            ("final_bank_gold", Json::Num(final_st.bank_gold as f64)),
            ("final_deck_counts", Json::Arr([final_st.decks[0].len(), final_st.decks[1].len(), final_st.decks[2].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
            ("final_orient_deck_counts", Json::Arr([final_st.decks[3].len(), final_st.decks[4].len(), final_st.decks[5].len()].iter().map(|&v| Json::Num(v as f64)).collect())),
            ("final_board_cards", Json::Arr(snapshot_board_cards(&final_st))),
            ("final_board_strongholds", Json::Arr(snapshot_board_strongholds(&final_st))),
            ("highlights", Json::obj(vec![
                ("city_claims", Json::Num(exc.city_claims as f64)),
                ("tp_unlocks", Json::Num(exc.tp_unlocks as f64)),
                ("distinct_tp_powers", Json::Num(exc.distinct_tp_mask.count_ones() as f64)),
                ("tp_bonus_gems", Json::Num(exc.tp_bonus_gems as f64)),
                ("orient_buys", Json::Num(exc.orient_buys as f64)),
                ("orient_cascades", Json::Num(exc.orient_cascades as f64)),
                ("orient_satchels", Json::Num(exc.orient_satchels as f64)),
                ("orient_double_golds", Json::Num(exc.orient_double_golds as f64)),
                ("orient_discards", Json::Num(exc.orient_discards as f64)),
                ("orient_res_nobles", Json::Num(exc.orient_res_nobles as f64)),
                ("sh_placements", Json::Num(exc.sh_placements as f64)),
                ("sh_removals", Json::Num(exc.sh_removals as f64)),
                ("sh_conquests", Json::Num(exc.sh_conquests as f64)),
                ("t3_buys", Json::Num(exc.t3_buys as f64)),
            ])),
            ("steps", Json::Arr(steps)),
        ]);

        let out_path = format!("../overnight_pack/studies/trace_{}.json", name);
        let mut f = File::create(&out_path).expect("create trace json");
        f.write_all(out.to_string().as_bytes()).expect("write trace json");
        let _ = Rng::from_seed(seed);
        println!(
            "[{:13}] seed={} winner=P{} rounds={} steps={} VP={:?} score={:.1} ({:.1}s) -> {}",
            name,
            seed,
            winner + 1,
            final_st.round.saturating_sub(1),
            out.get("steps").unwrap().as_arr().unwrap().len(),
            final_st.players.iter().map(|pl| pl.total_points()).collect::<Vec<_>>(),
            score,
            t_exp.elapsed().as_secs_f64(),
            out_path
        );
        println!(
            "   Highlights: cities={} tp_unlocks={} (distinct={}) tp_gems={} orient_buys={} cascades={} satchels={} dblgold={} discards={} sh_place={} sh_rem={} sh_conquest={}",
            exc.city_claims, exc.tp_unlocks, exc.distinct_tp_mask.count_ones(), exc.tp_bonus_gems,
            exc.orient_buys, exc.orient_cascades, exc.orient_satchels, exc.orient_double_golds, exc.orient_discards,
            exc.sh_placements, exc.sh_removals, exc.sh_conquests
        );
    }
    println!("\nExported all 4 expansion game traces in {:.1}s!", t0.elapsed().as_secs_f64());
}
