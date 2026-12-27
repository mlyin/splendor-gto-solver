use crate::data::{card_by_id, city_by_id, noble_by_id, ALL_CARDS, ALL_CITIES, ALL_NOBLES};
use crate::json::Json;
use crate::rng::Rng;
use crate::types::{
    BoardSlot, ExpansionConfig, OrientPower, ReservedCard, TradingPost, TurnPhase,
    BASE_SLOTS_PER_TIER, MAX_RESERVED, MAX_SLOTS_PER_TIER, NUM_COLORS, NUM_DECKS, NUM_PLAYERS,
    NUM_TIERS, NUM_TRADING_POSTS, STRONGHOLDS_PER_PLAYER, TOTAL_BOARD_SLOTS,
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PlayerState {
    pub gems: [u8; NUM_COLORS],
    pub gold: u8,
    pub bonuses: [u8; NUM_COLORS],
    /// Purchased card IDs (for tie-breakers and Orient Discard-2-Bonuses cost resolution)
    pub purchased: Vec<u8>,
    /// Number of Orient DoubleGold voucher cards currently held (unspent, worth 2 wilds each)
    pub double_gold_cards: u8,
    /// Reserved development cards (up to 3)
    pub reserved: Vec<ReservedCard>,
    /// Claimed Noble tile IDs
    pub nobles: Vec<u8>,
    /// Orient-reserved Noble tile IDs (only this player can claim them)
    pub reserved_nobles: Vec<u8>,
    /// Claimed City tile ID (Cities expansion)
    pub claimed_city: Option<u8>,
    /// Trading Posts unlocked bitmask (bit i = TradingPost i unlocked)
    pub trading_posts_mask: u8,
    /// Strongholds remaining in personal supply (0..=3)
    pub strongholds_in_supply: u8,
    /// Base prestige points from cards + nobles (Trading Posts dynamic points added by `total_points()`)
    pub card_and_noble_points: u8,
}

impl Default for PlayerState {
    fn default() -> Self {
        Self {
            gems: [0; NUM_COLORS],
            gold: 0,
            bonuses: [0; NUM_COLORS],
            purchased: Vec::new(),
            double_gold_cards: 0,
            reserved: Vec::new(),
            nobles: Vec::new(),
            reserved_nobles: Vec::new(),
            claimed_city: None,
            trading_posts_mask: 0,
            strongholds_in_supply: STRONGHOLDS_PER_PLAYER,
            card_and_noble_points: 0,
        }
    }
}

impl PlayerState {
    #[inline]
    pub fn total_tokens(&self) -> u8 {
        self.gems.iter().sum::<u8>() + self.gold
    }

    #[inline]
    pub fn has_tp(&self, tp: TradingPost) -> bool {
        (self.trading_posts_mask & (1 << (tp as u8))) != 0
    }

    #[inline]
    pub fn coat_of_arms_count(&self) -> u8 {
        self.trading_posts_mask.count_ones() as u8
    }

    #[inline]
    pub fn total_points(&self) -> u8 {
        let mut pts = self.card_and_noble_points;
        if self.has_tp(TradingPost::FivePoints) {
            pts = pts.saturating_add(5);
        }
        if self.has_tp(TradingPost::PointsPerCoat) {
            pts = pts.saturating_add(self.coat_of_arms_count());
        }
        pts
    }

    #[inline]
    pub fn total_bonuses(&self) -> u8 {
        self.bonuses.iter().sum()
    }

    #[inline]
    pub fn card_count(&self) -> usize {
        self.purchased.len()
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GameState {
    pub expansions: ExpansionConfig,
    pub players: [PlayerState; NUM_PLAYERS],
    pub bank_gems: [u8; NUM_COLORS],
    pub bank_gold: u8,
    /// 18 board slots: tier * 6 + pos (pos 0..4 base, pos 4..6 orient)
    pub board: [BoardSlot; TOTAL_BOARD_SLOTS],
    /// Remaining decks: 0..3 Base T1..T3, 3..6 Orient O1..O3 (pop from back)
    pub decks: [Vec<u8>; NUM_DECKS],
    /// Face-up Nobles on the table (empty if Cities is active)
    pub nobles: Vec<u8>,
    /// Face-up Cities on the table (3 if Cities is active, else empty)
    pub cities: Vec<u8>,
    /// Active player index (0..4)
    pub current_player: usize,
    /// Round number (1-indexed; increments each time Seat 0 starts)
    pub round: u16,
    /// Total main turns taken across all players
    pub turn_number: u16,
    /// Current micro-phase of the active player's turn
    pub phase: TurnPhase,
    /// Bitmask of board slots waiting to be refilled at the end of purchase resolution
    pub pending_refill_mask: u32,
    /// True once a player reached >= 15 pts (or claimed a City)
    pub final_round: bool,
    /// Prevent infinite conquest loops in the same turn (track slots bought via conquest this turn)
    pub conquest_used_this_turn: bool,
    /// Trading posts unlocked BEFORE the current turn began (prevents using a power on the same turn it unlocks)
    pub tp_mask_at_turn_start: u8,
}

impl GameState {
    /// Create a fresh 4-player Splendor game with the chosen expansions and seed.
    pub fn new(expansions: ExpansionConfig, seed: u64) -> Self {
        let mut rng = Rng::from_seed(seed);
        let mut decks: [Vec<u8>; NUM_DECKS] = Default::default();

        // Populate Base decks (0..40, 40..70, 70..90)
        for id in 0..40u8 {
            decks[0].push(id);
        }
        for id in 40..70u8 {
            decks[1].push(id);
        }
        for id in 70..90u8 {
            decks[2].push(id);
        }
        if expansions.orient {
            for id in 90..100u8 {
                decks[3].push(id);
            }
            for id in 100..110u8 {
                decks[4].push(id);
            }
            for id in 110..120u8 {
                decks[5].push(id);
            }
        }
        for d in &mut decks {
            rng.shuffle(d);
        }

        let mut board = [BoardSlot::EMPTY; TOTAL_BOARD_SLOTS];
        for tier in 0..NUM_TIERS {
            for pos in 0..BASE_SLOTS_PER_TIER {
                let slot = tier * MAX_SLOTS_PER_TIER + pos;
                board[slot].card_id = decks[tier].pop();
            }
            if expansions.orient {
                for pos in BASE_SLOTS_PER_TIER..MAX_SLOTS_PER_TIER {
                    let slot = tier * MAX_SLOTS_PER_TIER + pos;
                    board[slot].card_id = decks[3 + tier].pop();
                }
            }
        }

        let mut nobles = Vec::new();
        let mut cities = Vec::new();
        if expansions.cities {
            // Pick 3 distinct double-sided tiles (0..7), randomly pick side A or B for each
            let mut tile_pairs: Vec<u8> = (0..7u8).collect();
            rng.shuffle(&mut tile_pairs);
            for &pair in tile_pairs.iter().take(3) {
                let side = rng.gen_range(2) as u8;
                cities.push(pair * 2 + side);
            }
        } else {
            // 4-player game uses 5 nobles
            let mut noble_ids: Vec<u8> = (0..ALL_NOBLES.len() as u8).collect();
            rng.shuffle(&mut noble_ids);
            nobles.extend_from_slice(&noble_ids[..5]);
        }

        let players: [PlayerState; NUM_PLAYERS] = Default::default();

        Self {
            expansions,
            players,
            bank_gems: [7; NUM_COLORS], // 4-player setup: 7 of each color
            bank_gold: 5,
            board,
            decks,
            nobles,
            cities,
            current_player: 0,
            round: 1,
            turn_number: 0,
            phase: TurnPhase::MainAction,
            pending_refill_mask: 0,
            final_round: false,
            conquest_used_this_turn: false,
            tp_mask_at_turn_start: 0,
        }
    }

    #[inline]
    pub fn is_terminal(&self) -> bool {
        self.phase == TurnPhase::GameOver
    }

    /// Returns 4-player terminal utility vector summing to 1.0 (1.0 for unique winner, 1/k for k-way tie).
    pub fn terminal_payoffs(&self) -> [f64; NUM_PLAYERS] {
        let mut eligible = [true; NUM_PLAYERS];
        if self.expansions.cities {
            let any_city = self.players.iter().any(|p| p.claimed_city.is_some());
            if any_city {
                for p in 0..NUM_PLAYERS {
                    eligible[p] = self.players[p].claimed_city.is_some();
                }
            }
        }

        let mut best_pts = 0u8;
        let mut best_cards = usize::MAX;
        for p in 0..NUM_PLAYERS {
            if !eligible[p] {
                continue;
            }
            let pts = self.players[p].total_points();
            let cards = self.players[p].card_count();
            if pts > best_pts || (pts == best_pts && cards < best_cards) {
                best_pts = pts;
                best_cards = cards;
            }
        }

        let mut winners = [false; NUM_PLAYERS];
        let mut count = 0usize;
        for p in 0..NUM_PLAYERS {
            if eligible[p]
                && self.players[p].total_points() == best_pts
                && self.players[p].card_count() == best_cards
            {
                winners[p] = true;
                count += 1;
            }
        }

        let mut payoffs = [0.0; NUM_PLAYERS];
        if count > 0 {
            let share = 1.0 / (count as f64);
            for p in 0..NUM_PLAYERS {
                if winners[p] {
                    payoffs[p] = share;
                }
            }
        } else {
            payoffs = [0.25; NUM_PLAYERS];
        }
        payoffs
    }

    /// Information-Set Determinization from `observer`'s point of view!
    /// Never leaks deck order or opponents' blind-reserved cards; resamples all hidden cards
    /// consistently across opponents' hidden reserved slots and deck stacks.
    pub fn determinize_for_player(&self, observer: usize, rng: &mut Rng) -> GameState {
        let mut det = self.clone();

        for d in 0..NUM_DECKS {
            let mut pool: Vec<u8> = det.decks[d].clone();
            let mut hidden_slots: Vec<(usize, usize)> = Vec::new();

            for p in 0..NUM_PLAYERS {
                if p == observer {
                    continue;
                }
                for (r_idx, rc) in det.players[p].reserved.iter().enumerate() {
                    if !rc.is_public && card_by_id(rc.card_id).deck_index() == d {
                        pool.push(rc.card_id);
                        hidden_slots.push((p, r_idx));
                    }
                }
            }

            // Sort hidden pool before deterministic shuffle so identical public states
            // with different unseen deck orders yield bit-identical determinizations.
            pool.sort_unstable();
            rng.shuffle(&mut pool);
            let deck_len = det.decks[d].len();
            det.decks[d].clear();
            det.decks[d].extend_from_slice(&pool[..deck_len]);

            for (k, (p, r_idx)) in hidden_slots.into_iter().enumerate() {
                det.players[p].reserved[r_idx].card_id = pool[deck_len + k];
            }
        }

        det
    }

    /// Fast 64-bit structural hash (used by Endgame Transposition Table and CFR Infoset Keys).
    /// When `observer` is Some(p), hashes only information visible to player `p` (true Information Set hash!).
    pub fn infoset_hash(&self, observer: Option<usize>) -> u64 {
        let mut h: u64 = 0xcbf29ce484222325;
        let mix = |h: &mut u64, v: u64| {
            *h ^= v;
            *h = h.wrapping_mul(0x100000001b3);
        };

        mix(&mut h, self.expansions.mask() as u64);
        mix(&mut h, self.current_player as u64);
        mix(&mut h, self.final_round as u64);
        mix(&mut h, self.bank_gold as u64);
        for &g in &self.bank_gems {
            mix(&mut h, g as u64);
        }
        for slot in &self.board {
            mix(&mut h, slot.card_id.map(|c| c as u64 + 1).unwrap_or(0));
            mix(
                &mut h,
                slot.stronghold_owner.map(|o| o as u64 + 1).unwrap_or(0) * 4
                    + slot.stronghold_count as u64,
            );
        }
        for &n in &self.nobles {
            mix(&mut h, n as u64 + 200);
        }
        for &c in &self.cities {
            mix(&mut h, c as u64 + 300);
        }
        for d in 0..NUM_DECKS {
            mix(&mut h, self.decks[d].len() as u64);
        }
        for (p_idx, pl) in self.players.iter().enumerate() {
            for &g in &pl.gems {
                mix(&mut h, g as u64);
            }
            mix(&mut h, pl.gold as u64);
            for &b in &pl.bonuses {
                mix(&mut h, b as u64);
            }
            mix(&mut h, pl.card_and_noble_points as u64);
            mix(&mut h, pl.double_gold_cards as u64);
            mix(&mut h, pl.trading_posts_mask as u64);
            mix(&mut h, pl.strongholds_in_supply as u64);
            mix(&mut h, pl.claimed_city.map(|c| c as u64 + 1).unwrap_or(0));
            mix(&mut h, pl.reserved.len() as u64);
            for rc in &pl.reserved {
                if rc.is_public || observer.map(|o| o == p_idx).unwrap_or(true) {
                    mix(&mut h, rc.card_id as u64 + 500);
                } else {
                    // Opponent only sees which deck the blind-reserved card came from
                    mix(&mut h, card_by_id(rc.card_id).deck_index() as u64 + 900);
                }
            }
            for &rn in &pl.reserved_nobles {
                mix(&mut h, rn as u64 + 1100);
            }
        }
        // Hash phase tag
        let phase_tag: u64 = match self.phase {
            TurnPhase::MainAction => 1,
            TurnPhase::TpBonusGemOnTake2 { excluded } => 20 + excluded as u64,
            TurnPhase::OrientPairSatchel {
                pending_cascade_tier,
                ..
            } => 40 + pending_cascade_tier.unwrap_or(9) as u64,
            TurnPhase::OrientCascade { tier, .. } => 60 + tier as u64,
            TurnPhase::OrientReserveNoble { .. } => 80,
            TurnPhase::TpBonusGemOnBuy { .. } => 90,
            TurnPhase::StrongholdAction => 100,
            TurnPhase::StrongholdConquest { slot } => 120 + slot as u64,
            TurnPhase::DiscardGem => 150,
            TurnPhase::ChooseNoble => 160,
            TurnPhase::ChooseCity => 170,
            TurnPhase::GameOver => 180,
        };
        mix(&mut h, phase_tag);
        h
    }

    /// Build curated strategic preset scenarios covering Base + all 4 expansions!
    pub fn preset(name: &str, seed: u64) -> Self {
        match name {
            "base_opening" => GameState::new(ExpansionConfig::default(), seed),
            "all_expansions" => GameState::new(ExpansionConfig::all(), seed),
            "orient_cascade" => {
                let mut s = GameState::new(
                    ExpansionConfig {
                        orient: true,
                        ..Default::default()
                    },
                    seed,
                );
                // Put players mid-game with bonuses so Satchels, Double Gold, and Cascades are immediately live
                s.round = 8;
                s.turn_number = 28;
                s.players[0].gems = [2, 1, 2, 1, 1];
                s.players[0].gold = 1;
                s.players[0].double_gold_cards = 1;
                s.players[0].purchased = vec![1, 6, 10, 22, 41, 61, 66]; // 7 VP, 2+ Blue bonuses!

                s.players[1].gems = [1, 2, 1, 2, 0];
                s.players[1].purchased = vec![0, 5, 12, 24, 42, 50, 62]; // 7 VP

                s.players[2].gems = [1, 1, 0, 2, 2];
                s.players[2].gold = 1;
                s.players[2].purchased = vec![2, 8, 17, 29, 43, 58]; // 4 VP

                s.players[3].gems = [2, 1, 2, 0, 2];
                s.players[3].purchased = vec![4, 9, 14, 30, 44, 59]; // 4 VP

                s.bank_gems = [1, 2, 2, 2, 2];
                s.bank_gold = 3;
                // Place iconic Orient cards face-up for immediate tactical decisions
                s.board[4].card_id = Some(90); // O1 Satchel
                s.board[5].card_id = Some(95); // O1 DoubleGold
                s.board[10].card_id = Some(105); // O2 ReserveNoble
                s.board[11].card_id = Some(108); // O2 Satchel+Cascade1
                s.board[16].card_id = Some(110); // O3 Discard 2 Blue -> 3pts
                s.board[17].card_id = Some(115); // O3 Cascade2
                s.sync_players_from_purchased();
                s.rebuild_decks_from_used();
                s
            }
            "trading_posts_synergy" => {
                let mut s = GameState::new(
                    ExpansionConfig {
                        trading_posts: true,
                        ..Default::default()
                    },
                    seed,
                );
                s.round = 10;
                s.turn_number = 36;
                s.players[0].gems = [1, 2, 2, 1, 1];
                s.players[0].gold = 1;
                s.players[0].trading_posts_mask = (1 << 0) | (1 << 1); // ExtraGemOnBuy + ExtraGemOnTake2
                s.players[0].purchased = vec![0, 5, 3, 8, 13, 18, 43, 53, 58]; // 2W, 3R+, 8 VP

                s.players[1].gems = [2, 1, 1, 1, 1];
                s.players[1].gold = 2;
                s.players[1].trading_posts_mask = 1 << 2; // GoldWorthTwo
                s.players[1].purchased = vec![1, 6, 11, 16, 4, 41, 51, 61]; // 3U+1K, 7 VP

                s.players[2].gems = [1, 1, 2, 2, 1];
                s.players[2].purchased = vec![2, 7, 12, 17, 22, 42, 52, 62]; // 5G+, 7 VP

                s.players[3].gems = [1, 1, 1, 1, 2];
                s.players[3].trading_posts_mask = (1 << 1) | (1 << 4); // Take2 + PtsPerCoat
                s.players[3].purchased = vec![10, 15, 9, 14, 19, 24, 44, 54]; // 2W, 3K+, 4+2 VP

                s.tp_mask_at_turn_start = s.players[0].trading_posts_mask;
                s.bank_gems = [2, 2, 1, 2, 2];
                s.bank_gold = 2;
                s.sync_players_from_purchased();
                s.rebuild_decks_from_used();
                s
            }
            "strongholds_conquest" => {
                let mut s = GameState::new(
                    ExpansionConfig {
                        strongholds: true,
                        ..Default::default()
                    },
                    seed,
                );
                s.round = 11;
                s.turn_number = 40;
                s.players[0].gems = [2, 1, 2, 2, 1];
                s.players[0].gold = 1;
                s.players[0].strongholds_in_supply = 1;
                s.players[0].purchased = vec![0, 1, 3, 5, 11, 40, 50, 60];
                // Seat 0 has 2 strongholds on a Tier 3 card (slot 12) — one buy away from Conquest!
                s.board[12].stronghold_owner = Some(0);
                s.board[12].stronghold_count = 2;

                s.players[1].gems = [1, 2, 1, 1, 2];
                s.players[1].strongholds_in_supply = 2;
                s.players[1].purchased = vec![2, 4, 6, 12, 41, 51, 61, 66];
                // Seat 1 occupies slot 6 (Tier 2)
                s.board[6].stronghold_owner = Some(1);
                s.board[6].stronghold_count = 1;

                s.players[2].gems = [2, 1, 2, 1, 1];
                s.players[2].gold = 1;
                s.players[2].strongholds_in_supply = 2;
                s.players[2].purchased = vec![7, 8, 13, 42, 52, 62, 67];
                s.board[7].stronghold_owner = Some(2);
                s.board[7].stronghold_count = 1;

                s.players[3].gems = [1, 2, 1, 2, 1];
                s.players[3].purchased = vec![9, 10, 14, 43, 53, 63, 68, 69];

                s.bank_gems = [1, 1, 1, 1, 2];
                s.bank_gold = 3;
                s.sync_players_from_purchased();
                s.rebuild_decks_from_used();
                s
            }
            "cities_endgame" => {
                let mut s = GameState::new(
                    ExpansionConfig {
                        cities: true,
                        ..Default::default()
                    },
                    seed,
                );
                s.round = 14;
                s.turn_number = 52;
                s.cities = vec![0, 5, 13]; // Bruges A (13pt 4R 3K), Lisbon B (15pt 5 any), Pisa B (13pt 2/2/2/2/2)
                s.players[0].gems = [1, 2, 1, 2, 2];
                s.players[0].gold = 1;
                s.players[0].purchased = vec![0, 1, 2, 3, 4, 5, 6, 43, 53, 63, 68];

                s.players[1].gems = [2, 1, 1, 1, 2];
                s.players[1].purchased = vec![8, 9, 13, 14, 18, 19, 44, 54, 64, 69];

                s.players[2].gems = [1, 2, 2, 1, 1];
                s.players[2].gold = 1;
                s.players[2].purchased = vec![10, 15, 20, 25, 40, 50, 60, 65, 70];

                s.players[3].gems = [1, 1, 2, 2, 1];
                s.players[3].purchased = vec![7, 11, 12, 16, 17, 41, 42, 51, 52];

                s.bank_gems = [2, 1, 1, 1, 1];
                s.bank_gold = 3;
                s.sync_players_from_purchased();
                s.rebuild_decks_from_used();
                s
            }
            "exact_endgame" => {
                // High-tension 4-player base endgame where exact solver shines!
                let mut s = GameState::new(ExpansionConfig::default(), seed);
                s.round = 16;
                s.turn_number = 60;
                s.players[0].gems = [2, 1, 2, 2, 1];
                s.players[0].gold = 1;
                s.players[0].purchased = vec![0, 1, 2, 3, 4, 5, 6, 40, 50, 60, 65]; // 12 VP exactly!
                s.players[0].reserved = vec![ReservedCard {
                    card_id: 75, // T3 White 4pts cost 7K
                    is_public: true,
                }];

                s.players[1].gems = [1, 2, 1, 2, 2];
                s.players[1].gold = 1;
                s.players[1].purchased = vec![7, 11, 12, 16, 17, 41, 42, 51, 52, 61, 62]; // 12 VP

                s.players[2].gems = [2, 1, 2, 1, 1];
                s.players[2].purchased = vec![8, 9, 13, 14, 18, 19, 43, 44, 53, 54, 63, 64]; // 12 VP

                s.players[3].gems = [1, 1, 1, 1, 2];
                s.players[3].gold = 1;
                s.players[3].purchased = vec![10, 15, 20, 21, 22, 45, 46, 55, 56, 66, 67]; // 10 VP

                s.bank_gems = [1, 2, 1, 1, 1];
                s.bank_gold = 2;
                s.sync_players_from_purchased();
                s.rebuild_decks_from_used();
                s
            }
            _ => GameState::new(ExpansionConfig::default(), seed),
        }
    }

    /// Recomputes every player's `bonuses` and `card_and_noble_points` directly from their actual
    /// `purchased` cards and `nobles` so preset states are 100% mathematically consistent!
    pub fn sync_players_from_purchased(&mut self) {
        for pl in &mut self.players {
            let mut bonuses = [0u8; NUM_COLORS];
            let mut pts = 0u8;
            for &cid in &pl.purchased {
                let c = card_by_id(cid);
                pts = pts.saturating_add(c.points);
                if let Some(col) = c.bonus_color {
                    bonuses[col as usize] = bonuses[col as usize].saturating_add(c.bonus_count);
                }
            }
            for &nid in &pl.nobles {
                pts = pts.saturating_add(noble_by_id(nid).points);
            }
            pl.bonuses = bonuses;
            pl.card_and_noble_points = pts;
        }
    }

    /// Ensures no card currently on the board, purchased, or reserved remains duplicated inside `decks`,
    /// and replaces any board card that collides with a player's purchased/reserved card.
    pub fn rebuild_decks_from_used(&mut self) {
        let mut owned = [false; 120];
        for pl in &self.players {
            for &id in &pl.purchased {
                if (id as usize) < 120 {
                    owned[id as usize] = true;
                }
            }
            for rc in &pl.reserved {
                if (rc.card_id as usize) < 120 {
                    owned[rc.card_id as usize] = true;
                }
            }
        }
        // Remove all owned cards from decks first
        for d in 0..NUM_DECKS {
            self.decks[d].retain(|&id| !owned[id as usize]);
        }
        // Replace any board card that collides with an owned card
        let mut used = owned;
        for slot_idx in 0..TOTAL_BOARD_SLOTS {
            if let Some(id) = self.board[slot_idx].card_id {
                if used[id as usize] {
                    let tier = slot_idx / MAX_SLOTS_PER_TIER;
                    let pos = slot_idx % MAX_SLOTS_PER_TIER;
                    let d = if pos >= BASE_SLOTS_PER_TIER { 3 + tier } else { tier };
                    self.board[slot_idx].card_id = self.decks[d].pop();
                }
                if let Some(final_id) = self.board[slot_idx].card_id {
                    used[final_id as usize] = true;
                }
            }
        }
        for d in 0..NUM_DECKS {
            self.decks[d].retain(|&id| !used[id as usize]);
        }
    }

    /// Serialize full state to JSON for API / Web UI.
    pub fn to_json(&self) -> Json {
        let board_json: Vec<Json> = self
            .board
            .iter()
            .enumerate()
            .map(|(slot_idx, slot)| {
                let tier = slot_idx / MAX_SLOTS_PER_TIER;
                let pos = slot_idx % MAX_SLOTS_PER_TIER;
                Json::obj(vec![
                    ("slot", Json::Num(slot_idx as f64)),
                    ("tier", Json::Num(tier as f64)),
                    ("pos", Json::Num(pos as f64)),
                    ("is_orient_slot", Json::Bool(pos >= BASE_SLOTS_PER_TIER)),
                    (
                        "card",
                        slot.card_id
                            .map(|id| card_to_json(id))
                            .unwrap_or(Json::Null),
                    ),
                    (
                        "stronghold_owner",
                        slot.stronghold_owner
                            .map(|o| Json::Num(o as f64))
                            .unwrap_or(Json::Null),
                    ),
                    ("stronghold_count", Json::Num(slot.stronghold_count as f64)),
                ])
            })
            .collect();

        let players_json: Vec<Json> = self
            .players
            .iter()
            .enumerate()
            .map(|(idx, pl)| {
                let reserved_json: Vec<Json> = pl
                    .reserved
                    .iter()
                    .map(|rc| {
                        Json::obj(vec![
                            ("card", card_to_json(rc.card_id)),
                            ("is_public", Json::Bool(rc.is_public)),
                        ])
                    })
                    .collect();
                let tp_list: Vec<Json> = (0..NUM_TRADING_POSTS)
                    .map(|i| Json::Bool((pl.trading_posts_mask & (1 << i)) != 0))
                    .collect();
                let noble_points: u8 = pl.nobles.iter().map(|&nid| noble_by_id(nid).points).sum();
                let card_points: u8 = pl.card_and_noble_points.saturating_sub(noble_points);
                let tp_points: u8 = pl.total_points().saturating_sub(pl.card_and_noble_points);
                let purchased_cards_json: Vec<Json> =
                    pl.purchased.iter().map(|&id| card_to_json(id)).collect();
                Json::obj(vec![
                    ("seat", Json::Num(idx as f64)),
                    ("gems", u8_slice_json(&pl.gems)),
                    ("gold", Json::Num(pl.gold as f64)),
                    ("bonuses", u8_slice_json(&pl.bonuses)),
                    ("points", Json::Num(pl.total_points() as f64)),
                    ("card_points", Json::Num(card_points as f64)),
                    ("noble_points", Json::Num(noble_points as f64)),
                    ("tp_points", Json::Num(tp_points as f64)),
                    (
                        "card_and_noble_points",
                        Json::Num(pl.card_and_noble_points as f64),
                    ),
                    ("card_count", Json::Num(pl.card_count() as f64)),
                    (
                        "purchased",
                        Json::Arr(pl.purchased.iter().map(|&id| Json::Num(id as f64)).collect()),
                    ),
                    ("purchased_cards", Json::Arr(purchased_cards_json)),
                    (
                        "double_gold_cards",
                        Json::Num(pl.double_gold_cards as f64),
                    ),
                    ("reserved", Json::Arr(reserved_json)),
                    (
                        "nobles",
                        Json::Arr(pl.nobles.iter().map(|&n| noble_to_json(n)).collect()),
                    ),
                    (
                        "reserved_nobles",
                        Json::Arr(
                            pl.reserved_nobles
                                .iter()
                                .map(|&n| noble_to_json(n))
                                .collect(),
                        ),
                    ),
                    (
                        "claimed_city",
                        pl.claimed_city
                            .map(|c| city_to_json(c))
                            .unwrap_or(Json::Null),
                    ),
                    ("trading_posts", Json::Arr(tp_list)),
                    ("trading_posts_mask", Json::Num(pl.trading_posts_mask as f64)),
                    (
                        "strongholds_in_supply",
                        Json::Num(pl.strongholds_in_supply as f64),
                    ),
                ])
            })
            .collect();

        let nobles_json: Vec<Json> = self.nobles.iter().map(|&n| noble_to_json(n)).collect();
        let cities_json: Vec<Json> = self.cities.iter().map(|&c| city_to_json(c)).collect();
        let deck_counts: Vec<Json> = self.decks.iter().map(|d| Json::Num(d.len() as f64)).collect();

        Json::obj(vec![
            (
                "expansions",
                Json::obj(vec![
                    ("cities", Json::Bool(self.expansions.cities)),
                    ("trading_posts", Json::Bool(self.expansions.trading_posts)),
                    ("orient", Json::Bool(self.expansions.orient)),
                    ("strongholds", Json::Bool(self.expansions.strongholds)),
                ]),
            ),
            ("bank_gems", u8_slice_json(&self.bank_gems)),
            ("bank_gold", Json::Num(self.bank_gold as f64)),
            ("board", Json::Arr(board_json)),
            ("deck_counts", Json::Arr(deck_counts)),
            ("nobles", Json::Arr(nobles_json)),
            ("cities", Json::Arr(cities_json)),
            ("players", Json::Arr(players_json)),
            ("current_player", Json::Num(self.current_player as f64)),
            ("round", Json::Num(self.round as f64)),
            ("turn_number", Json::Num(self.turn_number as f64)),
            ("phase", Json::Str(phase_name(&self.phase))),
            ("final_round", Json::Bool(self.final_round)),
            ("is_terminal", Json::Bool(self.is_terminal())),
            (
                "payoffs",
                if self.is_terminal() {
                    let p = self.terminal_payoffs();
                    Json::Arr(p.iter().map(|&v| Json::Num(v)).collect())
                } else {
                    Json::Null
                },
            ),
        ])
    }

    /// Apply custom edits from JSON (used by State Editor in the Web UI!)
    pub fn apply_patch_json(&mut self, patch: &Json) -> Result<(), String> {
        if let Some(bg) = patch.get("bank_gems").and_then(|v| v.as_arr()) {
            if bg.len() == NUM_COLORS {
                for c in 0..NUM_COLORS {
                    self.bank_gems[c] = bg[c].as_u8().unwrap_or(self.bank_gems[c]).min(7);
                }
            }
        }
        if let Some(g) = patch.get("bank_gold").and_then(|v| v.as_u8()) {
            self.bank_gold = g.min(5);
        }
        if let Some(cp) = patch.get("current_player").and_then(|v| v.as_usize()) {
            if cp < NUM_PLAYERS {
                self.current_player = cp;
                self.tp_mask_at_turn_start = self.players[cp].trading_posts_mask;
            }
        }
        if let Some(fr) = patch.get("final_round").and_then(|v| v.as_bool()) {
            self.final_round = fr;
        }
        if let Some(players_arr) = patch.get("players").and_then(|v| v.as_arr()) {
            for (i, pj) in players_arr.iter().enumerate().take(NUM_PLAYERS) {
                if let Some(gems) = pj.get("gems").and_then(|v| v.as_arr()) {
                    if gems.len() == NUM_COLORS {
                        for c in 0..NUM_COLORS {
                            self.players[i].gems[c] = gems[c].as_u8().unwrap_or(0).min(10);
                        }
                    }
                }
                if let Some(gold) = pj.get("gold").and_then(|v| v.as_u8()) {
                    self.players[i].gold = gold.min(5);
                }
                if let Some(bonuses) = pj.get("bonuses").and_then(|v| v.as_arr()) {
                    if bonuses.len() == NUM_COLORS {
                        for c in 0..NUM_COLORS {
                            self.players[i].bonuses[c] = bonuses[c].as_u8().unwrap_or(0).min(15);
                        }
                    }
                }
                if let Some(pts) = pj.get("card_and_noble_points").and_then(|v| v.as_u8()) {
                    self.players[i].card_and_noble_points = pts.min(35);
                }
                if let Some(dg) = pj.get("double_gold_cards").and_then(|v| v.as_u8()) {
                    self.players[i].double_gold_cards = dg.min(5);
                }
                if let Some(tp_mask) = pj.get("trading_posts_mask").and_then(|v| v.as_u8()) {
                    self.players[i].trading_posts_mask = tp_mask & 0b11111;
                }
                if let Some(sh) = pj.get("strongholds_in_supply").and_then(|v| v.as_u8()) {
                    self.players[i].strongholds_in_supply = sh.min(STRONGHOLDS_PER_PLAYER);
                }
                if let Some(res) = pj.get("reserved_ids").and_then(|v| v.as_arr()) {
                    self.players[i].reserved.clear();
                    for item in res.iter().take(MAX_RESERVED) {
                        if let Some(cid) = item.as_u8() {
                            if (cid as usize) < ALL_CARDS.len() {
                                self.players[i].reserved.push(ReservedCard {
                                    card_id: cid,
                                    is_public: true,
                                });
                            }
                        }
                    }
                }
            }
        }
        if let Some(board_arr) = patch.get("board").and_then(|v| v.as_arr()) {
            for bj in board_arr {
                if let Some(slot_idx) = bj.get("slot").and_then(|v| v.as_usize()) {
                    if slot_idx < TOTAL_BOARD_SLOTS {
                        if let Some(cid_v) = bj.get("card_id") {
                            self.board[slot_idx].card_id = match cid_v {
                                Json::Null => None,
                                _ => cid_v.as_u8().filter(|&id| (id as usize) < ALL_CARDS.len()),
                            };
                        }
                        if let Some(owner_v) = bj.get("stronghold_owner") {
                            self.board[slot_idx].stronghold_owner = match owner_v {
                                Json::Null => None,
                                _ => owner_v.as_u8().filter(|&o| (o as usize) < NUM_PLAYERS),
                            };
                        }
                        if let Some(cnt) = bj.get("stronghold_count").and_then(|v| v.as_u8()) {
                            self.board[slot_idx].stronghold_count = cnt.min(3);
                            if cnt == 0 {
                                self.board[slot_idx].stronghold_owner = None;
                            }
                        }
                    }
                }
            }
        }
        self.tp_mask_at_turn_start = self.players[self.current_player].trading_posts_mask;
        self.rebuild_decks_from_used();
        Ok(())
    }
}

pub fn u8_slice_json(slice: &[u8]) -> Json {
    Json::Arr(slice.iter().map(|&v| Json::Num(v as f64)).collect())
}

pub fn card_to_json(id: u8) -> Json {
    let c = card_by_id(id);
    let power_str = match c.power {
        OrientPower::None => "none".to_string(),
        OrientPower::DoubleGold => "double_gold".to_string(),
        OrientPower::Satchel => "satchel".to_string(),
        OrientPower::DoubleBonus => "double_bonus".to_string(),
        OrientPower::ReserveNoble => "reserve_noble".to_string(),
        OrientPower::SatchelCascade1 => "satchel_cascade_1".to_string(),
        OrientPower::DiscardBonuses(col) => format!("discard_2_{}", col.name()),
        OrientPower::Cascade2 => "cascade_2".to_string(),
    };
    Json::obj(vec![
        ("id", Json::Num(c.id as f64)),
        ("tier", Json::Num(c.tier as f64)),
        ("is_orient", Json::Bool(c.is_orient)),
        (
            "bonus_color",
            c.bonus_color
                .map(|col| Json::Str(col.name().to_string()))
                .unwrap_or(Json::Null),
        ),
        ("bonus_count", Json::Num(c.bonus_count as f64)),
        ("points", Json::Num(c.points as f64)),
        ("cost", u8_slice_json(&c.cost)),
        ("power", Json::Str(power_str)),
    ])
}

pub fn noble_to_json(id: u8) -> Json {
    let n = noble_by_id(id);
    Json::obj(vec![
        ("id", Json::Num(n.id as f64)),
        ("points", Json::Num(n.points as f64)),
        ("req", u8_slice_json(&n.req)),
    ])
}

pub fn city_to_json(id: u8) -> Json {
    let c = city_by_id(id);
    Json::obj(vec![
        ("id", Json::Num(c.id as f64)),
        ("tile_pair", Json::Num(c.tile_pair as f64)),
        ("name", Json::Str(c.name.to_string())),
        ("points_req", Json::Num(c.points_req as f64)),
        ("req", u8_slice_json(&c.req)),
        ("any_same_color", Json::Num(c.any_same_color as f64)),
    ])
}

pub fn phase_name(phase: &TurnPhase) -> String {
    match phase {
        TurnPhase::MainAction => "main_action".into(),
        TurnPhase::TpBonusGemOnTake2 { .. } => "tp_bonus_gem_take2".into(),
        TurnPhase::OrientPairSatchel { .. } => "orient_pair_satchel".into(),
        TurnPhase::OrientCascade { tier, .. } => format!("orient_cascade_t{}", tier + 1),
        TurnPhase::OrientReserveNoble { .. } => "orient_reserve_noble".into(),
        TurnPhase::TpBonusGemOnBuy { .. } => "tp_bonus_gem_buy".into(),
        TurnPhase::StrongholdAction => "stronghold_action".into(),
        TurnPhase::StrongholdConquest { .. } => "stronghold_conquest".into(),
        TurnPhase::DiscardGem => "discard_gem".into(),
        TurnPhase::ChooseNoble => "choose_noble".into(),
        TurnPhase::ChooseCity => "choose_city".into(),
        TurnPhase::GameOver => "game_over".into(),
    }
}

pub fn catalog_json() -> Json {
    Json::obj(vec![
        (
            "cards",
            Json::Arr((0..ALL_CARDS.len() as u8).map(card_to_json).collect()),
        ),
        (
            "nobles",
            Json::Arr((0..ALL_NOBLES.len() as u8).map(noble_to_json).collect()),
        ),
        (
            "cities",
            Json::Arr((0..ALL_CITIES.len() as u8).map(city_to_json).collect()),
        ),
    ])
}
