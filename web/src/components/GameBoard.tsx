import React, { useMemo } from 'react';
import {
  GEM_COLORS,
  GEM_NAMES,
  SEAT_COLORS,
  TRADING_POST_INFO,
  type ActionData,
  type GameStateData,
  type SolveReportData,
} from '../types';
import {
  SplendorCard,
  SplendorCityTile,
  SplendorDeckBack,
  SplendorGemChip,
  SplendorNobleTile,
} from './SplendorCard';

interface GameBoardProps {
  state: GameStateData;
  legalActions: ActionData[];
  report: SolveReportData | null;
  showCoachHints: boolean;
  lastActionLabel: string;
  selectedGems: number[];
  onToggleGem: (color: number) => void;
  onExecuteAction: (action: ActionData) => void;
}

export const GameBoard: React.FC<GameBoardProps> = ({
  state,
  legalActions,
  report,
  showCoachHints,
  lastActionLabel,
  selectedGems,
  onToggleGem,
  onExecuteAction,
}) => {
  const topCoachAction = showCoachHints && report && report.moves.length > 0 ? report.moves[0].action : null;

  // Which gem chips the ML Coach recommends taking right now (color -> 1 or 2)
  const coachGemMap = useMemo(() => {
    const map = new Map<number, number>();
    if (!topCoachAction) return map;
    if (topCoachAction.type === 'take_distinct' && topCoachAction.mask !== undefined) {
      for (let c = 0; c < 5; c++) {
        if ((topCoachAction.mask & (1 << c)) !== 0) map.set(c, 1);
      }
    } else if (topCoachAction.type === 'take_two' && topCoachAction.color !== undefined) {
      map.set(topCoachAction.color, 2);
    } else if (topCoachAction.type === 'take_bonus_gem' && topCoachAction.color !== undefined) {
      map.set(topCoachAction.color, 1);
    }
    return map;
  }, [topCoachAction]);

  const coachTopSlot =
    topCoachAction && (topCoachAction.slot !== undefined || topCoachAction.to !== undefined)
      ? topCoachAction.slot ?? topCoachAction.to
      : undefined;
  const coachTopDeck = topCoachAction?.type === 'reserve_deck' ? topCoachAction.deck : undefined;

  // Map board slot -> highest GTO frequency among actions targeting that slot
  const slotGtoBadge = useMemo(() => {
    const map = new Map<number, { freq: number; kind: string }>();
    if (!report || !showCoachHints) return map;
    for (const m of report.moves) {
      if (m.gto_frequency < 0.02) continue;
      const s = m.action.slot ?? m.action.to;
      if (s === undefined) continue;
      const kind =
        m.action.type === 'buy_visible' || m.action.type === 'conquest_buy'
          ? 'BUY'
          : m.action.type === 'reserve_visible'
          ? 'RES'
          : m.action.type === 'cascade_take'
          ? 'FREE'
          : m.action.type.includes('stronghold')
          ? 'SH'
          : 'ACT';
      const prev = map.get(s);
      if (!prev || m.gto_frequency > prev.freq) {
        map.set(s, { freq: m.gto_frequency, kind });
      }
    }
    return map;
  }, [report]);

  // Quick lookup for legal actions on a specific board slot
  const actionsBySlot = useMemo(() => {
    const map = new Map<number, { buy?: ActionData; reserve?: ActionData; special?: ActionData }>();
    for (const a of legalActions) {
      if (a.slot !== undefined) {
        const entry = map.get(a.slot) || {};
        if (a.type === 'buy_visible' && !entry.buy) entry.buy = a;
        if (a.type === 'reserve_visible') entry.reserve = a;
        if (
          a.type === 'cascade_take' ||
          a.type === 'place_stronghold' ||
          a.type === 'remove_stronghold' ||
          a.type === 'conquest_buy'
        ) {
          entry.special = a;
        }
        map.set(a.slot, entry);
      }
    }
    return map;
  }, [legalActions]);

  // Compute matching gem-take action for currently clicked bank gems
  const gemTakeAction = useMemo(() => {
    if (selectedGems.length === 0) return null;
    if (selectedGems.length === 2 && selectedGems[0] === selectedGems[1]) {
      return legalActions.find((a) => a.type === 'take_two' && a.color === selectedGems[0]) ?? null;
    }
    let mask = 0;
    for (const c of selectedGems) mask |= 1 << c;
    return legalActions.find((a) => a.type === 'take_distinct' && a.mask === mask) ?? null;
  }, [selectedGems, legalActions]);

  const tiers = [2, 1, 0]; // Tier 3 at top, Tier 1 at bottom — exact tabletop layout
  const isMicroPhase = state.phase !== 'main_action' && state.phase !== 'game_over';

  return (
    <div className="tabletop">
      {/* Objectives Strip: Authentic Square Nobles OR Panoramic Cities + Route to the Orient */}
      <div className="objectives-row">
        {state.expansions.cities ? (
          <div className="obj-group">
            <div className="obj-label">Cities of Splendor (Claim 1 to trigger final round)</div>
            <div className="obj-tiles">
              {state.cities.map((city) => (
                <SplendorCityTile key={city.id} city={city} />
              ))}
            </div>
          </div>
        ) : (
          <div className="obj-group">
            <div className="obj-label">Noble Patrons (+3 VP)</div>
            <div className="obj-tiles">
              {state.nobles.map((n) => (
                <SplendorNobleTile key={n.id} noble={n} />
              ))}
            </div>
          </div>
        )}

        {state.expansions.trading_posts && (
          <div className="obj-group tp-group">
            <div className="obj-label">Route to the Orient (Trading Posts)</div>
            <div className="tp-grid">
              {TRADING_POST_INFO.map((tp) => (
                <div key={tp.id} className="tp-slot" title={`${tp.name} (${tp.req}): ${tp.desc}`}>
                  <img
                    src={`/cards/tp/${tp.id}.png`}
                    alt={tp.name}
                    className="tp-power-img"
                    draggable={false}
                  />
                  <div className="tp-coats">
                    {state.players.map((pl) =>
                      pl.trading_posts[tp.id] ? (
                        <img
                          key={pl.seat}
                          src={`/cards/tp/coat${pl.seat}.png`}
                          alt={`P${pl.seat + 1} Coat of Arms`}
                          className="coat-img"
                          title={`Unlocked by Player ${pl.seat + 1}`}
                        />
                      ) : null
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Fixed-Height Zero-Bounce Action / Status Ribbon (NEVER shifts board height!) */}
      <div className={`turn-ribbon ${isMicroPhase ? 'ribbon-micro' : state.is_terminal ? 'ribbon-over' : ''}`}>
        {state.is_terminal && state.payoffs ? (
          <div className="ribbon-scroll">
            <span className="pill-phase gold">GAME OVER · R{state.round}</span>
            {state.payoffs.map((p, i) => (
              <span key={i} style={{ color: SEAT_COLORS[i], fontWeight: 800, whiteSpace: 'nowrap' }}>
                P{i + 1}: {(p * 100).toFixed(0)}% ({state.players[i].points} VP)
              </span>
            ))}
          </div>
        ) : isMicroPhase ? (
          <div className="ribbon-scroll">
            <span className="pill-phase">{state.phase.replace(/_/g, ' ').toUpperCase()}</span>
            <span className="ribbon-actor" style={{ color: SEAT_COLORS[state.current_player] }}>
              P{state.current_player + 1}:
            </span>
            {legalActions.map((act, i) => (
              <button key={i} className="btn-micro" onClick={() => onExecuteAction(act)}>
                {act.label}
              </button>
            ))}
          </div>
        ) : (
          <div className="ribbon-scroll">
            <span className="ribbon-dot" style={{ background: SEAT_COLORS[state.current_player] }} />
            <span className="ribbon-actor" style={{ color: SEAT_COLORS[state.current_player] }}>
              Round {state.round} · Player {state.current_player + 1} to act
            </span>
            {state.final_round && <span className="pill-phase red">FINAL ROUND</span>}
            <span className="ribbon-sep">|</span>
            <span className="ribbon-last">Last: {lastActionLabel || 'Initial Deal'}</span>
          </div>
        )}
      </div>

      {/* Authentic Casino-Chip Gem Bank */}
      <div className="bank-bar">
        <div className="bank-label">Gem Bank</div>
        <div className="bank-tokens">
          {GEM_COLORS.map((col, c) => {
            const countSel = selectedGems.filter((x) => x === c).length;
            return (
              <SplendorGemChip
                key={col}
                color={col}
                count={state.bank_gems[c]}
                selectedCount={countSel}
                coachCount={coachGemMap.get(c) ?? 0}
                disabled={state.bank_gems[c] === 0 || state.phase !== 'main_action'}
                onClick={() => onToggleGem(c)}
                title={`${GEM_NAMES[c]} (${state.bank_gems[c]} left) — click once for Take-3, twice for Take-2`}
              />
            );
          })}
          <SplendorGemChip
            color="gold"
            count={state.bank_gold}
            title="Gold Jokers (gained when reserving a card)"
          />
        </div>

        <div className="bank-actions">
          {gemTakeAction ? (
            <button className="btn-primary small" onClick={() => onExecuteAction(gemTakeAction)}>
              {gemTakeAction.label}
            </button>
          ) : selectedGems.length > 0 ? (
            <span className="hint-text">Pick 3 distinct or 2 same (≥4 in bank)</span>
          ) : (
            <span className="hint-text">Click chips to take gems, or hover/click any card to Buy / Reserve</span>
          )}
        </div>
      </div>

      {/* 3-Tier Development Market with Real Physical Splendor Cards & Ornate Deck Backs */}
      <div className="market">
        {tiers.map((tier) => {
          const baseSlots = state.board.slice(tier * 6, tier * 6 + 4);
          const orientSlots = state.expansions.orient
            ? state.board.slice(tier * 6 + 4, tier * 6 + 6)
            : [];
          const blindBase = legalActions.find(
            (a) => a.type === 'reserve_deck' && a.deck === tier
          );
          const blindOrient = legalActions.find(
            (a) => a.type === 'reserve_deck' && a.deck === 3 + tier
          );

          return (
            <div key={tier} className="market-row">
              <SplendorDeckBack
                tier={tier}
                isOrient={false}
                count={state.deck_counts[tier]}
                isCoachTop={coachTopDeck === tier}
                blindReserveAction={blindBase}
                onExecute={onExecuteAction}
              />

              <div className="base-cards-row">
                {baseSlots.map((slot) => {
                  const acts = actionsBySlot.get(slot.slot);
                  return (
                    <SplendorCard
                      key={slot.slot}
                      slot={slot}
                      gtoBadge={slotGtoBadge.get(slot.slot)}
                      isCoachTop={coachTopSlot === slot.slot}
                      buyAction={acts?.buy}
                      reserveAction={acts?.reserve}
                      specialAction={acts?.special}
                      onExecute={onExecuteAction}
                    />
                  );
                })}
              </div>

              {state.expansions.orient && (
                <>
                  <div className="orient-divider" />
                  <SplendorDeckBack
                    tier={tier}
                    isOrient={true}
                    count={state.deck_counts[3 + tier]}
                    isCoachTop={coachTopDeck === 3 + tier}
                    blindReserveAction={blindOrient}
                    onExecute={onExecuteAction}
                  />
                  <div className="orient-cards-row">
                    {orientSlots.map((slot) => {
                      const acts = actionsBySlot.get(slot.slot);
                      return (
                        <SplendorCard
                          key={slot.slot}
                          slot={slot}
                          gtoBadge={slotGtoBadge.get(slot.slot)}
                          isCoachTop={coachTopSlot === slot.slot}
                          buyAction={acts?.buy}
                          reserveAction={acts?.reserve}
                          specialAction={acts?.special}
                          onExecute={onExecuteAction}
                        />
                      );
                    })}
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
