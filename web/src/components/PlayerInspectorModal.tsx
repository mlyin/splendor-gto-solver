import React from 'react';
import {
  GEM_COLORS,
  GEM_NAMES,
  SEAT_COLORS,
  TRADING_POST_INFO,
  type AcquisitionEventData,
  type CardData,
  type PlayerData,
} from '../types';

interface PlayerInspectorModalProps {
  player: PlayerData;
  acquisitions: AcquisitionEventData[];
  onClose: () => void;
}

export const PlayerInspectorModal: React.FC<PlayerInspectorModalProps> = ({
  player,
  acquisitions,
  onClose,
}) => {
  const playerEvents = acquisitions.filter((e) => e.seat === player.seat);

  // Map card id -> round bought (for live-bought cards)
  const roundByCardId = new Map<number, number>();
  for (const ev of playerEvents) {
    if (ev.kind === 'card') {
      roundByCardId.set(ev.item_id, ev.round);
    }
  }

  // Group purchased cards by bonus color (+ satchel/special bucket)
  const grouped: Record<string, CardData[]> = {
    white: [],
    blue: [],
    green: [],
    red: [],
    black: [],
    other: [],
  };
  for (const card of player.purchased_cards || []) {
    if (card.bonus_color && grouped[card.bonus_color]) {
      grouped[card.bonus_color].push(card);
    } else {
      grouped.other.push(card);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card inspector-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <div className="inspector-title">
            <span className="seat-dot" style={{ background: SEAT_COLORS[player.seat] }} />
            <h3>Player {player.seat + 1} — Tableau & VP Breakdown</h3>
          </div>
          <button className="btn-ghost" onClick={onClose}>
            ✕
          </button>
        </div>

        {/* Exact VP Sources Summary */}
        <div className="vp-summary-strip">
          <div className="vp-stat-box total">
            <span className="vp-stat-num">{player.points} VP</span>
            <span className="vp-stat-lbl">Total Score</span>
          </div>
          <div className="vp-stat-box">
            <span className="vp-stat-num">{player.card_points} VP</span>
            <span className="vp-stat-lbl">From Cards ({player.card_count})</span>
          </div>
          <div className="vp-stat-box">
            <span className="vp-stat-num">{player.noble_points} VP</span>
            <span className="vp-stat-lbl">From Nobles ({player.nobles.length})</span>
          </div>
          <div className="vp-stat-box">
            <span className="vp-stat-num">{player.tp_points} VP</span>
            <span className="vp-stat-lbl">From Trading Posts</span>
          </div>
        </div>

        {/* Purchased Cards Grouped by Color Column (just like tabletop!) */}
        <div className="inspector-section">
          <div className="inspector-sec-head">
            Purchased Development Cards ({player.purchased_cards.length})
          </div>
          {player.purchased_cards.length === 0 ? (
            <div className="inspector-empty">No cards purchased yet.</div>
          ) : (
            <div className="inspector-stacks-grid">
              {GEM_COLORS.map((col, idx) => {
                const stack = grouped[col];
                if (stack.length === 0) return null;
                const colVp = stack.reduce((sum, c) => sum + c.points, 0);
                return (
                  <div key={col} className="inspector-col">
                    <div className="inspector-col-head">
                      <span className={`stat-pill bonus-pill gem-${col}`}>{player.bonuses[idx]}</span>
                      <span>{GEM_NAMES[idx]}</span>
                      {colVp > 0 && <span className="col-vp-badge">+{colVp} VP</span>}
                    </div>
                    <div className="inspector-card-stack">
                      {stack.map((c, ci) => {
                        const r = roundByCardId.get(c.id);
                        return (
                          <div
                            key={`${c.id}-${ci}`}
                            className="insp-card-wrap"
                            style={{ zIndex: ci + 1 }}
                            title={`Card #${c.id + 1} • ${c.points} VP${r ? ` • Bought Round ${r}` : ''}`}
                          >
                            <img
                              src={`/cards/dev/${c.id}.jpg`}
                              alt={`Card ${c.id + 1}`}
                              className="insp-card-img"
                              draggable={false}
                            />
                            {r !== undefined && <span className="round-stamp">R{r}</span>}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })}

              {grouped.other.length > 0 && (
                <div className="inspector-col">
                  <div className="inspector-col-head">
                    <span>Orient Satchels</span>
                  </div>
                  <div className="inspector-card-stack">
                    {grouped.other.map((c, ci) => {
                      const r = roundByCardId.get(c.id);
                      return (
                        <div key={`${c.id}-${ci}`} className="insp-card-wrap" style={{ zIndex: ci + 1 }}>
                          <img
                            src={`/cards/dev/${c.id}.jpg`}
                            alt={`Card ${c.id + 1}`}
                            className="insp-card-img"
                            draggable={false}
                          />
                          {r !== undefined && <span className="round-stamp">R{r}</span>}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Claimed Nobles, City & Unlocked Trading Posts */}
        {(player.nobles.length > 0 ||
          player.claimed_city ||
          player.trading_posts.some(Boolean)) && (
          <div className="inspector-section">
            <div className="inspector-sec-head">Claimed Patrons, Cities & Powers</div>
            <div className="inspector-patrons">
              {player.nobles.map((n) => (
                <div key={n.id} className="insp-noble">
                  <img src={`/cards/nobles/${n.id}.jpg`} alt={`Noble ${n.id + 1}`} />
                  <span>+{n.points} VP</span>
                </div>
              ))}
              {player.claimed_city && (
                <div className="insp-city">
                  <img
                    src={`/cards/cities/${player.claimed_city.id}.jpg`}
                    alt={player.claimed_city.name}
                  />
                  <span>City: {player.claimed_city.name}</span>
                </div>
              )}
              {TRADING_POST_INFO.map((tp) =>
                player.trading_posts[tp.id] ? (
                  <div key={tp.id} className="insp-tp">
                    <img src={`/cards/tp/${tp.id}.png`} alt={tp.name} />
                    <span>{tp.name}</span>
                  </div>
                ) : null
              )}
            </div>
          </div>
        )}

        {/* Chronological Acquisition Timeline (When they purchased each card / Noble / City / Power) */}
        <div className="inspector-section">
          <div className="inspector-sec-head">
            Purchase & VP Timeline ({playerEvents.length} recorded this game)
          </div>
          {playerEvents.length === 0 ? (
            <div className="inspector-empty">
              {player.purchased_cards.length > 0
                ? 'Starting cards came from the loaded preset. New purchases from this point on appear here with round timestamps.'
                : 'No acquisitions yet.'}
            </div>
          ) : (
            <div className="timeline-list">
              {playerEvents.map((ev, i) => (
                <div key={i} className="timeline-row">
                  <span className="tl-round">Round {ev.round}</span>
                  {ev.kind === 'card' && (
                    <img
                      src={`/cards/dev/${ev.item_id}.jpg`}
                      alt=""
                      className="tl-thumb"
                    />
                  )}
                  {ev.kind === 'noble' && (
                    <img
                      src={`/cards/nobles/${ev.item_id}.jpg`}
                      alt=""
                      className="tl-thumb square"
                    />
                  )}
                  {ev.kind === 'city' && (
                    <img
                      src={`/cards/cities/${ev.item_id}.jpg`}
                      alt=""
                      className="tl-thumb wide"
                    />
                  )}
                  {ev.kind === 'trading_post' && (
                    <img
                      src={`/cards/tp/${ev.item_id}.png`}
                      alt=""
                      className="tl-thumb wide"
                    />
                  )}
                  <span className="tl-summary">{ev.summary}</span>
                  <span className={`tl-vp ${ev.points_gained > 0 ? 'gained' : ''}`}>
                    {ev.points_gained > 0 ? `+${ev.points_gained} VP` : '+0 VP'}
                  </span>
                  <span className="tl-running">→ {ev.total_vp_after} VP</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
