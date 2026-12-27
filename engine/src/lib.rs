pub mod codec;
pub mod data;
pub mod eval;
pub mod json;
pub mod rng;
pub mod rules;
pub mod server;
pub mod solver;
pub mod state;
pub mod types;

#[cfg(test)]
mod tests {
    use crate::data::{ALL_CARDS, ALL_CITIES, ALL_NOBLES};
    use crate::eval::{encode_features, FEATURE_DIM};
    use crate::rng::Rng;
    use crate::rules::{apply_action, compute_payment, legal_actions};
    use crate::solver::hybrid::{solve_hybrid, SolveConfig};
    use crate::state::GameState;
    use crate::types::{Action, Color, ExpansionConfig, TradingPost, TurnPhase};

    #[test]
    fn card_database_counts_and_symmetry() {
        assert_eq!(ALL_CARDS.len(), 120);
        assert_eq!(ALL_NOBLES.len(), 10);
        assert_eq!(ALL_CITIES.len(), 14);
        assert_eq!(ALL_CARDS.iter().filter(|c| !c.is_orient && c.tier == 0).count(), 40);
        assert_eq!(ALL_CARDS.iter().filter(|c| !c.is_orient && c.tier == 1).count(), 30);
        assert_eq!(ALL_CARDS.iter().filter(|c| !c.is_orient && c.tier == 2).count(), 20);
        assert_eq!(ALL_CARDS.iter().filter(|c| c.is_orient && c.tier == 0).count(), 10);
        assert_eq!(ALL_CARDS.iter().filter(|c| c.is_orient && c.tier == 1).count(), 10);
        assert_eq!(ALL_CARDS.iter().filter(|c| c.is_orient && c.tier == 2).count(), 10);
    }

    #[test]
    fn play_random_games_across_all_expansion_combos() {
        let configs = [
            ExpansionConfig::default(),
            ExpansionConfig { cities: true, ..Default::default() },
            ExpansionConfig { trading_posts: true, ..Default::default() },
            ExpansionConfig { orient: true, ..Default::default() },
            ExpansionConfig { strongholds: true, ..Default::default() },
            ExpansionConfig { orient: true, trading_posts: true, ..Default::default() },
            ExpansionConfig { cities: true, strongholds: true, ..Default::default() },
            ExpansionConfig::all(),
        ];

        for (ci, &cfg) in configs.iter().enumerate() {
            let mut rng = Rng::from_seed(1000 + ci as u64);
            let mut state = GameState::new(cfg, 42 + ci as u64);
            let mut steps = 0usize;
            while !state.is_terminal() && steps < 4000 {
                let acts = legal_actions(&state);
                assert!(!acts.is_empty(), "No legal actions for {:?} in phase {:?}", cfg, state.phase);
                let buy_acts: Vec<Action> = acts
                    .iter()
                    .copied()
                    .filter(|a| matches!(a, Action::BuyVisible { .. } | Action::BuyReserved { .. } | Action::ConquestBuy { .. }))
                    .collect();
                let chosen = if !buy_acts.is_empty() && rng.gen_range(10) < 8 {
                    buy_acts[rng.gen_range(buy_acts.len())]
                } else {
                    acts[rng.gen_range(acts.len())]
                };
                apply_action(&mut state, chosen).expect("Legal action failed");
                steps += 1;
            }
            assert!(state.is_terminal(), "Game did not terminate for {:?} (round {})", cfg, state.round);
            let payoffs = state.terminal_payoffs();
            let sum: f64 = payoffs.iter().sum();
            assert!((sum - 1.0).abs() < 1e-6, "Payoffs must sum to 1.0: {:?}", payoffs);
        }
    }

    #[test]
    fn trading_posts_gold_worth_two_and_extra_gem_rules() {
        let mut s = GameState::new(
            ExpansionConfig { trading_posts: true, ..Default::default() },
            7,
        );
        s.players[0].trading_posts_mask = (1 << (TradingPost::GoldWorthTwo as u8))
            | (1 << (TradingPost::ExtraGemOnTake2 as u8));
        s.tp_mask_at_turn_start = s.players[0].trading_posts_mask;
        s.players[0].gold = 2;
        s.players[0].gems = [0, 0, 0, 0, 0];

        let card0 = &ALL_CARDS[0];
        let plan = compute_payment(&s, 0, card0, 0).expect("2 golds should pay 4 green");
        assert_eq!(plan.gold_spent, 2);

        apply_action(&mut s, Action::TakeTwo(0)).unwrap();
        assert!(matches!(s.phase, TurnPhase::TpBonusGemOnTake2 { excluded: 0 }));
        apply_action(&mut s, Action::TakeBonusGem(1)).unwrap();
        assert_eq!(s.players[0].gems[0], 2);
        assert_eq!(s.players[0].gems[1], 1);
        assert_eq!(s.current_player, 1);
    }

    #[test]
    fn strongholds_occupation_and_conquest() {
        let mut s = GameState::preset("strongholds_conquest", 99);
        s.current_player = 1;
        let acts_p1 = legal_actions(&s);
        assert!(!acts_p1.iter().any(|a| matches!(a, Action::ReserveVisible(12) | Action::BuyVisible { slot: 12, .. })));

        s.current_player = 0;
        s.board[0].card_id = Some(30);
        s.players[0].gems = [5, 5, 5, 5, 5];
        apply_action(&mut s, Action::BuyVisible { slot: 0, double_golds: 0 }).unwrap();
        assert_eq!(s.phase, TurnPhase::StrongholdAction);
        apply_action(&mut s, Action::PlaceStronghold(12)).unwrap();
        assert_eq!(s.phase, TurnPhase::StrongholdConquest { slot: 12 });
    }

    #[test]
    fn orient_satchel_cascade_and_discard_bonuses() {
        let mut s = GameState::preset("orient_cascade", 11);
        assert_eq!(s.board[16].card_id, Some(110));
        assert!(s.players[0].bonuses[Color::Blue as usize] >= 2);
        let blue_before = s.players[0].bonuses[Color::Blue as usize];
        apply_action(&mut s, Action::BuyVisible { slot: 16, double_golds: 0 }).unwrap();
        assert_eq!(s.players[0].bonuses[Color::Blue as usize], blue_before - 2);
    }

    #[test]
    fn determinization_preserves_observer_knowledge_and_card_conservation() {
        let mut s = GameState::new(ExpansionConfig::all(), 123);
        s.current_player = 1;
        apply_action(&mut s, Action::ReserveDeck(0)).unwrap();
        let mut rng = Rng::from_seed(555);
        let det = s.determinize_for_player(0, &mut rng);
        assert_eq!(det.players[1].reserved.len(), 1);
        assert!(!det.players[1].reserved[0].is_public);
        assert_eq!(det.decks[0].len(), s.decks[0].len());
    }

    #[test]
    fn hybrid_solver_runs_across_all_presets_and_produces_valid_gto() {
        let presets = [
            "base_opening",
            "all_expansions",
            "orient_cascade",
            "trading_posts_synergy",
            "strongholds_conquest",
            "cities_endgame",
            "exact_endgame",
        ];
        for p in presets {
            let state = GameState::preset(p, 42);
            let feats = encode_features(&state);
            assert_eq!(feats.len(), FEATURE_DIM);
            assert!(feats.iter().all(|v| v.is_finite()));

            let cfg = SolveConfig {
                simulations: 200,
                cfr_iterations: 120,
                threads: 2,
                use_endgame_solver: true,
                seed: 42,
            };
            let report = solve_hybrid(&state, None, &cfg);
            assert!(!report.moves.is_empty(), "No moves returned for preset {}", p);
            let freq_sum: f64 = report.moves.iter().map(|m| m.gto_frequency).sum();
            assert!(
                (freq_sum - 1.0).abs() < 1e-4,
                "GTO frequencies should sum to 1.0 for {} (got {})",
                p,
                freq_sum
            );
            let eq_sum: f64 = report.root_equity.iter().sum();
            assert!(
                (eq_sum - 1.0).abs() < 1e-4,
                "Root equity should sum to 1.0 for {} (got {})",
                p,
                eq_sum
            );
        }
    }

    #[test]
    fn hybrid_solver_is_invariant_to_unseen_deck_order() {
        let mut s1 = GameState::new(ExpansionConfig::default(), 42_000_001);
        let mut s2 = s1.clone();
        for d in 0..3 {
            s2.decks[d].reverse();
        }
        // Also test when an opponent holds a blind-reserved card (hidden from P1)
        s1.current_player = 1;
        s2.current_player = 1;
        apply_action(&mut s1, Action::ReserveDeck(2)).unwrap();
        apply_action(&mut s2, Action::ReserveDeck(2)).unwrap();
        s1.current_player = 0;
        s2.current_player = 0;

        let cfg = SolveConfig {
            simulations: 160,
            cfr_iterations: 120,
            threads: 1,
            use_endgame_solver: true,
            seed: 98765,
        };
        let r1 = solve_hybrid(&s1, None, &cfg);
        let r2 = solve_hybrid(&s2, None, &cfg);
        assert_eq!(r1.best_action(), r2.best_action(), "Unseen deck order leaked into best action!");
        for p in 0..4 {
            assert!(
                (r1.root_equity[p] - r2.root_equity[p]).abs() < 1e-9,
                "Unseen deck order leaked into root equity: {:?} vs {:?}",
                r1.root_equity,
                r2.root_equity
            );
        }
    }

    #[test]
    fn endgame_tiebreak_prefers_fewer_purchased_cards() {
        use crate::eval::raw_player_scores;
        let mut s = GameState::new(ExpansionConfig::default(), 77);
        s.round = 24;
        s.final_round = true;
        s.current_player = 2; // Neutral active player so neither P1 nor P2 gets tempo bonus
        s.nobles.clear();
        // Both P1 and P2 at 15 VP, but P1 has 8 cards and P2 has 12 cards
        s.players[0].purchased = vec![75, 76, 77, 50, 0, 1, 2, 3]; // 8 cards
        s.players[0].card_and_noble_points = 15;
        s.players[0].bonuses = [2, 2, 2, 2, 0];

        s.players[1].purchased = vec![75, 76, 77, 50, 0, 1, 2, 3, 5, 6, 7, 8]; // 12 cards
        s.players[1].card_and_noble_points = 15;
        s.players[1].bonuses = [3, 3, 3, 3, 0];

        let scores = raw_player_scores(&s);
        assert!(
            scores[0] > scores[1] + 2.5,
            "Endgame cutoff eval must strongly favor 8-card leader over 12-card tied leader: {:?}",
            scores
        );
    }

    #[test]
    fn noble_completion_prior_boosts_winning_zero_vp_card() {
        use crate::eval::heuristic_action_priors;
        let mut s = GameState::new(ExpansionConfig::default(), 99);
        s.round = 20;
        s.nobles = vec![0]; // 4W + 4U -> 3 VP
        s.players[0].card_and_noble_points = 12;
        s.players[0].bonuses = [3, 4, 0, 0, 0]; // 1 White short of Noble 0!
        s.players[0].gems = [3, 3, 3, 3, 3];
        s.board[0].card_id = Some(10); // T1 White 0VP (completes Noble -> 15 VP!)
        s.board[1].card_id = Some(11); // T1 Blue 0VP (does NOT complete Noble)
        let legal = legal_actions(&s);
        let priors = heuristic_action_priors(&s, &legal);
        let p_win = legal
            .iter()
            .position(|&a| matches!(a, Action::BuyVisible { slot: 0, .. }))
            .map(|i| priors[i])
            .unwrap();
        let p_other = legal
            .iter()
            .position(|&a| matches!(a, Action::BuyVisible { slot: 1, .. }))
            .map(|i| priors[i])
            .unwrap();
        assert!(
            p_win > p_other * 3.0,
            "Noble-winning 0-VP buy should strongly outrank non-noble 0-VP buy: {} vs {}",
            p_win,
            p_other
        );
    }
}
