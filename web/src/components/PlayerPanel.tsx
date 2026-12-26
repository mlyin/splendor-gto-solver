import React from 'react';
import {
  GEM_COLORS,
  SEAT_COLORS,
  type AcquisitionEventData,
  type ActionData,
  type CardData,
  type GameStateData,
  type SolveReportData,
} from '../types';
import { StrongholdTowerIcon } from './SplendorIcons';

interface PlayerPanelProps {
  state: GameStateData;
  legalActions: ActionData[];
  report: SolveReportData | null;
  acquisitions: AcquisitionEventData[];
  showCoachHints: boolean;
  onExecuteAction: (action: ActionData) => void;
  onInspectPlayer: (seat: number) => void;
}

export const PlayerPanel: React.FC<PlayerPanelProps> = ({
  state,
  legalActions,
  report,
  acquisitions,
  showCoachHints,
  onExecuteAction,
  onInspectPlayer,
}) => {
  const topCoachAction =
    showCoachHints && report && report.moves.length > 0 ? report.moves[0].action : null;

  return (
    <div className="players-strip">
      {state.players.map((pl) => {
        const isActive = pl.seat === state.current_player && !state.is_terminal;
        const equity = report ? report.root_equity[pl.seat] : null;
        const totalTokens = pl.gems.reduce((a, b) => a + b, 0) + pl.gold;
        const lastAcq = [...acquisitions].reverse().find((e) => e.seat === pl.seat);

        // Group purchased cards by bonus color to render authentic Splendor overlapped tabletop stacks!
        const stacksByColor: CardData[][] = [[], [], [], [], []];
        const satchelCards: CardData[] = [];
        for (const c of pl.purchased_cards || []) {
          const ci = c.bonus_color ? GEM_COLORS.indexOf(c.bonus_color) : -1;
          if (ci >= 0) stacksByColor[ci].push(c);
          else satchelCards.push(c);
        }

        const vpBreakdownParts: string[] = [];
        if (pl.card_points > 0) vpBreakdownParts.push(`${pl.card_points}c`);
        if (pl.noble_points > 0) vpBreakdownParts.push(`${pl.noble_points}n`);
        if (pl.tp_points > 0) vpBreakdownParts.push(`${pl.tp_points}tp`);

        return (
          <div
            key={pl.seat}
            className={`player-card ${isActive ? 'active-seat' : ''}`}
            style={{ borderTopColor: SEAT_COLORS[pl.seat] }}
          >
            <div className="player-header">
              <div className="seat-identity">
                <span className="seat-dot" style={{ background: SEAT_COLORS[pl.seat] }} />
                <strong>P{pl.seat + 1}</strong>
                {isActive && <span className="turn-pill">TO ACT</span>}
              </div>
              <div className="player-score-block">
                <span
                  className="vp-badge"
                  title={`Total ${pl.points} VP = ${pl.card_points} from Cards + ${pl.noble_points} from Nobles + ${pl.tp_points} from Trading Posts`}
                >
                  {pl.points} VP
                </span>
                {vpBreakdownParts.length > 0 && (
                  <span className="vp-sub-breakdown">({vpBreakdownParts.join('+')})</span>
                )}
                {equity !== null && (
                  <span className="eq-pill" style={{ color: SEAT_COLORS[pl.seat] }}>
                    {(equity * 100).toFixed(1)}%
                  </span>
                )}
              </div>
            </div>

            <div className="player-resources">
              <div className="res-row">
                <span className="res-label">Bonuses</span>
                <div className="res-chips">
                  {GEM_COLORS.map((col, c) => (
                    <span
                      key={c}
                      className={`stat-pill bonus-pill gem-${col} ${pl.bonuses[c] === 0 ? 'zero' : ''}`}
                      title={`${col} card bonuses`}
                    >
                      {pl.bonuses[c]}
                    </span>
                  ))}
                </div>
              </div>
              <div className="res-row">
                <span className="res-label">Tokens ({totalTokens}/10)</span>
                <div className="res-chips">
                  {GEM_COLORS.map((col, c) => (
                    <span
                      key={c}
                      className={`stat-pill token-pill gem-${col} ${pl.gems[c] === 0 ? 'zero' : ''}`}
                    >
                      {pl.gems[c]}
                    </span>
                  ))}
                  <span className={`stat-pill token-pill gem-gold ${pl.gold === 0 ? 'zero' : ''}`}>
                    {pl.gold}
                  </span>
                  {pl.double_gold_cards > 0 && (
                    <span className="stat-pill dg-pill" title="Orient Double-Gold Vouchers">
                      {pl.double_gold_cards}×2G
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Meta + Inspect Tableau / VP Timeline Button */}
            <div className="player-meta-bar">
              <div className="player-meta">
                <span>Bought: {pl.card_count}</span>
                {pl.nobles.length > 0 && <span>Nobles: {pl.nobles.length}</span>}
                {pl.reserved_nobles.length > 0 && (
                  <span className="meta-accent">Res. Nobles: {pl.reserved_nobles.length}</span>
                )}
                {pl.claimed_city && <span className="meta-gold">City: {pl.claimed_city.name}</span>}
                {state.expansions.strongholds && (
                  <span className="towers-meta">
                    <StrongholdTowerIcon color={SEAT_COLORS[pl.seat]} size={12} />
                    {pl.strongholds_in_supply}/3
                  </span>
                )}
              </div>
              <button
                className="btn-inspect"
                onClick={() => onInspectPlayer(pl.seat)}
                title="View all purchased cards, VP sources, and round-by-round purchase timeline"
              >
                VP & Cards ↗
              </button>
            </div>

            {/* Latest Purchase / Acquisition Ticker */}
            {lastAcq && (
              <div className="last-acq-pill" onClick={() => onInspectPlayer(pl.seat)}>
                <span className="acq-rnd">R{lastAcq.round}</span>
                <span className="acq-txt">{lastAcq.summary}</span>
              </div>
            )}

            {/* Physical Overlapped Purchased Card Stacks (grouped by color) + Claimed Nobles/City */}
            {(pl.purchased_cards.length > 0 || pl.nobles.length > 0 || pl.claimed_city) && (
              <div className="tableau-section">
                <div className="mini-section-label">
                  Purchased Tableau ({pl.card_points} card VP
                  {pl.noble_points > 0 ? ` • ${pl.noble_points} noble VP` : ''})
                </div>
                <div className="tableau-stacks-row">
                  {stacksByColor.map((cards, colIdx) =>
                    cards.length > 0 ? (
                      <div key={colIdx} className="mini-card-stack">
                        {cards.map((c, ci) => (
                          <div
                            key={`${c.id}-${ci}`}
                            className="stack-card-slice"
                            style={{ zIndex: ci + 1 }}
                            onClick={() => onInspectPlayer(pl.seat)}
                            title={`Bought Card #${c.id + 1} (${c.points} VP, +${c.bonus_count} ${c.bonus_color}) — click to inspect`}
                          >
                            <img
                              src={`/cards/dev/${c.id}.jpg`}
                              alt={`Card ${c.id + 1}`}
                              draggable={false}
                            />
                          </div>
                        ))}
                      </div>
                    ) : null
                  )}
                  {satchelCards.length > 0 && (
                    <div className="mini-card-stack">
                      {satchelCards.map((c, ci) => (
                        <div
                          key={`${c.id}-${ci}`}
                          className="stack-card-slice"
                          style={{ zIndex: ci + 1 }}
                          onClick={() => onInspectPlayer(pl.seat)}
                        >
                          <img src={`/cards/dev/${c.id}.jpg`} alt="" draggable={false} />
                        </div>
                      ))}
                    </div>
                  )}
                  {pl.nobles.map((n) => (
                    <div
                      key={`n-${n.id}`}
                      className="claimed-patron-thumb"
                      onClick={() => onInspectPlayer(pl.seat)}
                      title={`Claimed Noble (+${n.points} VP)`}
                    >
                      <img src={`/cards/nobles/${n.id}.jpg`} alt="Noble" draggable={false} />
                    </div>
                  ))}
                  {pl.claimed_city && (
                    <div
                      className="claimed-city-thumb"
                      onClick={() => onInspectPlayer(pl.seat)}
                      title={`Claimed City: ${pl.claimed_city.name}`}
                    >
                      <img
                        src={`/cards/cities/${pl.claimed_city.id}.jpg`}
                        alt={pl.claimed_city.name}
                        draggable={false}
                      />
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Clearly Separated Reserved Hand */}
            {pl.reserved.length > 0 && (
              <div className="reserved-section">
                <div className="mini-section-label">Reserved Hand ({pl.reserved.length}/3)</div>
                <div className="reserved-cards-row">
                  {pl.reserved.map((rc, idx) => {
                    const buyAct =
                      isActive
                        ? legalActions.find((a) => a.type === 'buy_reserved' && a.idx === idx)
                        : undefined;
                    const backSrc = rc.card.is_orient
                      ? `/cards/backs/orient${rc.card.tier + 1}.jpg`
                      : `/cards/backs/tier${rc.card.tier + 1}.jpg`;
                    const isCoachReserved =
                      isActive &&
                      topCoachAction?.type === 'buy_reserved' &&
                      topCoachAction.idx === idx;
                    return (
                      <div
                        key={idx}
                        className={`reserved-thumb ${buyAct ? 'buyable' : ''} ${
                          isCoachReserved ? 'coach-top-card' : ''
                        }`}
                        onClick={() => buyAct && onExecuteAction(buyAct)}
                        title={
                          buyAct
                            ? `Click to buy reserved card #${rc.card.id + 1} (${rc.card.points} VP)`
                            : `Reserved card #${rc.card.id + 1} (${rc.is_public ? 'face-up' : 'blind'})`
                        }
                      >
                        <img
                          src={rc.is_public || isActive ? `/cards/dev/${rc.card.id}.jpg` : backSrc}
                          alt={`Reserved ${rc.card.id + 1}`}
                          className="reserved-thumb-img"
                          draggable={false}
                        />
                        {!rc.is_public && <span className="blind-lock">🔒</span>}
                        {buyAct && <span className="res-buy-overlay">BUY</span>}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
