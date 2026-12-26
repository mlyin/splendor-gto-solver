use crate::types::{Card, City, Color, Noble, OrientPower};

/// Complete canonical database of:
/// - 90 Base Development Cards (40 T1, 30 T2, 20 T3)
/// - 30 Orient Expansion Cards (10 O1, 10 O2, 10 O3)
/// Total = 120 cards indexed directly by `card.id` (0..120).
/// Cost order everywhere: [White, Blue, Green, Red, Black].
pub const ALL_CARDS: [Card; 120] = [
    // ======================== BASE TIER 1 (40 cards, ids 0..40) ========================
    // 1 pt, cost 4
    c_base(0, 0, Color::White, 1, [0, 0, 4, 0, 0]),
    c_base(1, 0, Color::Blue, 1, [0, 0, 0, 4, 0]),
    c_base(2, 0, Color::Green, 1, [0, 0, 0, 0, 4]),
    c_base(3, 0, Color::Red, 1, [4, 0, 0, 0, 0]),
    c_base(4, 0, Color::Black, 1, [0, 4, 0, 0, 0]),
    // 0 pt, cost 3+1+1
    c_base(5, 0, Color::White, 0, [3, 1, 0, 0, 1]),
    c_base(6, 0, Color::Blue, 0, [0, 1, 3, 1, 0]),
    c_base(7, 0, Color::Green, 0, [1, 3, 1, 0, 0]),
    c_base(8, 0, Color::Red, 0, [1, 0, 0, 1, 3]),
    c_base(9, 0, Color::Black, 0, [0, 0, 1, 3, 1]),
    // 0 pt, cost 3
    c_base(10, 0, Color::White, 0, [0, 3, 0, 0, 0]),
    c_base(11, 0, Color::Blue, 0, [0, 0, 0, 0, 3]),
    c_base(12, 0, Color::Green, 0, [0, 0, 0, 3, 0]),
    c_base(13, 0, Color::Red, 0, [3, 0, 0, 0, 0]),
    c_base(14, 0, Color::Black, 0, [0, 0, 3, 0, 0]),
    // 0 pt, cost 2+2+1
    c_base(15, 0, Color::White, 0, [0, 2, 2, 0, 1]),
    c_base(16, 0, Color::Blue, 0, [1, 0, 2, 2, 0]),
    c_base(17, 0, Color::Green, 0, [0, 1, 0, 2, 2]),
    c_base(18, 0, Color::Red, 0, [2, 0, 1, 0, 2]),
    c_base(19, 0, Color::Black, 0, [2, 2, 0, 1, 0]),
    // 0 pt, cost 2+2
    c_base(20, 0, Color::White, 0, [0, 2, 0, 0, 2]),
    c_base(21, 0, Color::Blue, 0, [0, 0, 2, 0, 2]),
    c_base(22, 0, Color::Green, 0, [0, 2, 0, 2, 0]),
    c_base(23, 0, Color::Red, 0, [2, 0, 0, 2, 0]),
    c_base(24, 0, Color::Black, 0, [2, 0, 2, 0, 0]),
    // 0 pt, cost 2+1+1+1
    c_base(25, 0, Color::White, 0, [0, 1, 2, 1, 1]),
    c_base(26, 0, Color::Blue, 0, [1, 0, 1, 2, 1]),
    c_base(27, 0, Color::Green, 0, [1, 1, 0, 1, 2]),
    c_base(28, 0, Color::Red, 0, [2, 1, 1, 0, 1]),
    c_base(29, 0, Color::Black, 0, [1, 2, 1, 1, 0]),
    // 0 pt, cost 2+1
    c_base(30, 0, Color::White, 0, [0, 0, 0, 2, 1]),
    c_base(31, 0, Color::Blue, 0, [1, 0, 0, 0, 2]),
    c_base(32, 0, Color::Green, 0, [2, 1, 0, 0, 0]),
    c_base(33, 0, Color::Red, 0, [0, 2, 1, 0, 0]),
    c_base(34, 0, Color::Black, 0, [0, 0, 2, 1, 0]),
    // 0 pt, cost 1+1+1+1
    c_base(35, 0, Color::White, 0, [0, 1, 1, 1, 1]),
    c_base(36, 0, Color::Blue, 0, [1, 0, 1, 1, 1]),
    c_base(37, 0, Color::Green, 0, [1, 1, 0, 1, 1]),
    c_base(38, 0, Color::Red, 0, [1, 1, 1, 0, 1]),
    c_base(39, 0, Color::Black, 0, [1, 1, 1, 1, 0]),

    // ======================== BASE TIER 2 (30 cards, ids 40..70) ========================
    // 1 pt, cost 3+2+2
    c_base(40, 1, Color::White, 1, [0, 0, 3, 2, 2]),
    c_base(41, 1, Color::Blue, 1, [0, 2, 2, 3, 0]),
    c_base(42, 1, Color::Green, 1, [2, 3, 0, 0, 2]),
    c_base(43, 1, Color::Red, 1, [2, 0, 0, 2, 3]),
    c_base(44, 1, Color::Black, 1, [3, 2, 2, 0, 0]),
    // 1 pt, cost 3+3+2
    c_base(45, 1, Color::White, 1, [2, 3, 0, 3, 0]),
    c_base(46, 1, Color::Blue, 1, [0, 2, 3, 0, 3]),
    c_base(47, 1, Color::Green, 1, [3, 0, 2, 3, 0]),
    c_base(48, 1, Color::Red, 1, [0, 3, 0, 2, 3]),
    c_base(49, 1, Color::Black, 1, [3, 0, 3, 0, 2]),
    // 3 pt, cost 6
    c_base(50, 1, Color::White, 3, [6, 0, 0, 0, 0]),
    c_base(51, 1, Color::Blue, 3, [0, 6, 0, 0, 0]),
    c_base(52, 1, Color::Green, 3, [0, 0, 6, 0, 0]),
    c_base(53, 1, Color::Red, 3, [0, 0, 0, 6, 0]),
    c_base(54, 1, Color::Black, 3, [0, 0, 0, 0, 6]),
    // 2 pt, cost 4+2+1
    c_base(55, 1, Color::White, 2, [0, 0, 1, 4, 2]),
    c_base(56, 1, Color::Blue, 2, [2, 0, 0, 1, 4]),
    c_base(57, 1, Color::Green, 2, [4, 2, 0, 0, 1]),
    c_base(58, 1, Color::Red, 2, [1, 4, 2, 0, 0]),
    c_base(59, 1, Color::Black, 2, [0, 1, 4, 2, 0]),
    // 2 pt, cost 5
    c_base(60, 1, Color::White, 2, [0, 0, 0, 5, 0]),
    c_base(61, 1, Color::Blue, 2, [0, 5, 0, 0, 0]),
    c_base(62, 1, Color::Green, 2, [0, 0, 5, 0, 0]),
    c_base(63, 1, Color::Red, 2, [0, 0, 0, 0, 5]),
    c_base(64, 1, Color::Black, 2, [5, 0, 0, 0, 0]),
    // 2 pt, cost 5+3
    c_base(65, 1, Color::White, 2, [0, 0, 0, 5, 3]),
    c_base(66, 1, Color::Blue, 2, [5, 3, 0, 0, 0]),
    c_base(67, 1, Color::Green, 2, [0, 5, 3, 0, 0]),
    c_base(68, 1, Color::Red, 2, [3, 0, 0, 0, 5]),
    c_base(69, 1, Color::Black, 2, [0, 0, 5, 3, 0]),

    // ======================== BASE TIER 3 (20 cards, ids 70..90) ========================
    // 3 pt, cost 5+3+3+3
    c_base(70, 2, Color::White, 3, [0, 3, 3, 5, 3]),
    c_base(71, 2, Color::Blue, 3, [3, 0, 3, 3, 5]),
    c_base(72, 2, Color::Green, 3, [5, 3, 0, 3, 3]),
    c_base(73, 2, Color::Red, 3, [3, 5, 3, 0, 3]),
    c_base(74, 2, Color::Black, 3, [3, 3, 5, 3, 0]),
    // 4 pt, cost 7
    c_base(75, 2, Color::White, 4, [0, 0, 0, 0, 7]),
    c_base(76, 2, Color::Blue, 4, [7, 0, 0, 0, 0]),
    c_base(77, 2, Color::Green, 4, [0, 7, 0, 0, 0]),
    c_base(78, 2, Color::Red, 4, [0, 0, 7, 0, 0]),
    c_base(79, 2, Color::Black, 4, [0, 0, 0, 7, 0]),
    // 4 pt, cost 6+3+3
    c_base(80, 2, Color::White, 4, [3, 0, 0, 3, 6]),
    c_base(81, 2, Color::Blue, 4, [6, 3, 0, 0, 3]),
    c_base(82, 2, Color::Green, 4, [3, 6, 3, 0, 0]),
    c_base(83, 2, Color::Red, 4, [0, 3, 6, 3, 0]),
    c_base(84, 2, Color::Black, 4, [0, 0, 3, 6, 3]),
    // 5 pt, cost 7+3
    c_base(85, 2, Color::White, 5, [3, 0, 0, 0, 7]),
    c_base(86, 2, Color::Blue, 5, [7, 3, 0, 0, 0]),
    c_base(87, 2, Color::Green, 5, [0, 7, 3, 0, 0]),
    c_base(88, 2, Color::Red, 5, [0, 0, 7, 3, 0]),
    c_base(89, 2, Color::Black, 5, [0, 0, 0, 7, 3]),

    // ======================== ORIENT TIER 1 (10 cards, ids 90..100) ========================
    // 5 Satchel cards (pair under existing bonus)
    c_orient(90, 0, None, 1, 0, [0, 2, 0, 3, 0], OrientPower::Satchel),
    c_orient(91, 0, None, 1, 0, [3, 0, 0, 2, 0], OrientPower::Satchel),
    c_orient(92, 0, None, 1, 0, [0, 3, 2, 0, 0], OrientPower::Satchel),
    c_orient(93, 0, None, 1, 0, [0, 0, 3, 0, 2], OrientPower::Satchel),
    c_orient(94, 0, None, 1, 0, [2, 0, 0, 0, 3], OrientPower::Satchel),
    // 5 Double-Gold voucher cards (worth 2 wilds in one buy)
    c_orient(95, 0, None, 0, 0, [0, 0, 0, 3, 0], OrientPower::DoubleGold),
    c_orient(96, 0, None, 0, 0, [0, 0, 3, 0, 0], OrientPower::DoubleGold),
    c_orient(97, 0, None, 0, 0, [0, 3, 0, 0, 0], OrientPower::DoubleGold),
    c_orient(98, 0, None, 0, 0, [3, 0, 0, 0, 0], OrientPower::DoubleGold),
    c_orient(99, 0, None, 0, 0, [0, 0, 0, 0, 3], OrientPower::DoubleGold),

    // ======================== ORIENT TIER 2 (10 cards, ids 100..110) ========================
    // 5 Double-Bonus cards
    c_orient(100, 1, Some(Color::Blue), 2, 0, [3, 0, 0, 0, 4], OrientPower::DoubleBonus),
    c_orient(101, 1, Some(Color::White), 2, 0, [0, 4, 3, 0, 0], OrientPower::DoubleBonus),
    c_orient(102, 1, Some(Color::Green), 2, 0, [4, 0, 0, 3, 0], OrientPower::DoubleBonus),
    c_orient(103, 1, Some(Color::Red), 2, 0, [0, 0, 4, 0, 3], OrientPower::DoubleBonus),
    c_orient(104, 1, Some(Color::Black), 2, 0, [0, 3, 0, 4, 0], OrientPower::DoubleBonus),
    // 3 Reserve-a-Noble cards (1 pt, 1 bonus)
    c_orient(105, 1, Some(Color::White), 1, 1, [0, 2, 2, 2, 2], OrientPower::ReserveNoble),
    c_orient(106, 1, Some(Color::Green), 1, 1, [2, 2, 0, 2, 2], OrientPower::ReserveNoble),
    c_orient(107, 1, Some(Color::Red), 1, 1, [2, 2, 2, 0, 2], OrientPower::ReserveNoble),
    // 2 Satchel + Free Tier 1 Cascade cards
    c_orient(108, 1, None, 1, 0, [0, 0, 4, 3, 1], OrientPower::SatchelCascade1),
    c_orient(109, 1, None, 1, 0, [4, 3, 0, 0, 1], OrientPower::SatchelCascade1),

    // ======================== ORIENT TIER 3 (10 cards, ids 110..120) ========================
    // 5 Discard-2-Bonuses cards (3 pts, 1 bonus)
    c_orient(110, 2, Some(Color::Green), 1, 3, [0, 0, 0, 0, 0], OrientPower::DiscardBonuses(Color::Blue)),
    c_orient(111, 2, Some(Color::Black), 1, 3, [0, 0, 0, 0, 0], OrientPower::DiscardBonuses(Color::Red)),
    c_orient(112, 2, Some(Color::Red), 1, 3, [0, 0, 0, 0, 0], OrientPower::DiscardBonuses(Color::Green)),
    c_orient(113, 2, Some(Color::White), 1, 3, [0, 0, 0, 0, 0], OrientPower::DiscardBonuses(Color::Black)),
    c_orient(114, 2, Some(Color::Blue), 1, 3, [0, 0, 0, 0, 0], OrientPower::DiscardBonuses(Color::White)),
    // 5 Free Tier 2 Cascade cards (0 pts, 1 bonus)
    c_orient(115, 2, Some(Color::White), 1, 0, [1, 6, 3, 0, 0], OrientPower::Cascade2),
    c_orient(116, 2, Some(Color::Blue), 1, 0, [0, 1, 6, 3, 0], OrientPower::Cascade2),
    c_orient(117, 2, Some(Color::Green), 1, 0, [0, 0, 1, 6, 3], OrientPower::Cascade2),
    c_orient(118, 2, Some(Color::Red), 1, 0, [3, 0, 0, 1, 6], OrientPower::Cascade2),
    c_orient(119, 2, Some(Color::Black), 1, 0, [6, 3, 0, 0, 1], OrientPower::Cascade2),
];

const fn c_base(id: u8, tier: u8, bonus: Color, points: u8, cost: [u8; 5]) -> Card {
    Card {
        id,
        tier,
        is_orient: false,
        bonus_color: Some(bonus),
        bonus_count: 1,
        points,
        cost,
        power: OrientPower::None,
    }
}

const fn c_orient(
    id: u8,
    tier: u8,
    bonus_color: Option<Color>,
    bonus_count: u8,
    points: u8,
    cost: [u8; 5],
    power: OrientPower,
) -> Card {
    Card {
        id,
        tier,
        is_orient: true,
        bonus_color,
        bonus_count,
        points,
        cost,
        power,
    }
}

/// Canonical 10 Nobles (each worth 3 Prestige Points).
pub const ALL_NOBLES: [Noble; 10] = [
    Noble { id: 0, points: 3, req: [4, 4, 0, 0, 0] },
    Noble { id: 1, points: 3, req: [0, 4, 4, 0, 0] },
    Noble { id: 2, points: 3, req: [0, 0, 4, 4, 0] },
    Noble { id: 3, points: 3, req: [0, 0, 0, 4, 4] },
    Noble { id: 4, points: 3, req: [4, 0, 0, 0, 4] },
    Noble { id: 5, points: 3, req: [3, 3, 0, 0, 3] },
    Noble { id: 6, points: 3, req: [3, 3, 3, 0, 0] },
    Noble { id: 7, points: 3, req: [0, 3, 3, 3, 0] },
    Noble { id: 8, points: 3, req: [0, 0, 3, 3, 3] },
    Noble { id: 9, points: 3, req: [3, 0, 0, 3, 3] },
];

/// Canonical 14 City Tile Faces (7 double-sided tiles, tile_pair 0..7).
pub const ALL_CITIES: [City; 14] = [
    // Tile 0 (Bruges)
    City { id: 0, tile_pair: 0, name: "Bruges A", points_req: 13, req: [0, 0, 0, 4, 3], any_same_color: 0 },
    City { id: 1, tile_pair: 0, name: "Bruges B", points_req: 17, req: [0, 0, 0, 0, 0], any_same_color: 0 },
    // Tile 1 (Lyon)
    City { id: 2, tile_pair: 1, name: "Lyon A", points_req: 13, req: [3, 4, 0, 0, 0], any_same_color: 0 },
    City { id: 3, tile_pair: 1, name: "Lyon B", points_req: 16, req: [1, 1, 1, 1, 1], any_same_color: 0 },
    // Tile 2 (Lisbon)
    City { id: 4, tile_pair: 2, name: "Lisbon A", points_req: 13, req: [0, 0, 3, 0, 4], any_same_color: 0 },
    City { id: 5, tile_pair: 2, name: "Lisbon B", points_req: 15, req: [0, 0, 0, 0, 0], any_same_color: 5 },
    // Tile 3 (Seville)
    City { id: 6, tile_pair: 3, name: "Seville A", points_req: 13, req: [4, 0, 0, 3, 0], any_same_color: 0 },
    City { id: 7, tile_pair: 3, name: "Seville B", points_req: 14, req: [0, 0, 4, 0, 0], any_same_color: 4 },
    // Tile 4 (Venice)
    City { id: 8, tile_pair: 4, name: "Venice A", points_req: 13, req: [0, 3, 4, 0, 0], any_same_color: 0 },
    City { id: 9, tile_pair: 4, name: "Venice B", points_req: 14, req: [2, 1, 1, 2, 2], any_same_color: 0 },
    // Tile 5 (Florence)
    City { id: 10, tile_pair: 5, name: "Florence A", points_req: 11, req: [3, 3, 0, 3, 3], any_same_color: 0 },
    City { id: 11, tile_pair: 5, name: "Florence B", points_req: 12, req: [0, 0, 0, 0, 0], any_same_color: 6 },
    // Tile 6 (Pisa)
    City { id: 12, tile_pair: 6, name: "Pisa A", points_req: 11, req: [3, 0, 3, 3, 3], any_same_color: 0 },
    City { id: 13, tile_pair: 6, name: "Pisa B", points_req: 13, req: [2, 2, 2, 2, 2], any_same_color: 0 },
];

pub fn card_by_id(id: u8) -> &'static Card {
    &ALL_CARDS[id as usize]
}

pub fn noble_by_id(id: u8) -> &'static Noble {
    &ALL_NOBLES[id as usize]
}

pub fn city_by_id(id: u8) -> &'static City {
    &ALL_CITIES[id as usize]
}
