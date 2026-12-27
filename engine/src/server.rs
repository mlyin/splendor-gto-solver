//! Zero-dependency multithreaded HTTP/1.1 + JSON API server for the 4-Player Splendor GTO Solver.

use crate::codec::{action_from_json, action_to_json};
use crate::data::{card_by_id, city_by_id, noble_by_id};
use crate::json::Json;
use crate::rng::Rng;
use crate::rules::{apply_action, legal_actions};
use crate::solver::hybrid::{solve_hybrid, SolveConfig};
use crate::solver::nn_bridge::NeuralModel;
use crate::state::{card_to_json, catalog_json, GameState};
use crate::types::{ExpansionConfig, TradingPost};
use std::collections::HashMap;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Clone, Debug)]
struct AcquisitionEvent {
    seat: usize,
    round: u16,
    turn: u16,
    kind: String, // "card" | "noble" | "city" | "trading_post" | "double_gold"
    item_id: u8,
    points_gained: u8,
    total_vp_after: u8,
    summary: String,
}

impl AcquisitionEvent {
    fn to_json(&self) -> Json {
        Json::obj(vec![
            ("seat", Json::Num(self.seat as f64)),
            ("round", Json::Num(self.round as f64)),
            ("turn", Json::Num(self.turn as f64)),
            ("kind", Json::Str(self.kind.clone())),
            ("item_id", Json::Num(self.item_id as f64)),
            ("points_gained", Json::Num(self.points_gained as f64)),
            ("total_vp_after", Json::Num(self.total_vp_after as f64)),
            ("summary", Json::Str(self.summary.clone())),
            (
                "card",
                if self.kind == "card" || self.kind == "double_gold" {
                    card_to_json(self.item_id)
                } else {
                    Json::Null
                },
            ),
        ])
    }
}

#[derive(Clone)]
struct TimelineEntry {
    state: GameState,
    action_label: String,
    actor: Option<usize>,
    acq_len: usize,
    move_log_len: usize,
}

struct GameSession {
    timeline: Vec<TimelineEntry>,
    cursor: usize,
    move_log: Vec<String>,
    acquisitions: Vec<AcquisitionEvent>,
}

impl GameSession {
    fn new(initial: GameState) -> Self {
        Self {
            timeline: vec![TimelineEntry {
                state: initial,
                action_label: "Initial Deal".into(),
                actor: None,
                acq_len: 0,
                move_log_len: 0,
            }],
            cursor: 0,
            move_log: Vec::new(),
            acquisitions: Vec::new(),
        }
    }

    fn current_state(&self) -> &GameState {
        &self.timeline[self.cursor].state
    }

    /// Truncates alternate future if branching from an earlier point in the timeline,
    /// then pushes the new state.
    fn push_next(&mut self, next_state: GameState, actor: Option<usize>, log_entry: String) {
        if self.cursor + 1 < self.timeline.len() {
            let cur = &self.timeline[self.cursor];
            self.acquisitions.truncate(cur.acq_len);
            self.move_log.truncate(cur.move_log_len);
            self.timeline.truncate(self.cursor + 1);
        }
        let prev_state = self.timeline[self.cursor].state.clone();
        if let Some(seat) = actor {
            record_acquisitions(&prev_state, &next_state, seat, &mut self.acquisitions);
        }
        self.move_log.push(log_entry.clone());
        let acq_len = self.acquisitions.len();
        let move_log_len = self.move_log.len();
        self.timeline.push(TimelineEntry {
            state: next_state,
            action_label: log_entry,
            actor,
            acq_len,
            move_log_len,
        });
        self.cursor = self.timeline.len() - 1;
    }
}

struct SharedState {
    sessions: HashMap<String, GameSession>,
    model: Option<Arc<NeuralModel>>,
    next_id: u64,
    web_dist: Option<PathBuf>,
}

pub fn run_server(addr: &str, weights_path: Option<String>, web_dist: Option<PathBuf>) {
    let model = weights_path.and_then(|p| match NeuralModel::load_from_path(&p) {
        Ok(m) => {
            println!("Loaded neural weights '{}' from {}", m.name, p);
            Some(Arc::new(m))
        }
        Err(e) => {
            eprintln!("Warning: failed to load weights {}: {}", p, e);
            None
        }
    });

    let shared = Arc::new(Mutex::new(SharedState {
        sessions: HashMap::new(),
        model,
        next_id: 1,
        web_dist,
    }));

    let listener = TcpListener::bind(addr).expect("Failed to bind HTTP server address");
    println!("Splendor 4p GTO Solver API listening on http://{}", addr);

    for stream in listener.incoming() {
        match stream {
            Ok(stream) => {
                let shared_ref = Arc::clone(&shared);
                thread::spawn(move || {
                    handle_connection(stream, shared_ref);
                });
            }
            Err(e) => eprintln!("Accept error: {}", e),
        }
    }
}

fn handle_connection(mut stream: TcpStream, shared: Arc<Mutex<SharedState>>) {
    let req = match read_http_request(&mut stream) {
        Ok(r) => r,
        Err(_) => return,
    };

    if req.method == "OPTIONS" {
        write_response(&mut stream, 204, "text/plain", b"");
        return;
    }

    let path = req.path.split('?').next().unwrap_or("/");
    match (req.method.as_str(), path) {
        ("GET", "/api/health") => {
            let guard = shared.lock().unwrap();
            let mut avail = Vec::new();
            for (id, label, rel) in [
                ("resnet_v2", "Apple Silicon MPS ResNet v2 (128x2)", "../training/models/splendor_base_resnet_v2.json"),
                ("selfplay_nn", "PyTorch Self-Play RL Net", "../training/models/splendor_gto_latest.json"),
                ("deep_cfr", "PyTorch Deep CFR Net", "../training/models/splendor_deep_cfr.json"),
            ] {
                if PathBuf::from(rel).exists() {
                    avail.push(Json::obj(vec![
                        ("id", Json::Str(id.into())),
                        ("label", Json::Str(label.into())),
                        ("path", Json::Str(rel.into())),
                    ]));
                }
            }
            let resp = Json::obj(vec![
                ("status", Json::Str("ok".into())),
                (
                    "neural_model",
                    guard
                        .model
                        .as_ref()
                        .map(|m| Json::Str(m.name.clone()))
                        .unwrap_or(Json::Null),
                ),
                ("available_models", Json::Arr(avail)),
                ("active_sessions", Json::Num(guard.sessions.len() as f64)),
            ]);
            write_json(&mut stream, 200, &resp);
        }
        ("GET", "/api/catalog") => {
            let mut cat = catalog_json();
            if let Json::Obj(ref mut map) = cat {
                map.insert(
                    "presets".into(),
                    Json::Arr(vec![
                        preset_meta("base_opening", "Base 4p Opening", "Fresh 4-player Base Splendor game"),
                        preset_meta("exact_endgame", "Exact Endgame Race", "4 players at 11-13 VP — triggers Exact/Max^n Endgame Solver"),
                        preset_meta("orient_cascade", "The Orient: Cascades & Sacrifices", "Live Satchel, Double Gold, Reserve Noble, and O3 Discard-2 cards"),
                        preset_meta("trading_posts_synergy", "Trading Posts: Power Combos", "Active Route to the Orient coat-of-arms powers & race"),
                        preset_meta("strongholds_conquest", "Strongholds: 3/3 Conquest Lock", "Seat 1 threatens 3-stronghold Conquest on Tier 3 while opponents block"),
                        preset_meta("cities_endgame", "Cities: Objective Showdown", "3 City tiles active with multiple seats closing on winning conditions"),
                        preset_meta("all_expansions", "All 4 Expansions Combined", "Full 4-player chaos: Cities + Trading Posts + Orient + Strongholds"),
                    ]),
                );
            }
            write_json(&mut stream, 200, &cat);
        }
        ("POST", "/api/game/new") => {
            let body = Json::parse(&req.body).unwrap_or(Json::Null);
            let seed = body
                .get("seed")
                .and_then(|v| v.as_u64())
                .unwrap_or_else(now_seed);
            let state = if let Some(preset) = body.get("preset").and_then(|v| v.as_str()) {
                if !preset.is_empty() && preset != "custom" {
                    GameState::preset(preset, seed)
                } else {
                    GameState::new(parse_expansions(&body), seed)
                }
            } else {
                GameState::new(parse_expansions(&body), seed)
            };

            let mut guard = shared.lock().unwrap();
            let sid = format!("g{}", guard.next_id);
            guard.next_id += 1;
            let sess = GameSession::new(state);
            let resp = session_payload(&sid, &sess);
            guard.sessions.insert(sid, sess);
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/game/action") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let act_json = match body.get("action") {
                Some(a) => a,
                None => return write_error(&mut stream, 400, "Missing action"),
            };
            let action = match action_from_json(act_json) {
                Ok(a) => a,
                Err(e) => return write_error(&mut stream, 400, &e),
            };

            let mut guard = shared.lock().unwrap();
            let sess = match guard.sessions.get_mut(&sid) {
                Some(s) => s,
                None => return write_error(&mut stream, 404, "Session not found"),
            };
            let mut next_state = sess.current_state().clone();
            let actor = next_state.current_player;
            if let Err(e) = apply_action(&mut next_state, action) {
                return write_error(&mut stream, 400, &e);
            }
            sess.push_next(
                next_state,
                Some(actor),
                format!("P{}: {}", actor + 1, action.describe()),
            );
            let resp = session_payload(&sid, sess);
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/game/undo") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let mut guard = shared.lock().unwrap();
            let sess = match guard.sessions.get_mut(&sid) {
                Some(s) => s,
                None => return write_error(&mut stream, 404, "Session not found"),
            };
            if sess.cursor > 0 {
                sess.cursor -= 1;
            }
            let resp = session_payload(&sid, sess);
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/game/seek") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let step = body.get("step").and_then(|v| v.as_usize()).unwrap_or(0);
            let mut guard = shared.lock().unwrap();
            let sess = match guard.sessions.get_mut(&sid) {
                Some(s) => s,
                None => return write_error(&mut stream, 404, "Session not found"),
            };
            sess.cursor = step.min(sess.timeline.len().saturating_sub(1));
            let resp = session_payload(&sid, sess);
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/game/edit") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let patch = body.get("patch").unwrap_or(&body);
            let mut guard = shared.lock().unwrap();
            let sess = match guard.sessions.get_mut(&sid) {
                Some(s) => s,
                None => return write_error(&mut stream, 404, "Session not found"),
            };
            let mut next_state = sess.current_state().clone();
            if let Err(e) = next_state.apply_patch_json(patch) {
                return write_error(&mut stream, 400, &e);
            }
            sess.push_next(next_state, None, "State edited manually".into());
            let resp = session_payload(&sid, sess);
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/solve") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let (state_clone, model_opt) = {
                let guard = shared.lock().unwrap();
                let sess = match guard.sessions.get(&sid) {
                    Some(s) => s,
                    None => return write_error(&mut stream, 404, "Session not found"),
                };
                (sess.current_state().clone(), guard.model.clone())
            };

            let cfg = SolveConfig {
                simulations: body
                    .get("simulations")
                    .and_then(|v| v.as_usize())
                    .unwrap_or(1600)
                    .clamp(100, 12000),
                cfr_iterations: body
                    .get("cfr_iterations")
                    .and_then(|v| v.as_usize())
                    .unwrap_or(400)
                    .clamp(60, 2000),
                threads: body
                    .get("threads")
                    .and_then(|v| v.as_usize())
                    .unwrap_or(4)
                    .clamp(1, 8),
                use_endgame_solver: body
                    .get("use_endgame_solver")
                    .and_then(|v| v.as_bool())
                    .unwrap_or(true),
                seed: body
                    .get("seed")
                    .and_then(|v| v.as_u64())
                    .unwrap_or_else(now_seed),
            };

            let report = solve_hybrid(&state_clone, model_opt.as_deref(), &cfg);
            write_json(&mut stream, 200, &report.to_json());
        }
        ("POST", "/api/game/step_gto") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let sid = match body.get("session_id").and_then(|v| v.as_str()) {
                Some(s) => s.to_string(),
                None => return write_error(&mut stream, 400, "Missing session_id"),
            };
            let sample_mixed = body
                .get("sample_mixed")
                .and_then(|v| v.as_bool())
                .unwrap_or(false);
            let seed = now_seed();

            let (state_clone, model_opt) = {
                let guard = shared.lock().unwrap();
                let sess = match guard.sessions.get(&sid) {
                    Some(s) => s,
                    None => return write_error(&mut stream, 404, "Session not found"),
                };
                (sess.current_state().clone(), guard.model.clone())
            };

            let cfg = SolveConfig {
                simulations: body
                    .get("simulations")
                    .and_then(|v| v.as_usize())
                    .unwrap_or(1200)
                    .clamp(100, 8000),
                cfr_iterations: body
                    .get("cfr_iterations")
                    .and_then(|v| v.as_usize())
                    .unwrap_or(300)
                    .clamp(60, 1500),
                threads: 4,
                use_endgame_solver: true,
                seed,
            };

            let report = solve_hybrid(&state_clone, model_opt.as_deref(), &cfg);
            let mut rng = Rng::from_seed(seed ^ 0xA5A5_5A5A);
            let chosen = if sample_mixed {
                report.sample_gto_action(rng.next_f64())
            } else {
                report.best_action()
            };

            let action = match chosen {
                Some(a) => a,
                None => return write_error(&mut stream, 400, "No legal action available"),
            };

            let mut guard = shared.lock().unwrap();
            let sess = match guard.sessions.get_mut(&sid) {
                Some(s) => s,
                None => return write_error(&mut stream, 404, "Session not found"),
            };
            let mut next_state = sess.current_state().clone();
            let actor = next_state.current_player;
            if let Err(e) = apply_action(&mut next_state, action) {
                return write_error(&mut stream, 400, &e);
            }
            sess.push_next(
                next_state,
                Some(actor),
                format!("P{} (GTO): {}", actor + 1, action.describe()),
            );

            let mut resp = session_payload(&sid, sess);
            if let Json::Obj(ref mut map) = resp {
                map.insert("played_action".into(), action_to_json(action));
                map.insert("report".into(), report.to_json());
            }
            write_json(&mut stream, 200, &resp);
        }
        ("POST", "/api/model/select") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let mode = body
                .get("mode")
                .and_then(|v| v.as_str())
                .unwrap_or("hybrid");
            let path_opt = match mode {
                "hybrid" => None,
                "resnet_v2" => Some("../training/models/splendor_base_resnet_v2.json".to_string()),
                "selfplay_nn" => Some("../training/models/splendor_gto_latest.json".to_string()),
                "deep_cfr" => Some("../training/models/splendor_deep_cfr.json".to_string()),
                _ => body.get("path").and_then(|v| v.as_str()).map(|s| s.to_string()),
            };
            match path_opt {
                None => {
                    let mut guard = shared.lock().unwrap();
                    guard.model = None;
                    write_json(
                        &mut stream,
                        200,
                        &Json::obj(vec![
                            ("status", Json::Str("unloaded".into())),
                            ("neural_model", Json::Null),
                        ]),
                    );
                }
                Some(path) => match NeuralModel::load_from_path(&path) {
                    Ok(m) => {
                        let name = m.name.clone();
                        let mut guard = shared.lock().unwrap();
                        guard.model = Some(Arc::new(m));
                        write_json(
                            &mut stream,
                            200,
                            &Json::obj(vec![
                                ("status", Json::Str("loaded".into())),
                                ("neural_model", Json::Str(name)),
                            ]),
                        );
                    }
                    Err(e) => write_error(&mut stream, 400, &e),
                },
            }
        }
        ("POST", "/api/model/load") => {
            let body = match Json::parse(&req.body) {
                Ok(b) => b,
                Err(e) => return write_error(&mut stream, 400, &e),
            };
            let path = match body.get("path").and_then(|v| v.as_str()) {
                Some(p) => p,
                None => return write_error(&mut stream, 400, "Missing path"),
            };
            match NeuralModel::load_from_path(path) {
                Ok(m) => {
                    let name = m.name.clone();
                    let mut guard = shared.lock().unwrap();
                    guard.model = Some(Arc::new(m));
                    write_json(
                        &mut stream,
                        200,
                        &Json::obj(vec![
                            ("status", Json::Str("loaded".into())),
                            ("name", Json::Str(name)),
                        ]),
                    );
                }
                Err(e) => write_error(&mut stream, 400, &e),
            }
        }
        ("GET", _) | ("HEAD", _) => {
            // Serve static frontend files if --web-dist is configured (with Range support for MP4 streaming)
            let dist_opt = shared.lock().unwrap().web_dist.clone();
            if let Some(dist) = dist_opt {
                let rel = if path == "/" { "index.html" } else { path.trim_start_matches('/') };
                // Prevent path traversal
                if !rel.contains("..") {
                    let mut full = dist.join(rel);
                    if !full.exists() {
                        full = dist.join("index.html");
                    }
                    if let Ok(bytes) = std::fs::read(&full) {
                        let mime = content_type_for(&full);
                        let is_head = req.method == "HEAD";
                        if let Some((start, end)) = req.range.as_deref().and_then(|r| parse_byte_range(r, bytes.len())) {
                            write_partial_response(&mut stream, mime, &bytes, start, end, is_head);
                        } else {
                            write_static_response(&mut stream, 200, mime, &bytes, is_head);
                        }
                        return;
                    }
                }
            }
            write_error(&mut stream, 404, "Not found");
        }
        _ => write_error(&mut stream, 404, "Endpoint not found"),
    }
}

fn preset_meta(id: &str, name: &str, desc: &str) -> Json {
    Json::obj(vec![
        ("id", Json::Str(id.into())),
        ("name", Json::Str(name.into())),
        ("description", Json::Str(desc.into())),
    ])
}

fn parse_expansions(body: &Json) -> ExpansionConfig {
    let exp = body.get("expansions").unwrap_or(body);
    ExpansionConfig {
        cities: exp.get("cities").and_then(|v| v.as_bool()).unwrap_or(false),
        trading_posts: exp
            .get("trading_posts")
            .and_then(|v| v.as_bool())
            .unwrap_or(false),
        orient: exp.get("orient").and_then(|v| v.as_bool()).unwrap_or(false),
        strongholds: exp
            .get("strongholds")
            .and_then(|v| v.as_bool())
            .unwrap_or(false),
    }
}

fn record_acquisitions(
    before: &GameState,
    after: &GameState,
    seat: usize,
    out: &mut Vec<AcquisitionEvent>,
) {
    let pb = &before.players[seat];
    let pa = &after.players[seat];
    let total_after = pa.total_points();

    // Newly purchased development cards
    if pa.purchased.len() > pb.purchased.len() {
        for &cid in &pa.purchased[pb.purchased.len()..] {
            let c = card_by_id(cid);
            let bonus_txt = c
                .bonus_color
                .map(|col| {
                    if c.bonus_count > 1 {
                        format!("+{} {}", c.bonus_count, col.name())
                    } else {
                        format!("+1 {}", col.name())
                    }
                })
                .unwrap_or_else(|| "Satchel bonus".into());
            let tier_lbl = if c.is_orient {
                format!("Orient T{}", c.tier + 1)
            } else {
                format!("Tier {}", c.tier + 1)
            };
            out.push(AcquisitionEvent {
                seat,
                round: before.round,
                turn: before.turn_number,
                kind: "card".into(),
                item_id: cid,
                points_gained: c.points,
                total_vp_after: total_after,
                summary: format!("Bought {} card ({}, +{} VP)", tier_lbl, bonus_txt, c.points),
            });
        }
    }

    // Newly acquired Orient Double-Gold voucher
    if pa.double_gold_cards > pb.double_gold_cards {
        out.push(AcquisitionEvent {
            seat,
            round: before.round,
            turn: before.turn_number,
            kind: "double_gold".into(),
            item_id: 95,
            points_gained: 0,
            total_vp_after: total_after,
            summary: "Bought Orient 2x Wild Gold voucher".into(),
        });
    }

    // Newly claimed Nobles
    if pa.nobles.len() > pb.nobles.len() {
        for &nid in &pa.nobles[pb.nobles.len()..] {
            let n = noble_by_id(nid);
            out.push(AcquisitionEvent {
                seat,
                round: before.round,
                turn: before.turn_number,
                kind: "noble".into(),
                item_id: nid,
                points_gained: n.points,
                total_vp_after: total_after,
                summary: format!("Claimed Noble #{} (+{} VP)", nid + 1, n.points),
            });
        }
    }

    // Newly claimed City
    if pb.claimed_city.is_none() {
        if let Some(cid) = pa.claimed_city {
            let city = city_by_id(cid);
            out.push(AcquisitionEvent {
                seat,
                round: before.round,
                turn: before.turn_number,
                kind: "city".into(),
                item_id: cid,
                points_gained: 0,
                total_vp_after: total_after,
                summary: format!("Claimed City: {} ({}+ VP req)", city.name, city.points_req),
            });
        }
    }

    // Newly unlocked Trading Posts
    let new_tp = pa.trading_posts_mask & !pb.trading_posts_mask;
    if new_tp != 0 {
        let old_tp_pts = pb.total_points().saturating_sub(pb.card_and_noble_points);
        let new_tp_pts = pa.total_points().saturating_sub(pa.card_and_noble_points);
        let delta_tp = new_tp_pts.saturating_sub(old_tp_pts);
        for tp in TradingPost::ALL {
            if (new_tp & (1 << (tp as u8))) != 0 {
                out.push(AcquisitionEvent {
                    seat,
                    round: before.round,
                    turn: before.turn_number,
                    kind: "trading_post".into(),
                    item_id: tp as u8,
                    points_gained: delta_tp,
                    total_vp_after: total_after,
                    summary: format!("Unlocked Trading Post: {}", tp.name()),
                });
            }
        }
    }
}

fn session_payload(sid: &str, sess: &GameSession) -> Json {
    let entry = &sess.timeline[sess.cursor];
    let state = &entry.state;
    let visible_log = &sess.move_log[..entry.move_log_len.min(sess.move_log.len())];
    let visible_acqs = &sess.acquisitions[..entry.acq_len.min(sess.acquisitions.len())];

    let timeline_meta: Vec<Json> = sess
        .timeline
        .iter()
        .enumerate()
        .map(|(i, te)| {
            Json::obj(vec![
                ("step", Json::Num(i as f64)),
                ("round", Json::Num(te.state.round as f64)),
                ("label", Json::Str(te.action_label.clone())),
                (
                    "actor",
                    te.actor.map(|a| Json::Num(a as f64)).unwrap_or(Json::Null),
                ),
            ])
        })
        .collect();

    Json::obj(vec![
        ("session_id", Json::Str(sid.to_string())),
        ("state", state.to_json()),
        (
            "legal_actions",
            Json::Arr(
                legal_actions(state)
                    .into_iter()
                    .map(action_to_json)
                    .collect(),
            ),
        ),
        (
            "move_log",
            Json::Arr(
                visible_log
                    .iter()
                    .rev()
                    .take(40)
                    .rev()
                    .map(|s| Json::Str(s.clone()))
                    .collect(),
            ),
        ),
        (
            "acquisitions",
            Json::Arr(visible_acqs.iter().map(|e| e.to_json()).collect()),
        ),
        ("timeline_index", Json::Num(sess.cursor as f64)),
        ("timeline_len", Json::Num(sess.timeline.len() as f64)),
        ("last_action_label", Json::Str(entry.action_label.clone())),
        ("timeline", Json::Arr(timeline_meta)),
    ])
}

fn now_seed() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(2026)
}

struct HttpRequest {
    method: String,
    path: String,
    range: Option<String>,
    body: String,
}

fn read_http_request(stream: &mut TcpStream) -> Result<HttpRequest, String> {
    let mut buf = Vec::with_capacity(4096);
    let mut chunk = [0u8; 4096];
    let header_end;

    loop {
        let n = stream.read(&mut chunk).map_err(|e| e.to_string())?;
        if n == 0 {
            return Err("EOF".into());
        }
        buf.extend_from_slice(&chunk[..n]);
        if let Some(pos) = find_subslice(&buf, b"\r\n\r\n") {
            header_end = pos + 4;
            break;
        }
        if buf.len() > 1024 * 1024 {
            return Err("Headers too large".into());
        }
    }

    let header_str = std::str::from_utf8(&buf[..header_end]).map_err(|e| e.to_string())?;
    let mut lines = header_str.lines();
    let req_line = lines.next().ok_or("Empty request")?;
    let mut parts = req_line.split_whitespace();
    let method = parts.next().ok_or("Missing method")?.to_string();
    let path = parts.next().ok_or("Missing path")?.to_string();

    let mut content_length = 0usize;
    let mut range: Option<String> = None;
    for line in lines {
        if let Some((k, v)) = line.split_once(':') {
            if k.trim().eq_ignore_ascii_case("content-length") {
                content_length = v.trim().parse().unwrap_or(0);
            } else if k.trim().eq_ignore_ascii_case("range") {
                range = Some(v.trim().to_string());
            }
        }
    }

    while buf.len() < header_end + content_length {
        let n = stream.read(&mut chunk).map_err(|e| e.to_string())?;
        if n == 0 {
            break;
        }
        buf.extend_from_slice(&chunk[..n]);
    }

    let body_end = (header_end + content_length).min(buf.len());
    let body = String::from_utf8_lossy(&buf[header_end..body_end]).to_string();

    Ok(HttpRequest { method, path, range, body })
}

fn parse_byte_range(header: &str, total_len: usize) -> Option<(usize, usize)> {
    if total_len == 0 {
        return None;
    }
    let spec = header.strip_prefix("bytes=")?;
    let first = spec.split(',').next()?.trim();
    let (start_s, end_s) = first.split_once('-')?;
    if start_s.is_empty() {
        let suffix: usize = end_s.parse().ok()?;
        if suffix == 0 {
            return None;
        }
        let start = total_len.saturating_sub(suffix);
        return Some((start, total_len - 1));
    }
    let start: usize = start_s.parse().ok()?;
    if start >= total_len {
        return None;
    }
    let end = if end_s.is_empty() {
        total_len - 1
    } else {
        end_s.parse::<usize>().ok()?.min(total_len - 1)
    };
    if start > end {
        return None;
    }
    Some((start, end))
}

fn find_subslice(haystack: &[u8], needle: &[u8]) -> Option<usize> {
    haystack.windows(needle.len()).position(|w| w == needle)
}

fn write_json(stream: &mut TcpStream, status: u16, json: &Json) {
    let body = json.to_string();
    write_response(stream, status, "application/json", body.as_bytes());
}

fn write_error(stream: &mut TcpStream, status: u16, msg: &str) {
    let body = Json::obj(vec![("error", Json::Str(msg.to_string()))]).to_string();
    write_response(stream, status, "application/json", body.as_bytes());
}

fn write_response(stream: &mut TcpStream, status: u16, content_type: &str, body: &[u8]) {
    let status_text = match status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        404 => "Not Found",
        _ => "Internal Server Error",
    };
    let header = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nAccess-Control-Allow-Origin: *\r\nAccess-Control-Allow-Private-Network: true\r\nAccess-Control-Allow-Methods: GET, POST, OPTIONS\r\nAccess-Control-Allow-Headers: Content-Type\r\nConnection: close\r\n\r\n",
        status,
        status_text,
        content_type,
        body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    let _ = stream.write_all(body);
    let _ = stream.flush();
}

fn write_static_response(stream: &mut TcpStream, status: u16, content_type: &str, body: &[u8], is_head: bool) {
    let status_text = match status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        404 => "Not Found",
        _ => "Internal Server Error",
    };
    let header = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nAccept-Ranges: bytes\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n",
        status,
        status_text,
        content_type,
        body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    if !is_head {
        let _ = stream.write_all(body);
    }
    let _ = stream.flush();
}

fn write_partial_response(stream: &mut TcpStream, content_type: &str, body: &[u8], start: usize, end: usize, is_head: bool) {
    let slice = &body[start..=end];
    let header = format!(
        "HTTP/1.1 206 Partial Content\r\nContent-Type: {}\r\nContent-Length: {}\r\nContent-Range: bytes {}-{}/{}\r\nAccept-Ranges: bytes\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n",
        content_type,
        slice.len(),
        start,
        end,
        body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    if !is_head {
        let _ = stream.write_all(slice);
    }
    let _ = stream.flush();
}

fn content_type_for(path: &PathBuf) -> &'static str {
    match path.extension().and_then(|s| s.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "js" | "mjs" => "application/javascript; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "webp" => "image/webp",
        "mp4" => "video/mp4",
        "webm" => "video/webm",
        "pdf" => "application/pdf",
        "json" => "application/json",
        _ => "application/octet-stream",
    }
}
