use std::fmt;

pub const NUM_PLAYERS: usize = 4;
pub const NUM_COLORS: usize = 5;
pub const MAX_RESERVED: usize = 3;
pub const MAX_TOKENS: u8 = 10;
pub const BASE_SLOTS_PER_TIER: usize = 4;
pub const ORIENT_SLOTS_PER_TIER: usize = 2;
pub const MAX_SLOTS_PER_TIER: usize = BASE_SLOTS_PER_TIER + ORIENT_SLOTS_PER_TIER;
pub const NUM_TIERS: usize = 3;
pub const TOTAL_BOARD_SLOTS: usize = NUM_TIERS * MAX_SLOTS_PER_TIER; // 18
pub const NUM_DECKS: usize = 6; // 0..3 base T1..T3, 3..6 orient O1..O3
pub const NUM_TRADING_POSTS: usize = 5;
pub const STRONGHOLDS_PER_PLAYER: u8 = 3;
pub const STANDARD_WIN_POINTS: u8 = 15;

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
#[repr(u8)]
pub enum Color {
    White = 0,
    Blue = 1,
    Green = 2,
    Red = 3,
    Black = 4,
}

impl Color {
    pub const ALL: [Color; 5] = [
        Color::White,
        Color::Blue,
        Color::Green,
        Color::Red,
        Color::Black,
    ];

    pub fn from_usize(i: usize) -> Option<Color> {
        match i {
            0 => Some(Color::White),
            1 => Some(Color::Blue),
            2 => Some(Color::Green),
            3 => Some(Color::Red),
            4 => Some(Color::Black),
            _ => None,
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Color::White => "white",
            Color::Blue => "blue",
            Color::Green => "green",
            Color::Red => "red",
            Color::Black => "black",
        }
    }

    pub fn short(self) -> &'static str {
        match self {
            Color::White => "W",
            Color::Blue => "U",
            Color::Green => "G",
            Color::Red => "R",
            Color::Black => "K",
        }
    }

    pub fn from_str(s: &str) -> Option<Color> {
        match s.to_lowercase().as_str() {
            "white" | "w" | "diamond" => Some(Color::White),
            "blue" | "u" | "b" | "sapphire" => Some(Color::Blue),
            "green" | "g" | "emerald" => Some(Color::Green),
            "red" | "r" | "ruby" => Some(Color::Red),
            "black" | "k" | "brown" | "onyx" => Some(Color::Black),
            _ => None,
        }
    }
}

impl fmt::Display for Color {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.name())
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct ExpansionConfig {
    pub cities: bool,
    pub trading_posts: bool,
    pub orient: bool,
    pub strongholds: bool,
}

impl Default for ExpansionConfig {
    fn default() -> Self {
        Self {
            cities: false,
            trading_posts: false,
            orient: false,
            strongholds: false,
        }
    }
}

impl ExpansionConfig {
    pub fn all() -> Self {
        Self {
            cities: true,
            trading_posts: true,
            orient: true,
            strongholds: true,
        }
    }

    pub fn mask(&self) -> u8 {
        (self.cities as u8)
            | ((self.trading_posts as u8) << 1)
            | ((self.orient as u8) << 2)
            | ((self.strongholds as u8) << 3)
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub enum OrientPower {
    None,
    /// Level 1 Orient: worth 2 wild gold tokens on a single purchase, then discarded.
    DoubleGold,
    /// Level 1 Orient: pairs under an existing owned bonus card, adding +1 permanent bonus of that color.
    Satchel,
    /// Level 2 Orient: grants 2 permanent bonuses of its color (bonus_count = 2).
    DoubleBonus,
    /// Level 2 Orient: reserve 1 available Noble tile.
    ReserveNoble,
    /// Level 2 Orient: Satchel + immediately take any face-up Tier 1 card (base or Orient) for free.
    SatchelCascade1,
    /// Level 3 Orient: cost is permanently discarding 2 bonuses of `discard_color` from tableau.
    DiscardBonuses(Color),
    /// Level 3 Orient: immediately take any face-up Tier 2 card (base or Orient) for free.
    Cascade2,
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct Card {
    /// 0..90 = base cards, 90..120 = Orient cards
    pub id: u8,
    /// 0 = Tier 1, 1 = Tier 2, 2 = Tier 3
    pub tier: u8,
    pub is_orient: bool,
    /// None for Satchel / DoubleGold cards
    pub bonus_color: Option<Color>,
    /// 1 for normal cards, 2 for DoubleBonus Orient cards, 0 for DoubleGold
    pub bonus_count: u8,
    pub points: u8,
    /// Token cost in [White, Blue, Green, Red, Black]
    pub cost: [u8; NUM_COLORS],
    pub power: OrientPower,
}

impl Card {
    pub fn deck_index(&self) -> usize {
        (self.tier as usize) + if self.is_orient { 3 } else { 0 }
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct Noble {
    pub id: u8,
    pub points: u8,
    pub req: [u8; NUM_COLORS],
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct City {
    /// 0..14
    pub id: u8,
    /// Physical double-sided tile id 0..7 (so two faces of the same tile never appear together)
    pub tile_pair: u8,
    pub name: &'static str,
    pub points_req: u8,
    /// Fixed color requirements [W, U, G, R, K]
    pub req: [u8; NUM_COLORS],
    /// Additional requirement: `any_same_color` bonuses of ONE color not already required as a fixed color
    /// (e.g., 5 of any color, 6 of any color, or 4 Green + 4 of any other color).
    pub any_same_color: u8,
}

impl City {
    pub fn is_satisfied(&self, points: u8, bonuses: &[u8; NUM_COLORS]) -> bool {
        if points < self.points_req {
            return false;
        }
        for c in 0..NUM_COLORS {
            if bonuses[c] < self.req[c] {
                return false;
            }
        }
        if self.any_same_color > 0 {
            let mut ok = false;
            for c in 0..NUM_COLORS {
                // Must be a color not already fixed (for 4G + 4 other), or any color if req[c] == 0
                if self.req[c] == 0 && bonuses[c] >= self.any_same_color {
                    ok = true;
                    break;
                }
            }
            if !ok {
                return false;
            }
        }
        true
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum TradingPost {
    /// 3 Red + 1 White: after purchasing a card, take 1 non-gold gem token
    ExtraGemOnBuy = 0,
    /// 2 White: when taking 2 same-color gems, also take 1 gem of another color
    ExtraGemOnTake2 = 1,
    /// 3 Blue + 1 Black: each Gold token spent is worth 2 gems of the same color
    GoldWorthTwo = 2,
    /// 5 Green + 1 Noble (or 5 Green + 10 pts if Cities active): +5 prestige points
    FivePoints = 3,
    /// 3 Black: +1 prestige point per Coat of Arms placed
    PointsPerCoat = 4,
}

impl TradingPost {
    pub const ALL: [TradingPost; 5] = [
        TradingPost::ExtraGemOnBuy,
        TradingPost::ExtraGemOnTake2,
        TradingPost::GoldWorthTwo,
        TradingPost::FivePoints,
        TradingPost::PointsPerCoat,
    ];

    pub fn name(self) -> &'static str {
        match self {
            TradingPost::ExtraGemOnBuy => "Extra Gem on Purchase (3R 1W)",
            TradingPost::ExtraGemOnTake2 => "Bonus Gem on Take-2 (2W)",
            TradingPost::GoldWorthTwo => "Double-Value Gold (3U 1K)",
            TradingPost::FivePoints => "+5 Prestige Points (5G + Noble)",
            TradingPost::PointsPerCoat => "+1 Pt per Coat of Arms (3K)",
        }
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct ReservedCard {
    pub card_id: u8,
    /// True if reserved face-up from the board; false if blind-reserved from top of a deck
    pub is_public: bool,
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct BoardSlot {
    pub card_id: Option<u8>,
    pub stronghold_owner: Option<u8>,
    pub stronghold_count: u8,
}

impl BoardSlot {
    pub const EMPTY: Self = Self {
        card_id: None,
        stronghold_owner: None,
        stronghold_count: 0,
    };
}

/// Exact micro-decision phase within the active player's turn so branching factor stays compact
/// even when all 4 expansions are enabled simultaneously.
#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub enum TurnPhase {
    MainAction,
    /// Trading Post #1: took 2 of `excluded`, may take 1 of another color
    TpBonusGemOnTake2 { excluded: u8 },
    /// Orient Satchel: choose which owned bonus color to pair under (if cascade_tier < 3, cascade follows)
    OrientPairSatchel {
        pending_cascade_tier: Option<u8>,
        from_purchase_triggers: bool,
    },
    /// Orient Cascade: choose a face-up card from `tier` (0 or 1) for free
    OrientCascade {
        tier: u8,
        need_satchel_after: bool,
        from_purchase_triggers: bool,
    },
    /// Orient Reserve Noble: choose an available Noble to reserve
    OrientReserveNoble { from_purchase_triggers: bool },
    /// Trading Post #0: after purchase, may take 1 non-gold gem
    TpBonusGemOnBuy { need_stronghold_after: bool },
    /// Strongholds: after purchase, must place/move own stronghold or remove opponent stronghold
    StrongholdAction,
    /// Strongholds: Conquest — player has 3 strongholds on `slot` and can afford it
    StrongholdConquest { slot: u8 },
    /// Must discard 1 gem at a time until hand <= 10
    DiscardGem,
    /// Multiple Nobles qualify simultaneously
    ChooseNoble,
    /// Multiple Cities qualify simultaneously
    ChooseCity,
    /// Game has ended
    GameOver,
}

/// Compact representation of every legal move across Base + all 4 expansions.
#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub enum Action {
    /// Take 1..=3 distinct non-gold gems indicated by 5-bit mask (bit i = Color i)
    TakeDistinct(u8),
    /// Take 2 gems of the same color (0..5)
    TakeTwo(u8),
    /// Reserve face-up card at board slot (0..18)
    ReserveVisible(u8),
    /// Blind-reserve top card of deck (0..6: 0..3 base, 3..6 orient)
    ReserveDeck(u8),
    /// Buy face-up card at board slot (0..18). `use_double_gold` indicates how many DoubleGold vouchers to spend (0..=2)
    BuyVisible { slot: u8, double_golds: u8 },
    /// Buy reserved card at hand index (0..3)
    BuyReserved { idx: u8, double_golds: u8 },
    /// Trading Post extra gem choice (0..5) or Skip
    TakeBonusGem(u8),
    SkipBonusGem,
    /// Orient Satchel: attach to bonus color (0..5)
    PairSatchel(u8),
    /// Orient Cascade: take free visible card at board slot (0..18)
    CascadeTake(u8),
    /// Orient Reserve Noble: reserve available noble index (0..5)
    ReserveNoble(u8),
    /// Strongholds: place unplaced stronghold on slot (0..18)
    PlaceStronghold(u8),
    /// Strongholds: move own stronghold from slot `from` to `to`
    MoveStronghold { from: u8, to: u8 },
    /// Strongholds: remove 1 opponent stronghold from `slot`
    RemoveStronghold(u8),
    /// Strongholds: pass stronghold action (only if no legal placement/move/removal)
    PassStronghold,
    /// Strongholds: execute Conquest bonus buy on `slot`
    ConquestBuy { slot: u8, double_golds: u8 },
    SkipConquest,
    /// Discard 1 token: 0..5 = gem colors, 5 = gold
    DiscardToken(u8),
    /// Choose which qualifying Noble to claim (index in board.nobles)
    ClaimNoble(u8),
    /// Choose which qualifying City to claim (index in board.cities)
    ClaimCity(u8),
    /// Pass turn (only legal when no other main action exists)
    Pass,
}

impl Action {
    /// Deterministic compact integer index for neural policy heads (0..256).
    /// Covers all common main actions cleanly; rare move-stronghold pairs hash into a dedicated bucket.
    pub fn policy_index(&self) -> usize {
        match *self {
            Action::TakeDistinct(mask) => (mask as usize).min(31), // 0..32
            Action::TakeTwo(c) => 32 + (c as usize),               // 32..37
            Action::ReserveVisible(s) => 37 + (s as usize),        // 37..55
            Action::ReserveDeck(d) => 55 + (d as usize),           // 55..61
            Action::BuyVisible { slot, double_golds } => {
                61 + (slot as usize) * 2 + (double_golds.min(1) as usize) // 61..97
            }
            Action::BuyReserved { idx, double_golds } => {
                97 + (idx as usize) * 2 + (double_golds.min(1) as usize) // 97..103
            }
            Action::TakeBonusGem(c) => 103 + (c as usize),         // 103..108
            Action::SkipBonusGem => 108,
            Action::PairSatchel(c) => 109 + (c as usize),          // 109..114
            Action::CascadeTake(s) => 114 + (s as usize),          // 114..132
            Action::ReserveNoble(n) => 132 + (n as usize),         // 132..137
            Action::PlaceStronghold(s) => 137 + (s as usize),      // 137..155
            Action::RemoveStronghold(s) => 155 + (s as usize),     // 155..173
            Action::MoveStronghold { from, to } => {
                173 + (((from as usize) * 3 + (to as usize)) % 54) // 173..227
            }
            Action::PassStronghold => 227,
            Action::ConquestBuy { slot, .. } => 228 + (slot as usize), // 228..246
            Action::SkipConquest => 246,
            Action::DiscardToken(t) => 247 + (t as usize),         // 247..253
            Action::ClaimNoble(n) => 247 + (n as usize).min(5),
            Action::ClaimCity(c) => 253 + (c as usize).min(2),     // 253..256
            Action::Pass => 255,
        }
    }

    pub fn describe(&self) -> String {
        match *self {
            Action::TakeDistinct(mask) => {
                let mut cols = Vec::new();
                for c in 0..NUM_COLORS {
                    if (mask & (1 << c)) != 0 {
                        let name = match c {
                            0 => "White",
                            1 => "Blue",
                            2 => "Green",
                            3 => "Red",
                            _ => "Black",
                        };
                        cols.push(name);
                    }
                }
                format!("Take {}", cols.join(" + "))
            }
            Action::TakeTwo(c) => format!("Take 2 {}", Color::from_usize(c as usize).unwrap().name()),
            Action::ReserveVisible(slot) => {
                let (tier, pos) = (slot / 6 + 1, slot % 6 + 1);
                if pos > 4 {
                    format!("Reserve O{}-{}", tier, pos - 4)
                } else {
                    format!("Reserve T{}-{}", tier, pos)
                }
            }
            Action::ReserveDeck(d) => {
                if d < 3 {
                    format!("Blind Reserve Tier {} Deck", d + 1)
                } else {
                    format!("Blind Reserve Orient {} Deck", d - 2)
                }
            }
            Action::BuyVisible { slot, double_golds } => {
                let (tier, pos) = (slot / 6 + 1, slot % 6 + 1);
                let label = if pos > 4 {
                    format!("O{}-{}", tier, pos - 4)
                } else {
                    format!("T{}-{}", tier, pos)
                };
                if double_golds > 0 {
                    format!("Buy {} (use {}x 2G)", label, double_golds)
                } else {
                    format!("Buy {}", label)
                }
            }
            Action::BuyReserved { idx, double_golds } => {
                if double_golds > 0 {
                    format!("Buy Reserved #{} (use {}x 2G)", idx + 1, double_golds)
                } else {
                    format!("Buy Reserved #{}", idx + 1)
                }
            }
            Action::TakeBonusGem(c) => format!("Bonus Gem: +1 {}", Color::from_usize(c as usize).unwrap().name()),
            Action::SkipBonusGem => "Skip Bonus Gem".to_string(),
            Action::PairSatchel(c) => format!("Pair Satchel -> {}", Color::from_usize(c as usize).unwrap().name()),
            Action::CascadeTake(slot) => {
                let (tier, pos) = (slot / 6 + 1, slot % 6 + 1);
                if pos > 4 {
                    format!("Free Cascade O{}-{}", tier, pos - 4)
                } else {
                    format!("Free Cascade T{}-{}", tier, pos)
                }
            }
            Action::ReserveNoble(n) => format!("Reserve Noble #{}", n + 1),
            Action::PlaceStronghold(slot) => format!("Place Stronghold on slot {}", slot),
            Action::MoveStronghold { from, to } => format!("Move Stronghold {} -> {}", from, to),
            Action::RemoveStronghold(slot) => format!("Remove Opponent Stronghold at {}", slot),
            Action::PassStronghold => "Skip Stronghold".to_string(),
            Action::ConquestBuy { slot, .. } => format!("Conquest Buy slot {}", slot),
            Action::SkipConquest => "Skip Conquest".to_string(),
            Action::DiscardToken(t) => {
                if t < 5 {
                    format!("Discard 1 {}", Color::from_usize(t as usize).unwrap().name())
                } else {
                    "Discard 1 gold".to_string()
                }
            }
            Action::ClaimNoble(n) => format!("Claim Noble #{}", n + 1),
            Action::ClaimCity(c) => format!("Claim City #{}", c + 1),
            Action::Pass => "Pass".to_string(),
        }
    }
}

pub const POLICY_SIZE: usize = 256;
