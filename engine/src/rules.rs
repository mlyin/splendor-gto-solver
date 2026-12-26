use crate::data::{card_by_id, city_by_id, noble_by_id};
use crate::state::{GameState, PlayerState};
use crate::types::{
    Action, Card, Color, OrientPower, ReservedCard, TradingPost, TurnPhase, BASE_SLOTS_PER_TIER,
    MAX_RESERVED, MAX_SLOTS_PER_TIER, MAX_TOKENS, NUM_COLORS, NUM_PLAYERS, STANDARD_WIN_POINTS,
    TOTAL_BOARD_SLOTS,
};

/// Result of computing exact payment for a card given a player's state and `use_double_golds` vouchers.
#[derive(Copy, Clone, Debug)]
pub struct PaymentPlan {
    pub gems_spent: [u8; NUM_COLORS],
    pub gold_spent: u8,
    pub double_golds_spent: u8,
}

/// Computes whether `player` can purchase `card` using `use_double_golds` Orient DoubleGold vouchers,
/// accounting for permanent bonuses, Trading Post #2 (GoldWorthTwo), Orient Satchel prerequisites,
/// and Orient O3 Discard-2-Bonuses cost!
pub fn compute_payment(
    state: &GameState,
    player_idx: usize,
    card: &Card,
    use_double_golds: u8,
) -> Option<PaymentPlan> {
    let player = &state.players[player_idx];
    if use_double_golds > player.double_gold_cards {
        return None;
    }

    // Check Orient Satchel prerequisite: must own >= 1 permanent bonus (unless SatchelCascade1 has a valid Tier 1 card on board!)
    match card.power {
        OrientPower::Satchel => {
            if player.total_bonuses() == 0 {
                return None;
            }
        }
        OrientPower::SatchelCascade1 => {
            let has_t1 = (0..MAX_SLOTS_PER_TIER).any(|s| state.board[s].card_id.is_some());
            if player.total_bonuses() == 0 && !has_t1 {
                return None;
            }
        }
        OrientPower::DiscardBonuses(discard_color) => {
            if use_double_golds > 0 {
                return None;
            }
            if player.bonuses[discard_color as usize] < 2 {
                return None;
            }
            return Some(PaymentPlan {
                gems_spent: [0; NUM_COLORS],
                gold_spent: 0,
                double_golds_spent: 0,
            });
        }
        _ => {}
    }

    let mut gems_spent = [0u8; NUM_COLORS];
    let mut shortfall = [0u8; NUM_COLORS];
    let mut total_shortfall: u8 = 0;

    for c in 0..NUM_COLORS {
        let after_bonus = card.cost[c].saturating_sub(player.bonuses[c]);
        let pay_gem = after_bonus.min(player.gems[c]);
        gems_spent[c] = pay_gem;
        let rem = after_bonus - pay_gem;
        shortfall[c] = rem;
        total_shortfall += rem;
    }

    let gold_worth_two = state.expansions.trading_posts
        && ((state.tp_mask_at_turn_start & (1 << (TradingPost::GoldWorthTwo as u8))) != 0);

    // Apply Orient DoubleGold vouchers (each covers up to 2 wild gems of any color)
    let mut wild_budget = use_double_golds.saturating_mul(2);
    let mut rem_shortfall = shortfall;

    if gold_worth_two {
        // Greedily reduce odd shortfalls by 1 first to save whole physical golds
        for c in 0..NUM_COLORS {
            if wild_budget > 0 && rem_shortfall[c] % 2 == 1 {
                rem_shortfall[c] -= 1;
                wild_budget -= 1;
            }
        }
        // Reduce remaining even shortfalls by 2
        for c in 0..NUM_COLORS {
            while wild_budget >= 2 && rem_shortfall[c] >= 2 {
                rem_shortfall[c] -= 2;
                wild_budget -= 2;
            }
        }
        // Any remaining 1 wild
        for c in 0..NUM_COLORS {
            if wild_budget > 0 && rem_shortfall[c] > 0 {
                rem_shortfall[c] -= 1;
                wild_budget -= 1;
            }
        }
        let mut gold_needed: u8 = 0;
        for c in 0..NUM_COLORS {
            gold_needed += (rem_shortfall[c] + 1) / 2;
        }
        if gold_needed > player.gold {
            return None;
        }
        // Don't waste double_gold vouchers if fewer vouchers would require the same or fewer golds (avoid redundant actions)
        if use_double_golds > 0 && total_shortfall == 0 {
            return None;
        }
        Some(PaymentPlan {
            gems_spent,
            gold_spent: gold_needed,
            double_golds_spent: use_double_golds,
        })
    } else {
        if use_double_golds > 0 && total_shortfall == 0 {
            return None;
        }
        let gold_needed = total_shortfall.saturating_sub(wild_budget);
        if gold_needed > player.gold {
            return None;
        }
        Some(PaymentPlan {
            gems_spent,
            gold_spent: gold_needed,
            double_golds_spent: use_double_golds,
        })
    }
}

/// Returns the best legal `double_golds` options (0, 1, or 2) without wasteful over-spending.
fn legal_double_gold_choices(state: &GameState, player_idx: usize, card: &Card) -> Vec<u8> {
    let mut out = Vec::new();
    let max_dg = state.players[player_idx].double_gold_cards.min(2);
    let mut prev_gold: Option<u8> = None;
    for dg in 0..=max_dg {
        if let Some(plan) = compute_payment(state, player_idx, card, dg) {
            if let Some(pg) = prev_gold {
                // Only include using more DoubleGold vouchers if it strictly reduces physical gold spent
                if plan.gold_spent < pg {
                    out.push(dg);
                    prev_gold = Some(plan.gold_spent);
                }
            } else {
                out.push(dg);
                prev_gold = Some(plan.gold_spent);
            }
        }
    }
    out
}

/// Generate ALL legal actions from the current state & TurnPhase.
pub fn legal_actions(state: &GameState) -> Vec<Action> {
    let mut actions = Vec::with_capacity(48);
    let p_idx = state.current_player;
    let player = &state.players[p_idx];

    match state.phase {
        TurnPhase::GameOver => return actions,

        TurnPhase::MainAction => {
            // 1. Buy visible cards
            for slot in 0..TOTAL_BOARD_SLOTS {
                if let Some(cid) = state.board[slot].card_id {
                    // Strongholds occupation check: cannot buy if opponent has a stronghold here
                    if let Some(owner) = state.board[slot].stronghold_owner {
                        if owner as usize != p_idx {
                            continue;
                        }
                    }
                    let card = card_by_id(cid);
                    for dg in legal_double_gold_choices(state, p_idx, card) {
                        actions.push(Action::BuyVisible {
                            slot: slot as u8,
                            double_golds: dg,
                        });
                    }
                }
            }

            // 2. Buy reserved cards
            for (idx, rc) in player.reserved.iter().enumerate() {
                let card = card_by_id(rc.card_id);
                for dg in legal_double_gold_choices(state, p_idx, card) {
                    actions.push(Action::BuyReserved {
                        idx: idx as u8,
                        double_golds: dg,
                    });
                }
            }

            // 3. Take 3 distinct gems (or 2 or 1 if fewer than 3 colors available in bank)
            let avail_colors: Vec<usize> = (0..NUM_COLORS)
                .filter(|&c| state.bank_gems[c] > 0)
                .collect();
            if avail_colors.len() >= 3 {
                for i in 0..avail_colors.len() {
                    for j in (i + 1)..avail_colors.len() {
                        for k in (j + 1)..avail_colors.len() {
                            let mask =
                                (1u8 << avail_colors[i]) | (1u8 << avail_colors[j]) | (1u8 << avail_colors[k]);
                            actions.push(Action::TakeDistinct(mask));
                        }
                    }
                }
            } else if avail_colors.len() == 2 {
                let mask = (1u8 << avail_colors[0]) | (1u8 << avail_colors[1]);
                actions.push(Action::TakeDistinct(mask));
            } else if avail_colors.len() == 1 {
                actions.push(Action::TakeDistinct(1u8 << avail_colors[0]));
            }

            // 4. Take 2 gems of the same color (requires >= 4 in bank)
            for c in 0..NUM_COLORS {
                if state.bank_gems[c] >= 4 {
                    actions.push(Action::TakeTwo(c as u8));
                }
            }

            // 5. Reserve visible card or blind top-deck (if reserved < 3)
            if player.reserved.len() < MAX_RESERVED {
                for slot in 0..TOTAL_BOARD_SLOTS {
                    if state.board[slot].card_id.is_some() {
                        if let Some(owner) = state.board[slot].stronghold_owner {
                            if owner as usize != p_idx {
                                continue;
                            }
                        }
                        actions.push(Action::ReserveVisible(slot as u8));
                    }
                }
                let max_decks = if state.expansions.orient { 6 } else { 3 };
                for d in 0..max_decks {
                    if !state.decks[d].is_empty() {
                        actions.push(Action::ReserveDeck(d as u8));
                    }
                }
            }

            if actions.is_empty() {
                actions.push(Action::Pass);
            }
        }

        TurnPhase::TpBonusGemOnTake2 { excluded } => {
            for c in 0..NUM_COLORS {
                if c as u8 != excluded && state.bank_gems[c] > 0 {
                    actions.push(Action::TakeBonusGem(c as u8));
                }
            }
            if actions.is_empty() {
                actions.push(Action::SkipBonusGem);
            }
        }

        TurnPhase::OrientPairSatchel { .. } => {
            for c in 0..NUM_COLORS {
                if player.bonuses[c] > 0 {
                    actions.push(Action::PairSatchel(c as u8));
                }
            }
            if actions.is_empty() {
                // Fallback safety (shouldn't happen due to buy prerequisite)
                actions.push(Action::PairSatchel(0));
            }
        }

        TurnPhase::OrientCascade {
            tier,
            need_satchel_after,
            ..
        } => {
            let start = (tier as usize) * MAX_SLOTS_PER_TIER;
            let end = start
                + if state.expansions.orient {
                    MAX_SLOTS_PER_TIER
                } else {
                    BASE_SLOTS_PER_TIER
                };
            for slot in start..end {
                if let Some(cid) = state.board[slot].card_id {
                    // Cannot cascade-take a card occupied by an opponent's stronghold
                    if let Some(owner) = state.board[slot].stronghold_owner {
                        if owner as usize != p_idx {
                            continue;
                        }
                    }
                    // Cannot cascade-take an Orient Satchel or bonus-less card if we need a bonus for satchel pairing
                    let card = card_by_id(cid);
                    if card.power == OrientPower::Satchel && player.total_bonuses() == 0 {
                        continue;
                    }
                    if need_satchel_after
                        && player.total_bonuses() == 0
                        && card.bonus_color.is_none()
                    {
                        continue;
                    }
                    actions.push(Action::CascadeTake(slot as u8));
                }
            }
            if actions.is_empty() {
                actions.push(Action::Pass);
            }
        }

        TurnPhase::OrientReserveNoble { .. } => {
            for i in 0..state.nobles.len() {
                actions.push(Action::ReserveNoble(i as u8));
            }
            if actions.is_empty() {
                actions.push(Action::Pass);
            }
        }

        TurnPhase::TpBonusGemOnBuy { .. } => {
            for c in 0..NUM_COLORS {
                if state.bank_gems[c] > 0 {
                    actions.push(Action::TakeBonusGem(c as u8));
                }
            }
            actions.push(Action::SkipBonusGem);
        }

        TurnPhase::StrongholdAction => {
            // Option 1a: Place unplaced stronghold onto any visible card with no opponent stronghold (and <3 own)
            if player.strongholds_in_supply > 0 {
                for slot in 0..TOTAL_BOARD_SLOTS {
                    if state.board[slot].card_id.is_some() {
                        let ok = match state.board[slot].stronghold_owner {
                            None => true,
                            Some(o) => o as usize == p_idx && state.board[slot].stronghold_count < 3,
                        };
                        if ok {
                            actions.push(Action::PlaceStronghold(slot as u8));
                        }
                    }
                }
            } else {
                // Option 1b: Move one of your placed strongholds to another legal visible card
                let own_slots: Vec<u8> = (0..TOTAL_BOARD_SLOTS)
                    .filter(|&s| {
                        state.board[s].stronghold_owner == Some(p_idx as u8)
                            && state.board[s].stronghold_count > 0
                    })
                    .map(|s| s as u8)
                    .collect();
                for &from in &own_slots {
                    for to in 0..TOTAL_BOARD_SLOTS {
                        if to as u8 == from || state.board[to].card_id.is_none() {
                            continue;
                        }
                        let ok = match state.board[to].stronghold_owner {
                            None => true,
                            Some(o) => o as usize == p_idx && state.board[to].stronghold_count < 3,
                        };
                        if ok {
                            actions.push(Action::MoveStronghold {
                                from,
                                to: to as u8,
                            });
                        }
                    }
                }
            }

            // Option 2: Remove 1 opponent stronghold from any card with opponent strongholds
            for slot in 0..TOTAL_BOARD_SLOTS {
                if let Some(owner) = state.board[slot].stronghold_owner {
                    if owner as usize != p_idx && state.board[slot].stronghold_count > 0 {
                        actions.push(Action::RemoveStronghold(slot as u8));
                    }
                }
            }

            if actions.is_empty() {
                actions.push(Action::PassStronghold);
            }
        }

        TurnPhase::StrongholdConquest { slot } => {
            if let Some(cid) = state.board[slot as usize].card_id {
                let card = card_by_id(cid);
                for dg in legal_double_gold_choices(state, p_idx, card) {
                    actions.push(Action::ConquestBuy {
                        slot,
                        double_golds: dg,
                    });
                }
            }
            actions.push(Action::SkipConquest);
        }

        TurnPhase::DiscardGem => {
            for c in 0..NUM_COLORS {
                if player.gems[c] > 0 {
                    actions.push(Action::DiscardToken(c as u8));
                }
            }
            if player.gold > 0 {
                actions.push(Action::DiscardToken(5));
            }
        }

        TurnPhase::ChooseNoble => {
            let qual = qualifying_nobles(state, p_idx);
            for idx in qual {
                actions.push(Action::ClaimNoble(idx));
            }
        }

        TurnPhase::ChooseCity => {
            let qual = qualifying_cities(state, p_idx);
            for idx in qual {
                actions.push(Action::ClaimCity(idx));
            }
        }
    }

    actions
}

/// Apply a legal action in-place, advancing micro-phases or ending the turn.
pub fn apply_action(state: &mut GameState, action: Action) -> Result<(), String> {
    if state.is_terminal() {
        return Err("Game is already over".into());
    }
    let p_idx = state.current_player;

    match (state.phase, action) {
        (TurnPhase::MainAction, Action::TakeDistinct(mask)) => {
            for c in 0..NUM_COLORS {
                if (mask & (1 << c)) != 0 {
                    if state.bank_gems[c] == 0 {
                        return Err(format!("No {} gems in bank", Color::from_usize(c).unwrap()));
                    }
                    state.bank_gems[c] -= 1;
                    state.players[p_idx].gems[c] += 1;
                }
            }
            after_main_non_buy_action(state);
        }

        (TurnPhase::MainAction, Action::TakeTwo(c)) => {
            let ci = c as usize;
            if ci >= NUM_COLORS || state.bank_gems[ci] < 4 {
                return Err("Need >= 4 gems in bank to TakeTwo".into());
            }
            state.bank_gems[ci] -= 2;
            state.players[p_idx].gems[ci] += 2;

            // Check Trading Post #1 (ExtraGemOnTake2, unlocked before turn start)
            let has_tp1 = state.expansions.trading_posts
                && ((state.tp_mask_at_turn_start & (1 << (TradingPost::ExtraGemOnTake2 as u8))) != 0);
            let other_avail = (0..NUM_COLORS).any(|k| k != ci && state.bank_gems[k] > 0);
            if has_tp1 && other_avail {
                state.phase = TurnPhase::TpBonusGemOnTake2 { excluded: c };
            } else {
                after_main_non_buy_action(state);
            }
        }

        (TurnPhase::TpBonusGemOnTake2 { excluded }, Action::TakeBonusGem(c)) => {
            let ci = c as usize;
            if c == excluded || ci >= NUM_COLORS || state.bank_gems[ci] == 0 {
                return Err("Invalid bonus gem on TakeTwo".into());
            }
            state.bank_gems[ci] -= 1;
            state.players[p_idx].gems[ci] += 1;
            after_main_non_buy_action(state);
        }

        (TurnPhase::TpBonusGemOnTake2 { .. }, Action::SkipBonusGem) => {
            after_main_non_buy_action(state);
        }

        (TurnPhase::MainAction, Action::ReserveVisible(slot)) => {
            let s = slot as usize;
            if state.players[p_idx].reserved.len() >= MAX_RESERVED {
                return Err("Already holding 3 reserved cards".into());
            }
            let cid = state.board[s].card_id.ok_or("Empty board slot")?;
            if let Some(owner) = state.board[s].stronghold_owner {
                if owner as usize != p_idx {
                    return Err("Card is occupied by opponent stronghold".into());
                }
                // Return own strongholds to supply
                state.players[p_idx].strongholds_in_supply += state.board[s].stronghold_count;
                state.board[s].stronghold_owner = None;
                state.board[s].stronghold_count = 0;
            }
            state.board[s].card_id = None;
            refill_slot(state, s);
            state.players[p_idx].reserved.push(ReservedCard {
                card_id: cid,
                is_public: true,
            });
            if state.bank_gold > 0 {
                state.bank_gold -= 1;
                state.players[p_idx].gold += 1;
            }
            after_main_non_buy_action(state);
        }

        (TurnPhase::MainAction, Action::ReserveDeck(d)) => {
            let di = d as usize;
            if state.players[p_idx].reserved.len() >= MAX_RESERVED {
                return Err("Already holding 3 reserved cards".into());
            }
            if di >= 6 || state.decks[di].is_empty() {
                return Err("Deck is empty".into());
            }
            let cid = state.decks[di].pop().unwrap();
            state.players[p_idx].reserved.push(ReservedCard {
                card_id: cid,
                is_public: false,
            });
            if state.bank_gold > 0 {
                state.bank_gold -= 1;
                state.players[p_idx].gold += 1;
            }
            after_main_non_buy_action(state);
        }

        (TurnPhase::MainAction, Action::BuyVisible { slot, double_golds }) => {
            let s = slot as usize;
            let cid = state.board[s].card_id.ok_or("Empty board slot")?;
            if let Some(owner) = state.board[s].stronghold_owner {
                if owner as usize != p_idx {
                    return Err("Card occupied by opponent stronghold".into());
                }
                state.players[p_idx].strongholds_in_supply += state.board[s].stronghold_count;
                state.board[s].stronghold_owner = None;
                state.board[s].stronghold_count = 0;
            }
            execute_card_purchase(state, p_idx, cid, Some(s), double_golds, true)?;
        }

        (TurnPhase::MainAction, Action::BuyReserved { idx, double_golds }) => {
            let i = idx as usize;
            if i >= state.players[p_idx].reserved.len() {
                return Err("Invalid reserved index".into());
            }
            let cid = state.players[p_idx].reserved[i].card_id;
            let card = card_by_id(cid);
            // Verify payment before removing
            compute_payment(state, p_idx, card, double_golds)
                .ok_or("Cannot afford reserved card")?;
            state.players[p_idx].reserved.remove(i);
            execute_card_purchase(state, p_idx, cid, None, double_golds, true)?;
        }

        (TurnPhase::MainAction, Action::Pass) => {
            after_main_non_buy_action(state);
        }

        (
            TurnPhase::OrientPairSatchel {
                pending_cascade_tier,
                from_purchase_triggers,
            },
            Action::PairSatchel(c),
        ) => {
            let ci = c as usize;
            if ci >= NUM_COLORS {
                return Err("Invalid color".into());
            }
            state.players[p_idx].bonuses[ci] += 1;
            if let Some(tier) = pending_cascade_tier {
                if has_cascade_target(state, p_idx, tier) {
                    state.phase = TurnPhase::OrientCascade {
                        tier,
                        need_satchel_after: false,
                        from_purchase_triggers,
                    };
                    return Ok(());
                }
            }
            after_orient_effects(state, from_purchase_triggers);
        }

        (
            TurnPhase::OrientCascade {
                tier,
                need_satchel_after,
                from_purchase_triggers,
            },
            Action::CascadeTake(slot),
        ) => {
            let s = slot as usize;
            if s / MAX_SLOTS_PER_TIER != tier as usize {
                return Err("Cascade slot wrong tier".into());
            }
            let cid = state.board[s].card_id.ok_or("Empty cascade slot")?;
            if let Some(owner) = state.board[s].stronghold_owner {
                if owner as usize != p_idx {
                    return Err("Cascade slot occupied by opponent stronghold".into());
                }
                state.players[p_idx].strongholds_in_supply += state.board[s].stronghold_count;
                state.board[s].stronghold_owner = None;
                state.board[s].stronghold_count = 0;
            }
            state.board[s].card_id = None;
            state.pending_refill_mask |= 1u32 << s;

            // Award free card immediately
            grant_card_to_player(state, p_idx, cid);
            let card = card_by_id(cid);

            // Handle if the cascaded card itself has an Orient effect!
            if need_satchel_after && state.players[p_idx].total_bonuses() > 0 {
                // First resolve the deferred satchel from O2 SatchelCascade1
                let next_cascade = match card.power {
                    OrientPower::SatchelCascade1 => Some(0),
                    OrientPower::Cascade2 => Some(1),
                    _ => None,
                };
                state.phase = TurnPhase::OrientPairSatchel {
                    pending_cascade_tier: next_cascade,
                    from_purchase_triggers,
                };
                return Ok(());
            }

            enter_orient_effect_or_finish(state, p_idx, card, from_purchase_triggers);
        }

        (
            TurnPhase::OrientCascade {
                need_satchel_after,
                from_purchase_triggers,
                ..
            },
            Action::Pass,
        ) => {
            if need_satchel_after && state.players[p_idx].total_bonuses() > 0 {
                state.phase = TurnPhase::OrientPairSatchel {
                    pending_cascade_tier: None,
                    from_purchase_triggers,
                };
            } else {
                after_orient_effects(state, from_purchase_triggers);
            }
        }

        (
            TurnPhase::OrientReserveNoble {
                from_purchase_triggers,
            },
            Action::ReserveNoble(n_idx),
        ) => {
            let ni = n_idx as usize;
            if ni < state.nobles.len() {
                let noble_id = state.nobles.remove(ni);
                state.players[p_idx].reserved_nobles.push(noble_id);
            }
            after_orient_effects(state, from_purchase_triggers);
        }

        (
            TurnPhase::OrientReserveNoble {
                from_purchase_triggers,
            },
            Action::Pass,
        ) => {
            after_orient_effects(state, from_purchase_triggers);
        }

        (
            TurnPhase::TpBonusGemOnBuy {
                need_stronghold_after,
            },
            Action::TakeBonusGem(c),
        ) => {
            let ci = c as usize;
            if ci >= NUM_COLORS || state.bank_gems[ci] == 0 {
                return Err("Invalid bonus gem".into());
            }
            state.bank_gems[ci] -= 1;
            state.players[p_idx].gems[ci] += 1;
            if need_stronghold_after {
                state.phase = TurnPhase::StrongholdAction;
            } else {
                flush_pending_refills(state);
                after_purchase_complete(state);
            }
        }

        (
            TurnPhase::TpBonusGemOnBuy {
                need_stronghold_after,
            },
            Action::SkipBonusGem,
        ) => {
            if need_stronghold_after {
                state.phase = TurnPhase::StrongholdAction;
            } else {
                flush_pending_refills(state);
                after_purchase_complete(state);
            }
        }

        (TurnPhase::StrongholdAction, Action::PlaceStronghold(slot)) => {
            let s = slot as usize;
            if state.players[p_idx].strongholds_in_supply == 0 {
                return Err("No strongholds in supply".into());
            }
            if state.board[s].card_id.is_none() {
                return Err("Cannot place stronghold on empty slot".into());
            }
            if let Some(o) = state.board[s].stronghold_owner {
                if o as usize != p_idx || state.board[s].stronghold_count >= 3 {
                    return Err("Illegal stronghold target".into());
                }
            }
            state.players[p_idx].strongholds_in_supply -= 1;
            state.board[s].stronghold_owner = Some(p_idx as u8);
            state.board[s].stronghold_count += 1;
            flush_pending_refills(state);
            after_purchase_complete(state);
        }

        (TurnPhase::StrongholdAction, Action::MoveStronghold { from, to }) => {
            let f = from as usize;
            let t = to as usize;
            if state.board[f].stronghold_owner != Some(p_idx as u8)
                || state.board[f].stronghold_count == 0
            {
                return Err("No own stronghold at source".into());
            }
            if state.board[t].card_id.is_none() {
                return Err("Empty destination slot".into());
            }
            if let Some(o) = state.board[t].stronghold_owner {
                if o as usize != p_idx || state.board[t].stronghold_count >= 3 {
                    return Err("Illegal move destination".into());
                }
            }
            state.board[f].stronghold_count -= 1;
            if state.board[f].stronghold_count == 0 {
                state.board[f].stronghold_owner = None;
            }
            state.board[t].stronghold_owner = Some(p_idx as u8);
            state.board[t].stronghold_count += 1;
            flush_pending_refills(state);
            after_purchase_complete(state);
        }

        (TurnPhase::StrongholdAction, Action::RemoveStronghold(slot)) => {
            let s = slot as usize;
            let owner = state.board[s]
                .stronghold_owner
                .ok_or("No stronghold at slot")?;
            if owner as usize == p_idx || state.board[s].stronghold_count == 0 {
                return Err("Cannot remove own stronghold".into());
            }
            state.board[s].stronghold_count -= 1;
            if state.board[s].stronghold_count == 0 {
                state.board[s].stronghold_owner = None;
            }
            state.players[owner as usize].strongholds_in_supply += 1;
            flush_pending_refills(state);
            after_purchase_complete(state);
        }

        (TurnPhase::StrongholdAction, Action::PassStronghold) => {
            flush_pending_refills(state);
            after_purchase_complete(state);
        }

        (
            TurnPhase::StrongholdConquest { slot },
            Action::ConquestBuy {
                slot: act_slot,
                double_golds,
            },
        ) => {
            if slot != act_slot {
                return Err("Wrong conquest slot".into());
            }
            let s = slot as usize;
            let cid = state.board[s].card_id.ok_or("Empty conquest slot")?;
            state.conquest_used_this_turn = true;
            // Return all 3 strongholds to supply
            state.players[p_idx].strongholds_in_supply += state.board[s].stronghold_count;
            state.board[s].stronghold_owner = None;
            state.board[s].stronghold_count = 0;
            execute_card_purchase(state, p_idx, cid, Some(s), double_golds, true)?;
        }

        (TurnPhase::StrongholdConquest { .. }, Action::SkipConquest) => {
            state.conquest_used_this_turn = true;
            proceed_to_discard_and_end_turn(state);
        }

        (TurnPhase::DiscardGem, Action::DiscardToken(t)) => {
            if t < 5 {
                let ci = t as usize;
                if state.players[p_idx].gems[ci] == 0 {
                    return Err("Cannot discard 0 gem".into());
                }
                state.players[p_idx].gems[ci] -= 1;
                state.bank_gems[ci] += 1;
            } else if t == 5 {
                if state.players[p_idx].gold == 0 {
                    return Err("Cannot discard 0 gold".into());
                }
                state.players[p_idx].gold -= 1;
                state.bank_gold += 1;
            } else {
                return Err("Invalid token index".into());
            }
            if state.players[p_idx].total_tokens() > MAX_TOKENS {
                state.phase = TurnPhase::DiscardGem;
            } else {
                proceed_to_nobles_cities_and_finish(state);
            }
        }

        (TurnPhase::ChooseNoble, Action::ClaimNoble(idx)) => {
            claim_noble_by_encoded_index(state, p_idx, idx)?;
            finish_turn_after_nobles_or_cities(state);
        }

        (TurnPhase::ChooseCity, Action::ClaimCity(idx)) => {
            let ci = idx as usize;
            if ci >= state.cities.len() {
                return Err("Invalid city index".into());
            }
            let city_id = state.cities.remove(ci);
            state.players[p_idx].claimed_city = Some(city_id);
            finish_turn_after_nobles_or_cities(state);
        }

        (phase, act) => {
            return Err(format!("Illegal action {:?} in phase {:?}", act, phase));
        }
    }

    Ok(())
}

fn execute_card_purchase(
    state: &mut GameState,
    p_idx: usize,
    cid: u8,
    board_slot: Option<usize>,
    double_golds: u8,
    trigger_post_purchase: bool,
) -> Result<(), String> {
    let card = card_by_id(cid);
    let plan = compute_payment(state, p_idx, card, double_golds)
        .ok_or_else(|| format!("Cannot afford card {}", cid))?;

    // Pay gems & gold back to bank
    for c in 0..NUM_COLORS {
        state.players[p_idx].gems[c] -= plan.gems_spent[c];
        state.bank_gems[c] += plan.gems_spent[c];
    }
    state.players[p_idx].gold -= plan.gold_spent;
    state.bank_gold += plan.gold_spent;
    state.players[p_idx].double_gold_cards -= plan.double_golds_spent;

    // Orient O3 Discard-2-Bonuses cost
    if let OrientPower::DiscardBonuses(discard_color) = card.power {
        discard_two_bonuses(&mut state.players[p_idx], discard_color);
    }

    // Clear board slot and mark for refill AFTER Trading Post / Stronghold sub-actions
    if let Some(s) = board_slot {
        state.board[s].card_id = None;
        state.pending_refill_mask |= 1u32 << s;
    }

    grant_card_to_player(state, p_idx, cid);
    enter_orient_effect_or_finish(state, p_idx, card, trigger_post_purchase);
    Ok(())
}

fn grant_card_to_player(state: &mut GameState, p_idx: usize, cid: u8) {
    let card = card_by_id(cid);
    let pl = &mut state.players[p_idx];
    if card.power == OrientPower::DoubleGold {
        pl.double_gold_cards += 1;
        // DoubleGold vouchers are temporary and discarded on use; still count as bought card for stats until spent
        return;
    }
    pl.purchased.push(cid);
    pl.card_and_noble_points = pl.card_and_noble_points.saturating_add(card.points);
    if let Some(col) = card.bonus_color {
        pl.bonuses[col as usize] = pl.bonuses[col as usize].saturating_add(card.bonus_count);
    }
}

fn discard_two_bonuses(pl: &mut PlayerState, color: Color) {
    let ci = color as usize;
    pl.bonuses[ci] = pl.bonuses[ci].saturating_sub(2);
    // Remove lowest-point cards of that color totaling >= 2 bonuses to keep purchased/points consistent
    let mut removed_bonuses: u8 = 0;
    while removed_bonuses < 2 {
        let best_pos = pl
            .purchased
            .iter()
            .enumerate()
            .filter(|(_, &cid)| card_by_id(cid).bonus_color == Some(color))
            .min_by_key(|(_, &cid)| card_by_id(cid).points)
            .map(|(idx, _)| idx);
        if let Some(pos) = best_pos {
            let cid = pl.purchased.remove(pos);
            let c = card_by_id(cid);
            pl.card_and_noble_points = pl.card_and_noble_points.saturating_sub(c.points);
            removed_bonuses += c.bonus_count;
        } else {
            break;
        }
    }
}

fn enter_orient_effect_or_finish(
    state: &mut GameState,
    p_idx: usize,
    card: &Card,
    from_purchase_triggers: bool,
) {
    match card.power {
        OrientPower::Satchel => {
            if state.players[p_idx].total_bonuses() > 0 {
                state.phase = TurnPhase::OrientPairSatchel {
                    pending_cascade_tier: None,
                    from_purchase_triggers,
                };
                return;
            }
        }
        OrientPower::SatchelCascade1 => {
            if state.players[p_idx].total_bonuses() > 0 {
                state.phase = TurnPhase::OrientPairSatchel {
                    pending_cascade_tier: Some(0),
                    from_purchase_triggers,
                };
                return;
            } else if has_cascade_target(state, p_idx, 0) {
                // Take the free Tier 1 card first, then pair satchel onto it!
                state.phase = TurnPhase::OrientCascade {
                    tier: 0,
                    need_satchel_after: true,
                    from_purchase_triggers,
                };
                return;
            }
        }
        OrientPower::Cascade2 => {
            if has_cascade_target(state, p_idx, 1) {
                state.phase = TurnPhase::OrientCascade {
                    tier: 1,
                    need_satchel_after: false,
                    from_purchase_triggers,
                };
                return;
            }
        }
        OrientPower::ReserveNoble => {
            if !state.nobles.is_empty() {
                state.phase = TurnPhase::OrientReserveNoble {
                    from_purchase_triggers,
                };
                return;
            }
        }
        _ => {}
    }
    after_orient_effects(state, from_purchase_triggers);
}

fn has_cascade_target(state: &GameState, p_idx: usize, tier: u8) -> bool {
    let start = (tier as usize) * MAX_SLOTS_PER_TIER;
    let end = start
        + if state.expansions.orient {
            MAX_SLOTS_PER_TIER
        } else {
            BASE_SLOTS_PER_TIER
        };
    for slot in start..end {
        if let Some(cid) = state.board[slot].card_id {
            if let Some(owner) = state.board[slot].stronghold_owner {
                if owner as usize != p_idx {
                    continue;
                }
            }
            let c = card_by_id(cid);
            if c.power == OrientPower::Satchel && state.players[p_idx].total_bonuses() == 0 {
                continue;
            }
            return true;
        }
    }
    false
}

fn after_orient_effects(state: &mut GameState, from_purchase_triggers: bool) {
    if !from_purchase_triggers {
        flush_pending_refills(state);
        after_purchase_complete(state);
        return;
    }

    let has_tp0 = state.expansions.trading_posts
        && ((state.tp_mask_at_turn_start & (1 << (TradingPost::ExtraGemOnBuy as u8))) != 0);
    let any_gem_in_bank = state.bank_gems.iter().any(|&g| g > 0);
    let need_stronghold = state.expansions.strongholds;

    if has_tp0 && any_gem_in_bank {
        state.phase = TurnPhase::TpBonusGemOnBuy {
            need_stronghold_after: need_stronghold,
        };
        return;
    }

    if need_stronghold {
        state.phase = TurnPhase::StrongholdAction;
        return;
    }

    flush_pending_refills(state);
    after_purchase_complete(state);
}

fn flush_pending_refills(state: &mut GameState) {
    let mask = state.pending_refill_mask;
    if mask == 0 {
        return;
    }
    state.pending_refill_mask = 0;
    for slot in 0..TOTAL_BOARD_SLOTS {
        if (mask & (1u32 << slot)) != 0 && state.board[slot].card_id.is_none() {
            refill_slot(state, slot);
        }
    }
}

fn refill_slot(state: &mut GameState, slot: usize) {
    let tier = slot / MAX_SLOTS_PER_TIER;
    let pos = slot % MAX_SLOTS_PER_TIER;
    let deck_idx = if pos >= BASE_SLOTS_PER_TIER {
        3 + tier
    } else {
        tier
    };
    state.board[slot].card_id = state.decks[deck_idx].pop();
}

fn after_main_non_buy_action(state: &mut GameState) {
    // Check Strongholds Conquest (3 strongholds on a card -> optional immediate buy!)
    if state.expansions.strongholds && !state.conquest_used_this_turn {
        if let Some(slot) = find_conquest_slot(state, state.current_player) {
            state.phase = TurnPhase::StrongholdConquest { slot };
            return;
        }
    }
    proceed_to_discard_and_end_turn(state);
}

fn after_purchase_complete(state: &mut GameState) {
    if state.expansions.strongholds && !state.conquest_used_this_turn {
        if let Some(slot) = find_conquest_slot(state, state.current_player) {
            state.phase = TurnPhase::StrongholdConquest { slot };
            return;
        }
    }
    proceed_to_discard_and_end_turn(state);
}

fn find_conquest_slot(state: &GameState, p_idx: usize) -> Option<u8> {
    for slot in 0..TOTAL_BOARD_SLOTS {
        if state.board[slot].stronghold_owner == Some(p_idx as u8)
            && state.board[slot].stronghold_count == 3
        {
            if let Some(cid) = state.board[slot].card_id {
                let card = card_by_id(cid);
                if !legal_double_gold_choices(state, p_idx, card).is_empty() {
                    return Some(slot as u8);
                }
            }
        }
    }
    None
}

fn proceed_to_discard_and_end_turn(state: &mut GameState) {
    if state.players[state.current_player].total_tokens() > MAX_TOKENS {
        state.phase = TurnPhase::DiscardGem;
    } else {
        proceed_to_nobles_cities_and_finish(state);
    }
}

/// Encoded noble indices: 0..board_nobles.len() are table nobles;
/// 100 + i are the player's own Orient-reserved nobles.
fn qualifying_nobles(state: &GameState, p_idx: usize) -> Vec<u8> {
    if state.expansions.cities {
        return Vec::new();
    }
    let bonuses = &state.players[p_idx].bonuses;
    let mut out = Vec::new();
    for (i, &nid) in state.nobles.iter().enumerate() {
        let n = noble_by_id(nid);
        if (0..NUM_COLORS).all(|c| bonuses[c] >= n.req[c]) {
            out.push(i as u8);
        }
    }
    for (i, &nid) in state.players[p_idx].reserved_nobles.iter().enumerate() {
        let n = noble_by_id(nid);
        if (0..NUM_COLORS).all(|c| bonuses[c] >= n.req[c]) {
            out.push(100 + i as u8);
        }
    }
    out
}

fn claim_noble_by_encoded_index(
    state: &mut GameState,
    p_idx: usize,
    encoded: u8,
) -> Result<(), String> {
    let nid = if encoded >= 100 {
        let ri = (encoded - 100) as usize;
        if ri >= state.players[p_idx].reserved_nobles.len() {
            return Err("Invalid reserved noble".into());
        }
        state.players[p_idx].reserved_nobles.remove(ri)
    } else {
        let bi = encoded as usize;
        if bi >= state.nobles.len() {
            return Err("Invalid table noble".into());
        }
        state.nobles.remove(bi)
    };
    let n = noble_by_id(nid);
    state.players[p_idx].nobles.push(nid);
    state.players[p_idx].card_and_noble_points =
        state.players[p_idx].card_and_noble_points.saturating_add(n.points);
    Ok(())
}

fn qualifying_cities(state: &GameState, p_idx: usize) -> Vec<u8> {
    if !state.expansions.cities || state.players[p_idx].claimed_city.is_some() {
        return Vec::new();
    }
    let pl = &state.players[p_idx];
    let pts = pl.total_points();
    let mut out = Vec::new();
    for (i, &cid) in state.cities.iter().enumerate() {
        if city_by_id(cid).is_satisfied(pts, &pl.bonuses) {
            out.push(i as u8);
        }
    }
    out
}

fn proceed_to_nobles_cities_and_finish(state: &mut GameState) {
    let p_idx = state.current_player;

    if state.expansions.cities {
        // Trading Posts unlock BEFORE city check so Trading Post prestige points count toward Cities!
        if state.expansions.trading_posts {
            unlock_trading_posts(state, p_idx);
        }
        let qual = qualifying_cities(state, p_idx);
        if qual.len() == 1 {
            let cid = state.cities.remove(qual[0] as usize);
            state.players[p_idx].claimed_city = Some(cid);
            finish_turn_after_nobles_or_cities(state);
        } else if qual.len() > 1 {
            state.phase = TurnPhase::ChooseCity;
        } else {
            finish_turn_after_nobles_or_cities(state);
        }
    } else {
        let qual = qualifying_nobles(state, p_idx);
        if qual.len() == 1 {
            let _ = claim_noble_by_encoded_index(state, p_idx, qual[0]);
            finish_turn_after_nobles_or_cities(state);
        } else if qual.len() > 1 {
            state.phase = TurnPhase::ChooseNoble;
        } else {
            finish_turn_after_nobles_or_cities(state);
        }
    }
}

fn unlock_trading_posts(state: &mut GameState, p_idx: usize) {
    let cities_on = state.expansions.cities;
    let pl = &mut state.players[p_idx];
    let b = pl.bonuses;

    // Power 0: 3 Red + 1 White
    if b[Color::Red as usize] >= 3 && b[Color::White as usize] >= 1 {
        pl.trading_posts_mask |= 1 << (TradingPost::ExtraGemOnBuy as u8);
    }
    // Power 1: 2 White
    if b[Color::White as usize] >= 2 {
        pl.trading_posts_mask |= 1 << (TradingPost::ExtraGemOnTake2 as u8);
    }
    // Power 2: 3 Blue + 1 Black
    if b[Color::Blue as usize] >= 3 && b[Color::Black as usize] >= 1 {
        pl.trading_posts_mask |= 1 << (TradingPost::GoldWorthTwo as u8);
    }
    // Power 3: 5 Green + 1 Noble (or 5 Green + 10 pts if Cities replaces Nobles)
    let noble_or_city_cond = if cities_on {
        pl.card_and_noble_points >= 10
    } else {
        !pl.nobles.is_empty()
    };
    if b[Color::Green as usize] >= 5 && noble_or_city_cond {
        pl.trading_posts_mask |= 1 << (TradingPost::FivePoints as u8);
    }
    // Power 4: 3 Black
    if b[Color::Black as usize] >= 3 {
        pl.trading_posts_mask |= 1 << (TradingPost::PointsPerCoat as u8);
    }
}

fn finish_turn_after_nobles_or_cities(state: &mut GameState) {
    let p_idx = state.current_player;

    // Check Trading Posts unlocks (for non-Cities games, after Noble visits so Power #3 sees a newly acquired Noble!)
    if state.expansions.trading_posts && !state.expansions.cities {
        unlock_trading_posts(state, p_idx);
    }

    // Check endgame trigger
    if state.expansions.cities {
        if state.players[p_idx].claimed_city.is_some() {
            state.final_round = true;
        }
    } else if state.players[p_idx].total_points() >= STANDARD_WIN_POINTS {
        state.final_round = true;
    }

    // Advance turn
    state.turn_number += 1;
    state.conquest_used_this_turn = false;
    state.current_player = (state.current_player + 1) % NUM_PLAYERS;
    if state.current_player == 0 {
        state.round += 1;
        if state.final_round {
            state.phase = TurnPhase::GameOver;
            return;
        }
    }

    // Safety cap to prevent degenerate pass loops in weird synthetic states
    if state.round > 90 {
        state.phase = TurnPhase::GameOver;
        return;
    }

    state.tp_mask_at_turn_start = state.players[state.current_player].trading_posts_mask;
    state.phase = TurnPhase::MainAction;
}
