export type GemColor = 'white' | 'blue' | 'green' | 'red' | 'black';

export const GEM_COLORS: GemColor[] = ['white', 'blue', 'green', 'red', 'black'];
export const GEM_SHORT = ['W', 'U', 'G', 'R', 'K'] as const;
export const GEM_NAMES = ['Diamond', 'Sapphire', 'Emerald', 'Ruby', 'Onyx'] as const;
export const SEAT_COLORS = ['#f59e0b', '#38bdf8', '#34d399', '#f472b6'] as const;

export const TRADING_POST_INFO = [
  { id: 0, name: 'Extra Gem on Buy', req: '3R + 1W', desc: 'Take 1 gem after buying a card' },
  { id: 1, name: 'Bonus Gem on Take-2', req: '2W', desc: 'Take +1 other gem when taking 2 same' },
  { id: 2, name: 'Double-Value Gold', req: '3U + 1K', desc: 'Each Gold counts as 2 of same color' },
  { id: 3, name: '+5 Prestige Points', req: '5G + Noble', desc: 'Permanent +5 VP bonus' },
  { id: 4, name: '+1 VP per Coat', req: '3K', desc: '+1 VP per unlocked Trading Post' },
] as const;

export interface ExpansionConfig {
  cities: boolean;
  trading_posts: boolean;
  orient: boolean;
  strongholds: boolean;
}

export interface CardData {
  id: number;
  tier: number;
  is_orient: boolean;
  bonus_color: GemColor | null;
  bonus_count: number;
  points: number;
  cost: [number, number, number, number, number];
  power: string;
}

export interface NobleData {
  id: number;
  points: number;
  req: [number, number, number, number, number];
}

export interface CityData {
  id: number;
  tile_pair: number;
  name: string;
  points_req: number;
  req: [number, number, number, number, number];
  any_same_color: number;
}

export interface BoardSlotData {
  slot: number;
  tier: number;
  pos: number;
  is_orient_slot: boolean;
  card: CardData | null;
  stronghold_owner: number | null;
  stronghold_count: number;
}

export interface ReservedCardData {
  card: CardData;
  is_public: boolean;
}

export interface PlayerData {
  seat: number;
  gems: [number, number, number, number, number];
  gold: number;
  bonuses: [number, number, number, number, number];
  points: number;
  card_points: number;
  noble_points: number;
  tp_points: number;
  card_and_noble_points: number;
  card_count: number;
  purchased: number[];
  purchased_cards: CardData[];
  double_gold_cards: number;
  reserved: ReservedCardData[];
  nobles: NobleData[];
  reserved_nobles: NobleData[];
  claimed_city: CityData | null;
  trading_posts: boolean[];
  trading_posts_mask: number;
  strongholds_in_supply: number;
}

export interface AcquisitionEventData {
  seat: number;
  round: number;
  turn: number;
  kind: 'card' | 'noble' | 'city' | 'trading_post' | 'double_gold';
  item_id: number;
  points_gained: number;
  total_vp_after: number;
  summary: string;
  card: CardData | null;
}

export interface GameStateData {
  expansions: ExpansionConfig;
  bank_gems: [number, number, number, number, number];
  bank_gold: number;
  board: BoardSlotData[];
  deck_counts: number[];
  nobles: NobleData[];
  cities: CityData[];
  players: PlayerData[];
  current_player: number;
  round: number;
  turn_number: number;
  phase: string;
  final_round: boolean;
  is_terminal: boolean;
  payoffs: number[] | null;
}

export interface ActionData {
  type: string;
  label: string;
  mask?: number;
  color?: number;
  slot?: number;
  deck?: number;
  idx?: number;
  double_golds?: number;
  from?: number;
  to?: number;
  token?: number;
}

export interface TimelinePoint {
  step: number;
  round: number;
  label: string;
  actor: number | null;
}

export interface SessionResponse {
  session_id: string;
  state: GameStateData;
  legal_actions: ActionData[];
  move_log: string[];
  acquisitions?: AcquisitionEventData[];
  timeline_index?: number;
  timeline_len?: number;
  last_action_label?: string;
  timeline?: TimelinePoint[];
}

export interface SolvedMoveData {
  action: ActionData;
  gto_frequency: number;
  ev_win_prob: number;
  delta_ev: number;
  equity_4p: [number, number, number, number];
  mcts_visits: number;
  regret: number;
  tags: string[];
}

export interface SolveReportData {
  solver_mode: string;
  using_neural_net: boolean;
  neural_net_name: string | null;
  elapsed_ms: number;
  total_simulations: number;
  cfr_iterations: number;
  endgame_exact: boolean;
  forced_win: boolean;
  epsilon_nash_gap: number;
  root_equity: [number, number, number, number];
  principal_variation: ActionData[];
  moves: SolvedMoveData[];
  coach_summary: string;
  coach_reasons: string[];
}

export interface AvailableModel {
  id: string;
  label: string;
  path: string;
}

export interface MoveGrade {
  player: number;
  playedLabel: string;
  bestLabel: string;
  deltaEv: number;
  verdict: 'optimal' | 'good' | 'inaccuracy' | 'blunder';
}

export interface PresetMeta {
  id: string;
  name: string;
  description: string;
}

export interface CatalogResponse {
  cards: CardData[];
  nobles: NobleData[];
  cities: CityData[];
  presets: PresetMeta[];
}

export interface HealthResponse {
  status: string;
  neural_model: string | null;
  available_models?: AvailableModel[];
  active_sessions: number;
}
