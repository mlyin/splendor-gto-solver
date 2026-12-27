use crate::data::{card_by_id, city_by_id, noble_by_id};
use crate::rules::compute_payment;
use crate::state::{GameState, PlayerState};
use crate::types::{
    Action, Color, OrientPower, TradingPost, NUM_COLORS, NUM_PLAYERS, STANDARD_WIN_POINTS,
    TOTAL_BOARD_SLOTS,
};

pub const FEATURE_DIM: usize = 224;

/// Encode a GameState into a seat-rotated 224-float feature vector (perspective of `state.current_player`).
/// Consumed identically by the PyTorch training pipeline and the Rust neural network bridge.
pub fn encode_features(state: &GameState) -> [f32; FEATURE_DIM] {
    let mut f = [0.0f32; FEATURE_DIM];
    let cp = state.current_player;
    let mut idx = 0usize;

    // 1. Global features (16)
    f[idx] = state.expansions.cities as u8 as f32;
    f[idx + 1] = state.expansions.trading_posts as u8 as f32;
    f[idx + 2] = state.expansions.orient as u8 as f32;
    f[idx + 3] = state.expansions.strongholds as u8 as f32;
    idx += 4;
    for c in 0..NUM_COLORS {
        f[idx + c] = state.bank_gems[c] as f32 / 7.0;
    }
    idx += 5;
    f[idx] = state.bank_gold as f32 / 5.0;
    f[idx + 1] = (state.round as f32 / 30.0).min(2.0);
    f[idx + 2] = state.final_round as u8 as f32;
    f[idx + 3] = cp as f32 / 3.0;
    f[idx + 4] = state.decks[0].len() as f32 / 40.0;
    f[idx + 5] = state.decks[1].len() as f32 / 30.0;
    f[idx + 6] = state.decks[2].len() as f32 / 20.0;
    idx += 7; // total 16

    // 2. Per-player features rotated so relative seat 0 = current_player (4 * 24 = 96)
    for rel in 0..NUM_PLAYERS {
        let p = (cp + rel) % NUM_PLAYERS;
        let pl = &state.players[p];
        for c in 0..NUM_COLORS {
            f[idx + c] = pl.gems[c] as f32 / 7.0;
        }
        idx += 5;
        f[idx] = pl.gold as f32 / 5.0;
        idx += 1;
        for c in 0..NUM_COLORS {
            f[idx + c] = (pl.bonuses[c] as f32 / 6.0).min(2.0);
        }
        idx += 5;
        f[idx] = (pl.total_points() as f32 / 15.0).min(2.0);
        f[idx + 1] = (pl.card_count() as f32 / 15.0).min(2.0);
        f[idx + 2] = pl.double_gold_cards as f32 / 3.0;
        f[idx + 3] = pl.reserved.len() as f32 / 3.0;

        let mut best_res_pts = 0u8;
        let mut min_res_def = 12u8;
        for rc in &pl.reserved {
            if rc.is_public || rel == 0 {
                let card = card_by_id(rc.card_id);
                best_res_pts = best_res_pts.max(card.points);
                let def = card_token_deficit(pl, card, state.expansions.trading_posts);
                min_res_def = min_res_def.min(def);
            }
        }
        f[idx + 4] = best_res_pts as f32 / 5.0;
        f[idx + 5] = if pl.reserved.is_empty() {
            1.0
        } else {
            (min_res_def as f32 / 10.0).min(1.5)
        };
        idx += 6;
        for tp in 0..5 {
            f[idx + tp] = ((pl.trading_posts_mask >> tp) & 1) as f32;
        }
        idx += 5;
        f[idx] = pl.strongholds_in_supply as f32 / 3.0;
        f[idx + 1] = pl.claimed_city.is_some() as u8 as f32;
        idx += 2;
    } // total 16 + 96 = 112

    // 3. Board slots (18 * 4 = 72)
    let active_pl = &state.players[cp];
    let is_base = state.expansions.mask() == 0;
    for slot in 0..TOTAL_BOARD_SLOTS {
        if let Some(cid) = state.board[slot].card_id {
            let card = card_by_id(cid);
            f[idx] = 1.0;
            f[idx + 1] = card.points as f32 / 5.0;
            f[idx + 2] = (card_token_deficit(active_pl, card, state.expansions.trading_posts) as f32
                / 10.0)
                .min(1.5);
            f[idx + 3] = if is_base {
                // In Base Splendor (no strongholds), encode card bonus color (0.2..1.0) so ResNet sees engine colors!
                card.bonus_color
                    .map(|bc| (bc as usize + 1) as f32 / 5.0)
                    .unwrap_or(0.0)
            } else {
                match state.board[slot].stronghold_owner {
                    Some(o) if o as usize == cp => state.board[slot].stronghold_count as f32 / 3.0,
                    Some(_) => -(state.board[slot].stronghold_count as f32 / 3.0),
                    None => 0.0,
                }
            };
        }
        idx += 4;
    } // total 112 + 72 = 184

    // 4. Nobles (5 * 2 = 10)
    for i in 0..5 {
        if let Some(&nid) = state.nobles.get(i) {
            let n = noble_by_id(nid);
            let mut dist = 0u8;
            for c in 0..NUM_COLORS {
                dist += n.req[c].saturating_sub(active_pl.bonuses[c]);
            }
            f[idx] = 1.0;
            f[idx + 1] = (dist as f32 / 10.0).min(1.5);
        }
        idx += 2;
    } // total 194

    // 5. Cities (3 * 8 = 24) — in Base Splendor (no Cities), repurpose these 24 channels for rich
    //    color-demand, Noble-demand, active gem-need, opponent threat, and game-phase features!
    if is_base {
        let mut board_dem = [0.0f32; NUM_COLORS];
        let mut noble_dem = [0.0f32; NUM_COLORS];
        let mut my_need = [0.0f32; NUM_COLORS];
        let mut opp_threat = [0.0f32; NUM_COLORS];

        for &nid in &state.nobles {
            let n = noble_by_id(nid);
            for c in 0..NUM_COLORS {
                if n.req[c] > 0 {
                    noble_dem[c] += 0.25;
                }
            }
        }
        for slot in 0..TOTAL_BOARD_SLOTS {
            if let Some(cid) = state.board[slot].card_id {
                let card = card_by_id(cid);
                let tw = match card.tier { 0 => 1.45f32, 1 => 1.05, _ => 0.45 };
                for c in 0..NUM_COLORS {
                    board_dem[c] += (card.cost[c] as f32) * tw;
                }
                let my_def = card_token_deficit(active_pl, card, false);
                if my_def > 0 && my_def <= 4 {
                    let w = (1.0 + card.points as f32 * 0.6) / (my_def as f32);
                    for c in 0..NUM_COLORS {
                        let nd = card.cost[c].saturating_sub(active_pl.bonuses[c] + active_pl.gems[c]);
                        if nd > 0 {
                            my_need[c] += w * (nd as f32).min(2.0);
                        }
                    }
                }
                for opp in 0..NUM_PLAYERS {
                    if opp == cp {
                        continue;
                    }
                    let opl = &state.players[opp];
                    let odef = card_token_deficit(opl, card, false);
                    if odef <= 2 && card.points >= 1 {
                        let tw_opp = (1.0 + card.points as f32) / (1.0 + odef as f32);
                        for c in 0..NUM_COLORS {
                            let nd = card.cost[c].saturating_sub(opl.bonuses[c] + opl.gems[c]);
                            if nd > 0 && tw_opp > opp_threat[c] {
                                opp_threat[c] = tw_opp;
                            }
                        }
                    }
                }
            }
        }
        for rc in &active_pl.reserved {
            let card = card_by_id(rc.card_id);
            let def = card_token_deficit(active_pl, card, false);
            if def > 0 && def <= 6 {
                let w = (1.2 + card.points as f32 * 0.4) / (def as f32);
                for c in 0..NUM_COLORS {
                    let nd = card.cost[c].saturating_sub(active_pl.bonuses[c] + active_pl.gems[c]);
                    if nd > 0 {
                        my_need[c] += w * (nd as f32).min(2.0);
                    }
                }
            }
        }
        let b_sum = board_dem.iter().sum::<f32>().max(1.0);
        for c in 0..NUM_COLORS {
            f[idx + c] = board_dem[c] / b_sum;
            f[idx + 5 + c] = noble_dem[c].min(1.5);
            f[idx + 10 + c] = (my_need[c] / 12.0).min(1.5);
            f[idx + 15 + c] = (opp_threat[c] / 6.0).min(1.5);
        }
        let max_vp = state.players.iter().map(|pl| pl.total_points()).max().unwrap_or(0);
        let min_bank = state.bank_gems.iter().copied().min().unwrap_or(0);
        f[idx + 20] = if state.round == 1 { 1.0 } else { 0.0 };
        f[idx + 21] = (state.round as f32 / 12.0).min(1.0);
        f[idx + 22] = (max_vp as f32 / 15.0).min(1.5);
        f[idx + 23] = min_bank as f32 / 7.0;
        idx += 24;
    } else {
        for i in 0..3 {
            if let Some(&cid) = state.cities.get(i) {
                let city = city_by_id(cid);
                f[idx] = 1.0;
                f[idx + 1] = city.points_req as f32 / 17.0;
                for c in 0..NUM_COLORS {
                    f[idx + 2 + c] = city.req[c] as f32 / 6.0;
                }
                f[idx + 7] = city.any_same_color as f32 / 6.0;
            }
            idx += 8;
        }
    } // total 218

    // 6. Relative race metrics (6) — mask opponents' private blind reserves so encode_features is 100% observer-safe!
    let mut pub_state = state.clone();
    for p in 0..NUM_PLAYERS {
        if p != cp {
            pub_state.players[p].reserved.retain(|rc| rc.is_public);
        }
    }
    let raw_scores = raw_player_scores(&pub_state);
    let max_score = raw_scores
        .iter()
        .copied()
        .fold(f64::NEG_INFINITY, f64::max);
    let my_score = raw_scores[cp];
    f[idx] = ((my_score - max_score) / 20.0) as f32;
    f[idx + 1] = (active_pl.total_tokens() as f32) / 10.0;
    for rel in 0..NUM_PLAYERS {
        let p = (cp + rel) % NUM_PLAYERS;
        f[idx + 2 + rel] = (raw_scores[p] / 40.0).clamp(-1.0, 2.0) as f32;
    }

    f
}

/// How many additional gem tokens `pl` still needs to afford `card` (0 = affordable now).
pub fn card_token_deficit(pl: &PlayerState, card: &crate::types::Card, tp_enabled: bool) -> u8 {
    if let OrientPower::DiscardBonuses(col) = card.power {
        return 2u8.saturating_sub(pl.bonuses[col as usize]) * 3;
    }
    let mut shortfall = 0u8;
    for c in 0..NUM_COLORS {
        let after_bonus = card.cost[c].saturating_sub(pl.bonuses[c]);
        shortfall += after_bonus.saturating_sub(pl.gems[c]);
    }
    let gold_mult = if tp_enabled && pl.has_tp(TradingPost::GoldWorthTwo) {
        2
    } else {
        1
    };
    let wild_power = pl.gold.saturating_mul(gold_mult) + pl.double_gold_cards.saturating_mul(2);
    shortfall.saturating_sub(wild_power)
}

/// Computes raw strategic strength scores for all 4 players in `state`.
pub fn raw_player_scores(state: &GameState) -> [f64; NUM_PLAYERS] {
    let mut scores = [0.0f64; NUM_PLAYERS];
    let is_base = state.expansions.mask() == 0;
    let game_progress = (state.round as f64 / 22.0).clamp(0.0, 1.0);
    let max_pts = state
        .players
        .iter()
        .map(|p| p.total_points())
        .max()
        .unwrap_or(0);
    let late_endgame_tiebreak = !state.expansions.cities && max_pts >= 13;
    let min_leader_cards = if late_endgame_tiebreak {
        state
            .players
            .iter()
            .filter(|pl| pl.total_points() == max_pts)
            .map(|pl| pl.card_count())
            .min()
            .unwrap_or(0)
    } else {
        0
    };

    // Precompute gem color demand across Nobles, Cities, and Tier 1/2/3 cards on board
    let mut color_demand = [1.0f64; NUM_COLORS];
    for &nid in &state.nobles {
        let n = noble_by_id(nid);
        for c in 0..NUM_COLORS {
            if n.req[c] > 0 {
                color_demand[c] += 0.35;
            }
        }
    }
    for &cid in &state.cities {
        let city = city_by_id(cid);
        for c in 0..NUM_COLORS {
            if city.req[c] > 0 {
                color_demand[c] += 0.45;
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
        // Gentle board-demand multiplier in [0.78, 1.24]: strongly distinguishes Turn-1 colors
        // without ever inflating gem holdings past permanent bonus card value!
        gem_color_mult[c] = (raw_cost_demand[c] / avg_cost_d).clamp(0.78, 1.24);
    }

    for p in 0..NUM_PLAYERS {
        let pl = &state.players[p];
        let pts = pl.total_points() as f64;
        let mut s = 0.0;

        // 1. Prestige Points (strictly dominates temporary gems so buying VP cards is ALWAYS strongly rewarded!)
        if state.expansions.cities {
            if pl.claimed_city.is_some() {
                s += 55.0 + pts * 4.5;
            } else {
                // Distance to closest available City
                let mut best_city_val = 0.0f64;
                for &cid in &state.cities {
                    let city = city_by_id(cid);
                    let pts_gap = city.points_req.saturating_sub(pl.total_points()) as f64;
                    let mut bonus_gap = 0.0f64;
                    for c in 0..NUM_COLORS {
                        bonus_gap += city.req[c].saturating_sub(pl.bonuses[c]) as f64;
                    }
                    if city.any_same_color > 0 {
                        let best_other = (0..NUM_COLORS)
                            .filter(|&c| city.req[c] == 0)
                            .map(|c| pl.bonuses[c])
                            .max()
                            .unwrap_or(0);
                        bonus_gap += city.any_same_color.saturating_sub(best_other) as f64;
                    }
                    let dist = pts_gap * 1.4 + bonus_gap * 2.2;
                    let val = (34.0 - dist).max(0.0);
                    if val > best_city_val {
                        best_city_val = val;
                    }
                }
                s += pts * 3.6 + best_city_val * 1.1;
            }
        } else {
            // Standard 15-pt race: every VP is worth 4.4+, with steep endgame urgency
            let target = STANDARD_WIN_POINTS as f64;
            s += pts * 4.4;
            if pts >= target {
                s += 42.0 + (pts - target) * 5.0;
            } else if pts >= 10.0 {
                s += (pts - 9.0) * (pts - 9.0) * 0.9;
            }
        }

        // 2. Permanent Engine Bonuses (strictly more valuable than temporary gems early/mid;
        //    zeroed in >=13 VP endgame race so tie-break discipline beats bloated engines!)
        if !late_endgame_tiebreak {
            let engine_weight = 2.65 - 0.85 * game_progress;
            for c in 0..NUM_COLORS {
                let b = pl.bonuses[c] as f64;
                let eff_b = if b <= 5.0 { b } else { 5.0 + (b - 5.0) * 0.45 };
                s += eff_b * engine_weight * (0.85 + 0.12 * color_demand[c].min(3.0));
            }
        }

        // 3. Color-Aware Token Liquidity (strictly below permanent bonuses so buying ALWAYS dominates hoarding!)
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
        let gold_val = if state.expansions.trading_posts && pl.has_tp(TradingPost::GoldWorthTwo) {
            1.15
        } else {
            0.46
        };
        s += eff_gems + (pl.gold as f64) * gold_val + (pl.double_gold_cards as f64) * 1.35;

        // 4. Modest readiness bonus for near-affordable cards (strictly bounded so buying ALWAYS beats holding!)
        let mut best_ready = 0.0f64;
        for slot in 0..TOTAL_BOARD_SLOTS {
            if let Some(cid) = state.board[slot].card_id {
                if let Some(o) = state.board[slot].stronghold_owner {
                    if o as usize != p {
                        continue;
                    }
                }
                let card = card_by_id(cid);
                let def = card_token_deficit(pl, card, state.expansions.trading_posts);
                if def == 0 {
                    let v = (card.points as f64) * 0.35 + 0.25;
                    if v > best_ready {
                        best_ready = v;
                    }
                } else if def == 1 && pl.card_count() <= 3 {
                    // Opening-only tie-breaker: rewards Turn 1 gem takes that bring a Tier-1 card 1 gem from purchase
                    let v = (card.points as f64) * 0.12 + 0.10;
                    if v > best_ready {
                        best_ready = v;
                    }
                }
            }
        }
        s += best_ready;

        // Reserved cards: valuable when close to purchase, mild tempo drag when far out of reach (def >= 6),
        // plus bank-shortage penalty in Base Splendor when the bank literally cannot supply missing gems!
        for rc in &pl.reserved {
            let card = card_by_id(rc.card_id);
            let def = card_token_deficit(pl, card, state.expansions.trading_posts);
            if def <= 3 {
                s += (card.points as f64) * 0.30 / (1.0 + 0.5 * def as f64);
            } else if def >= 6 {
                s -= 0.30;
            }
            if is_base {
                let mut bank_shortage = 0u8;
                for c in 0..NUM_COLORS {
                    let need = card.cost[c].saturating_sub(pl.bonuses[c] + pl.gems[c]);
                    bank_shortage += need.saturating_sub(state.bank_gems[c]);
                }
                let shortage = bank_shortage.saturating_sub(pl.gold);
                if shortage > 0 {
                    s -= 0.24 * (shortage.min(3) as f64);
                }
            }
        }

        // Bank color-scarcity leverage (Base Splendor): holding gems of depleted bank colors (<= 2 left)
        // that feed near-affordable visible cards (def <= 2) creates real scarcity control.
        if is_base {
            let mut scarcity_bonus = 0.0f64;
            for c in 0..NUM_COLORS {
                if pl.gems[c] > 0 && state.bank_gems[c] <= 2 {
                    let mut best_card_w = 0.0f64;
                    for slot in 0..TOTAL_BOARD_SLOTS {
                        if let Some(cid) = state.board[slot].card_id {
                            let card = card_by_id(cid);
                            if card.cost[c] > pl.bonuses[c]
                                && card_token_deficit(pl, card, false) <= 2
                            {
                                let w = 0.04 * (1.0 + card.points as f64);
                                if w > best_card_w {
                                    best_card_w = w;
                                }
                            }
                        }
                    }
                    scarcity_bonus += ((3 - state.bank_gems[c]) as f64) * best_card_w;
                }
            }
            s += scarcity_bonus.min(0.65);
        }

        // 5. Noble Proximity (when Cities is OFF)
        if !state.expansions.cities {
            let mut best_noble = 0.0f64;
            for &nid in state.nobles.iter().chain(pl.reserved_nobles.iter()) {
                let n = noble_by_id(nid);
                let mut dist = 0u8;
                for c in 0..NUM_COLORS {
                    dist += n.req[c].saturating_sub(pl.bonuses[c]);
                }
                let reserved_mult = if pl.reserved_nobles.contains(&nid) { 1.35 } else { 1.0 };
                if dist <= 3 {
                    let nv = (4.0 - dist as f64) * 1.35 * reserved_mult;
                    if nv > best_noble {
                        best_noble = nv;
                    }
                }
            }
            s += best_noble;
        }

        // 6. Trading Posts Power & Proximity
        if state.expansions.trading_posts {
            if pl.has_tp(TradingPost::ExtraGemOnBuy) {
                s += 4.2 * (1.2 - 0.5 * game_progress);
            }
            if pl.has_tp(TradingPost::ExtraGemOnTake2) {
                s += 3.5 * (1.2 - 0.5 * game_progress);
            }
            if pl.has_tp(TradingPost::GoldWorthTwo) {
                s += 3.0 + (pl.gold as f64) * 0.7;
            }
            if !pl.has_tp(TradingPost::PointsPerCoat) && pl.bonuses[Color::Black as usize] == 2 {
                s += 1.2;
            }
            if !pl.has_tp(TradingPost::FivePoints) && pl.bonuses[Color::Green as usize] >= 3 {
                s += (pl.bonuses[Color::Green as usize] - 2) as f64 * 1.5;
            }
        }

        // 7. Strongholds Control & Conquest Threat
        if state.expansions.strongholds {
            for slot in 0..TOTAL_BOARD_SLOTS {
                if state.board[slot].stronghold_owner == Some(p as u8) {
                    if let Some(cid) = state.board[slot].card_id {
                        let card = card_by_id(cid);
                        let cnt = state.board[slot].stronghold_count;
                        let def = card_token_deficit(pl, card, state.expansions.trading_posts);
                        if cnt == 3 {
                            s += if def <= 2 { 4.5 + card.points as f64 * 0.9 } else { 2.0 };
                        } else if cnt == 2 {
                            s += 1.8 + card.points as f64 * 0.4;
                        } else {
                            s += 0.6 + card.points as f64 * 0.2;
                        }
                    }
                }
            }
        }

        // 8. Tie-breaker bonus + Tempo bonus
        if late_endgame_tiebreak {
            s -= (pl.card_count() as f64) * 0.24;
            if pl.total_points() == max_pts {
                let excess = pl.card_count().saturating_sub(min_leader_cards) as f64;
                s -= excess * 0.50;
            }
        } else if pts >= 10.0 {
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

    scores
}

/// Heuristic 4-player win probability vector summing to 1.0.
pub fn evaluate_heuristic_4p(state: &GameState) -> [f64; NUM_PLAYERS] {
    if state.is_terminal() {
        return state.terminal_payoffs();
    }
    let scores = raw_player_scores(state);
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

pub fn softmax_4(scores: &[f64; NUM_PLAYERS], temp: f64) -> [f64; NUM_PLAYERS] {
    let max_s = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let mut exps = [0.0f64; NUM_PLAYERS];
    let mut sum = 0.0;
    for i in 0..NUM_PLAYERS {
        let e = ((scores[i] - max_s) / temp).exp();
        exps[i] = e;
        sum += e;
    }
    if sum <= 0.0 {
        return [0.25; NUM_PLAYERS];
    }
    for i in 0..NUM_PLAYERS {
        exps[i] /= sum;
    }
    exps
}

/// Fast domain-tuned policy priors over `actions` (sums to 1.0).
/// Used as PUCT priors in IS-MCTS and for move ordering in Exact Endgame Search.
pub fn heuristic_action_priors(state: &GameState, actions: &[Action]) -> Vec<f64> {
    if actions.is_empty() {
        return Vec::new();
    }
    if actions.len() == 1 {
        return vec![1.0];
    }

    let p_idx = state.current_player;
    let pl = &state.players[p_idx];
    let is_base = state.expansions.mask() == 0;
    let table_max_pts = state
        .players
        .iter()
        .map(|p| p.total_points())
        .max()
        .unwrap_or(0);
    let mut logits = Vec::with_capacity(actions.len());

    // Precompute colors whose +1 bonus immediately completes a Noble for each seat (when table_max_pts >= 10)
    let mut noble_complete_mask = [0u8; NUM_PLAYERS];
    if !state.expansions.cities && table_max_pts >= 10 {
        for seat in 0..NUM_PLAYERS {
            let spl = &state.players[seat];
            for &nid in state.nobles.iter().chain(spl.reserved_nobles.iter()) {
                let n = noble_by_id(nid);
                let mut missing_total = 0u8;
                let mut missing_col = 0usize;
                for c in 0..NUM_COLORS {
                    let gap = n.req[c].saturating_sub(spl.bonuses[c]);
                    if gap > 0 {
                        missing_total += gap;
                        missing_col = c;
                    }
                }
                if missing_total == 1 {
                    noble_complete_mask[seat] |= 1 << missing_col;
                }
            }
        }
    }

    // Helper for Base Splendor opponent bank-choking denial bonus on TakeDistinct / TakeTwo
    let bank_choke_bonus = |mask: u8, take_two_col: Option<usize>| -> f64 {
        if !is_base {
            return 0.0;
        }
        let mut best_choke = 0.0f64;
        for c in 0..NUM_COLORS {
            let taken = match take_two_col {
                Some(tc) => {
                    if tc == c { 2u8 } else { 0u8 }
                }
                None => {
                    if (mask & (1 << c)) != 0 { 1u8 } else { 0u8 }
                }
            };
            if taken == 0 {
                continue;
            }
            let last = state.bank_gems[c] == 1;
            let dbl = state.bank_gems[c] >= 4 && state.bank_gems[c].saturating_sub(taken) < 4;
            if !last && !dbl {
                continue;
            }
            let target_def = if last { 1u8 } else { 2u8 };
            let base_w = if last { 0.65 } else { 0.35 };

            for opp in 0..NUM_PLAYERS {
                if opp == p_idx {
                    continue;
                }
                let opl = &state.players[opp];
                let dist = ((opp + NUM_PLAYERS - p_idx + 3) % NUM_PLAYERS) as f64;
                let dist_denom = 1.0 + 0.25 * dist;
                for slot in 0..TOTAL_BOARD_SLOTS {
                    if let Some(cid) = state.board[slot].card_id {
                        let card = card_by_id(cid);
                        if card.points < 2 {
                            continue;
                        }
                        if card_token_deficit(opl, card, false) != target_def {
                            continue;
                        }
                        let need_c = card.cost[c].saturating_sub(opl.bonuses[c] + opl.gems[c]);
                        if need_c < target_def {
                            continue;
                        }
                        let mut raw_need = 0u8;
                        for k in 0..NUM_COLORS {
                            raw_need += card.cost[k].saturating_sub(opl.bonuses[k] + opl.gems[k]);
                        }
                        if raw_need == need_c {
                            let win_mult = if opl.total_points() + card.points >= STANDARD_WIN_POINTS {
                                2.0
                            } else {
                                1.0
                            };
                            let w = (base_w * win_mult) / dist_denom;
                            if w > best_choke {
                                best_choke = w;
                            }
                        }
                    }
                }
            }
        }
        best_choke
    };

    // Compute colors needed by affordable/near-affordable target cards for current player
    let mut wanted_gems = [0.15f64; NUM_COLORS];
    let mut wanted_bonuses = [0.15f64; NUM_COLORS];
    for rc in &pl.reserved {
        let card = card_by_id(rc.card_id);
        for c in 0..NUM_COLORS {
            let need = card.cost[c].saturating_sub(pl.bonuses[c] + pl.gems[c]);
            wanted_gems[c] += (need as f64) * (1.2 + card.points as f64 * 0.35);
        }
    }
    for slot in 0..TOTAL_BOARD_SLOTS {
        if let Some(cid) = state.board[slot].card_id {
            if let Some(o) = state.board[slot].stronghold_owner {
                if o as usize != p_idx {
                    continue;
                }
            }
            let card = card_by_id(cid);
            let def = card_token_deficit(pl, card, state.expansions.trading_posts);
            if def > 0 && def <= 4 {
                let w = (1.0 + card.points as f64 * 0.65) / (def as f64);
                for c in 0..NUM_COLORS {
                    let need = card.cost[c].saturating_sub(pl.bonuses[c] + pl.gems[c]);
                    if need > 0 {
                        wanted_gems[c] += w * (need as f64).min(2.0);
                    }
                }
            }
        }
    }
    for &nid in state.nobles.iter().chain(pl.reserved_nobles.iter()) {
        let n = noble_by_id(nid);
        for c in 0..NUM_COLORS {
            if pl.bonuses[c] < n.req[c] {
                wanted_bonuses[c] += 1.4 / ((n.req[c] - pl.bonuses[c]) as f64);
            }
        }
    }
    for &cid in &state.cities {
        let city = city_by_id(cid);
        for c in 0..NUM_COLORS {
            if pl.bonuses[c] < city.req[c] {
                wanted_bonuses[c] += 1.7 / ((city.req[c] - pl.bonuses[c]) as f64);
            }
        }
    }
    if state.expansions.trading_posts {
        if !pl.has_tp(TradingPost::ExtraGemOnTake2) && pl.bonuses[0] < 2 {
            wanted_bonuses[0] += 1.5;
        }
        if !pl.has_tp(TradingPost::ExtraGemOnBuy) && pl.bonuses[3] < 3 {
            wanted_bonuses[3] += 1.2;
        }
        if !pl.has_tp(TradingPost::PointsPerCoat) && pl.bonuses[4] < 3 {
            wanted_bonuses[4] += 1.1;
        }
    }

    for &act in actions {
        let score = match act {
            Action::BuyVisible { slot, double_golds } => {
                let cid = state.board[slot as usize].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                let mut v = 3.4 + (card.points as f64) * 1.55 + (card.bonus_count as f64) * 0.9;
                if let Some(col) = card.bonus_color {
                    v += wanted_bonuses[col as usize] * 0.55;
                }
                match card.power {
                    OrientPower::Cascade2 => v += 3.2,
                    OrientPower::SatchelCascade1 => v += 2.6,
                    OrientPower::DoubleBonus => v += 2.1,
                    OrientPower::ReserveNoble => v += 1.4,
                    OrientPower::DoubleGold => v += 1.3,
                    OrientPower::Satchel => v += 1.4,
                    OrientPower::DiscardBonuses(_) => v += 2.0,
                    OrientPower::None => {}
                }
                if pl.total_points() + card.points >= STANDARD_WIN_POINTS && !state.expansions.cities
                {
                    v += 5.0;
                }
                if !state.expansions.cities && table_max_pts >= 10 {
                    if let Some(col) = card.bonus_color {
                        if (noble_complete_mask[p_idx] & (1 << (col as u8))) != 0 {
                            v += 3.0;
                            if pl.total_points() + card.points < STANDARD_WIN_POINTS
                                && pl.total_points() + card.points + 3 >= STANDARD_WIN_POINTS
                            {
                                v += 5.0;
                            }
                        }
                    }
                }
                if let Some(plan) = compute_payment(state, p_idx, card, double_golds) {
                    v -= (plan.gold_spent as f64) * 0.18 + (plan.double_golds_spent as f64) * 0.3;
                }
                v
            }
            Action::BuyReserved { idx, double_golds } => {
                let cid = pl.reserved[idx as usize].card_id;
                let card = card_by_id(cid);
                let mut v = 3.7 + (card.points as f64) * 1.65 + (card.bonus_count as f64) * 0.9;
                if let Some(col) = card.bonus_color {
                    v += wanted_bonuses[col as usize] * 0.55;
                }
                if pl.total_points() + card.points >= STANDARD_WIN_POINTS && !state.expansions.cities
                {
                    v += 5.0;
                }
                if !state.expansions.cities && table_max_pts >= 10 {
                    if let Some(col) = card.bonus_color {
                        if (noble_complete_mask[p_idx] & (1 << (col as u8))) != 0 {
                            v += 3.0;
                            if pl.total_points() + card.points < STANDARD_WIN_POINTS
                                && pl.total_points() + card.points + 3 >= STANDARD_WIN_POINTS
                            {
                                v += 5.0;
                            }
                        }
                    }
                }
                if let Some(plan) = compute_payment(state, p_idx, card, double_golds) {
                    v -= (plan.gold_spent as f64) * 0.18 + (plan.double_golds_spent as f64) * 0.3;
                }
                v
            }
            Action::ConquestBuy { slot, .. } => {
                let cid = state.board[slot as usize].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                6.0 + (card.points as f64) * 1.5
            }
            Action::SkipConquest => 0.5,
            Action::TakeDistinct(mask) => {
                let cnt = mask.count_ones() as f64;
                let mut v = 1.1 + cnt * 0.5;
                for c in 0..NUM_COLORS {
                    if (mask & (1 << c)) != 0 {
                        v += wanted_gems[c].min(4.0) * 0.35;
                    }
                }
                if pl.total_tokens() + mask.count_ones() as u8 > 10 {
                    v -= 0.7;
                } else {
                    v += bank_choke_bonus(mask, None);
                }
                v
            }
            Action::TakeTwo(c) => {
                let ci = c as usize;
                let mut v = 1.6 + wanted_gems[ci].min(5.0) * 0.55;
                if state.expansions.trading_posts && pl.has_tp(TradingPost::ExtraGemOnTake2) {
                    v += 1.45;
                }
                if pl.total_tokens() + 2 > 10 {
                    v -= 0.7;
                } else {
                    v += bank_choke_bonus(0, Some(ci));
                }
                v
            }
            Action::ReserveVisible(slot) => {
                let cid = state.board[slot as usize].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                let mut v = 1.0 + (card.points as f64) * 0.55;
                if state.bank_gold > 0 {
                    v += if state.expansions.trading_posts && pl.has_tp(TradingPost::GoldWorthTwo) {
                        1.5
                    } else {
                        0.75
                    };
                }
                // Check if an opponent can buy this card soon (hate-draft / blocking!)
                let mut max_noble_snipe_block = 0.0f64;
                for opp in 0..NUM_PLAYERS {
                    if opp == p_idx {
                        continue;
                    }
                    let odef = card_token_deficit(
                        &state.players[opp],
                        card,
                        state.expansions.trading_posts,
                    );
                    if odef <= 1 && card.points >= 2 {
                        v += 1.1;
                    }
                    if !state.expansions.cities && table_max_pts >= 10 && odef == 0 {
                        if let Some(col) = card.bonus_color {
                            if (noble_complete_mask[opp] & (1 << (col as u8))) != 0
                                && state.players[opp].total_points() + card.points + 3
                                    >= STANDARD_WIN_POINTS
                            {
                                max_noble_snipe_block = 4.0;
                            }
                        }
                    }
                }
                v += max_noble_snipe_block;
                v
            }
            Action::ReserveDeck(d) => {
                let base = if state.bank_gold > 0 { 0.85 } else { 0.1 };
                base + (d % 3) as f64 * 0.15
            }
            Action::TakeBonusGem(c) => 1.5 + wanted_gems[c as usize].min(4.0) * 0.5,
            Action::SkipBonusGem => 0.1,
            Action::PairSatchel(c) => 1.5 + wanted_bonuses[c as usize] * 0.8,
            Action::CascadeTake(slot) => {
                let cid = state.board[slot as usize].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                let mut v = 2.0 + card.points as f64 * 1.4 + card.bonus_count as f64;
                if let Some(col) = card.bonus_color {
                    v += wanted_bonuses[col as usize] * 0.6;
                }
                v
            }
            Action::ReserveNoble(n_idx) => {
                if let Some(&nid) = state.nobles.get(n_idx as usize) {
                    let n = noble_by_id(nid);
                    let mut dist = 0u8;
                    for c in 0..NUM_COLORS {
                        dist += n.req[c].saturating_sub(pl.bonuses[c]);
                    }
                    4.0 - (dist as f64) * 0.4
                } else {
                    1.0
                }
            }
            Action::PlaceStronghold(slot) => {
                let s = slot as usize;
                let cid = state.board[s].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                let cur_cnt = if state.board[s].stronghold_owner == Some(p_idx as u8) {
                    state.board[s].stronghold_count
                } else {
                    0
                };
                let def = card_token_deficit(pl, card, state.expansions.trading_posts);
                let mut v = 1.2 + card.points as f64 * 0.55;
                if cur_cnt == 2 && def <= 2 {
                    v += 3.5; // Completing 3/3 Conquest!
                } else if cur_cnt == 1 {
                    v += 1.2;
                }
                v
            }
            Action::RemoveStronghold(slot) => {
                let s = slot as usize;
                let cid = state.board[s].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                let cnt = state.board[s].stronghold_count;
                1.5 + (cnt as f64) * 1.2 + (card.points as f64) * 0.45
            }
            Action::MoveStronghold { to, .. } => {
                let s = to as usize;
                let cid = state.board[s].card_id.unwrap_or(0);
                let card = card_by_id(cid);
                1.0 + card.points as f64 * 0.45
            }
            Action::DiscardToken(t) => {
                if t == 5 {
                    -2.5 // Almost never discard gold!
                } else {
                    1.5 - wanted_gems[t as usize].min(4.0) * 0.45
                }
            }
            Action::ClaimNoble(_) | Action::ClaimCity(_) => 2.0,
            Action::PassStronghold | Action::Pass => 0.1,
        };
        logits.push(score);
    }

    let max_l = logits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let temp = 1.65;
    let mut sum = 0.0;
    for l in &mut logits {
        *l = ((*l - max_l) / temp).exp();
        sum += *l;
    }
    if sum > 0.0 {
        for l in &mut logits {
            *l /= sum;
        }
    } else {
        let u = 1.0 / actions.len() as f64;
        for l in &mut logits {
            *l = u;
        }
    }
    logits
}
