import React, { useState } from 'react';
import { GEM_SHORT, SEAT_COLORS, TRADING_POST_INFO, type GameStateData } from '../types';

interface StateEditorProps {
  state: GameStateData;
  onApply: (patch: unknown) => void;
  onClose: () => void;
}

export const StateEditor: React.FC<StateEditorProps> = ({ state, onApply, onClose }) => {
  const [bankGems, setBankGems] = useState<number[]>([...state.bank_gems]);
  const [bankGold, setBankGold] = useState<number>(state.bank_gold);
  const [currentPlayer, setCurrentPlayer] = useState<number>(state.current_player);
  const [finalRound, setFinalRound] = useState<boolean>(state.final_round);
  const [players, setPlayers] = useState(() =>
    state.players.map((p) => ({
      gems: [...p.gems],
      gold: p.gold,
      bonuses: [...p.bonuses],
      card_and_noble_points: p.card_and_noble_points,
      double_gold_cards: p.double_gold_cards,
      trading_posts_mask: p.trading_posts_mask,
      strongholds_in_supply: p.strongholds_in_supply,
    }))
  );

  const updatePlayer = (seat: number, updater: (p: typeof players[number]) => typeof players[number]) => {
    setPlayers((prev) => prev.map((p, i) => (i === seat ? updater(p) : p)));
  };

  const handleSave = () => {
    onApply({
      bank_gems: bankGems,
      bank_gold: bankGold,
      current_player: currentPlayer,
      final_round: finalRound,
      players,
    });
    onClose();
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>Custom Position Editor</h3>
          <button className="btn-ghost" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="editor-global">
          <label>
            Active Seat:
            <select value={currentPlayer} onChange={(e) => setCurrentPlayer(Number(e.target.value))}>
              {[0, 1, 2, 3].map((s) => (
                <option key={s} value={s}>
                  Player {s + 1}
                </option>
              ))}
            </select>
          </label>
          <label className="ctrl-check">
            <input
              type="checkbox"
              checked={finalRound}
              onChange={(e) => setFinalRound(e.target.checked)}
            />
            <span>Final Round Active</span>
          </label>
          <div className="editor-bank">
            <span>Bank:</span>
            {GEM_SHORT.map((lbl, c) => (
              <label key={c} className="tiny-num">
                {lbl}
                <input
                  type="number"
                  min={0}
                  max={7}
                  value={bankGems[c]}
                  onChange={(e) => {
                    const next = [...bankGems];
                    next[c] = Number(e.target.value);
                    setBankGems(next);
                  }}
                />
              </label>
            ))}
            <label className="tiny-num">
              Au
              <input
                type="number"
                min={0}
                max={5}
                value={bankGold}
                onChange={(e) => setBankGold(Number(e.target.value))}
              />
            </label>
          </div>
        </div>

        <div className="editor-players">
          {players.map((pl, seat) => (
            <div
              key={seat}
              className="editor-player-box"
              style={{ borderLeftColor: SEAT_COLORS[seat] }}
            >
              <div className="ep-head">
                <strong style={{ color: SEAT_COLORS[seat] }}>Player {seat + 1}</strong>
                <label className="tiny-num">
                  VP
                  <input
                    type="number"
                    min={0}
                    max={30}
                    value={pl.card_and_noble_points}
                    onChange={(e) =>
                      updatePlayer(seat, (p) => ({
                        ...p,
                        card_and_noble_points: Number(e.target.value),
                      }))
                    }
                  />
                </label>
                <label className="tiny-num">
                  Au
                  <input
                    type="number"
                    min={0}
                    max={5}
                    value={pl.gold}
                    onChange={(e) =>
                      updatePlayer(seat, (p) => ({ ...p, gold: Number(e.target.value) }))
                    }
                  />
                </label>
                {state.expansions.orient && (
                  <label className="tiny-num">
                    2G
                    <input
                      type="number"
                      min={0}
                      max={5}
                      value={pl.double_gold_cards}
                      onChange={(e) =>
                        updatePlayer(seat, (p) => ({
                          ...p,
                          double_gold_cards: Number(e.target.value),
                        }))
                      }
                    />
                  </label>
                )}
              </div>

              <div className="ep-row">
                <span>Gems:</span>
                {GEM_SHORT.map((lbl, c) => (
                  <label key={c} className="tiny-num">
                    {lbl}
                    <input
                      type="number"
                      min={0}
                      max={10}
                      value={pl.gems[c]}
                      onChange={(e) =>
                        updatePlayer(seat, (p) => {
                          const gems = [...p.gems];
                          gems[c] = Number(e.target.value);
                          return { ...p, gems };
                        })
                      }
                    />
                  </label>
                ))}
              </div>

              <div className="ep-row">
                <span>Bonuses:</span>
                {GEM_SHORT.map((lbl, c) => (
                  <label key={c} className="tiny-num">
                    {lbl}
                    <input
                      type="number"
                      min={0}
                      max={10}
                      value={pl.bonuses[c]}
                      onChange={(e) =>
                        updatePlayer(seat, (p) => {
                          const bonuses = [...p.bonuses];
                          bonuses[c] = Number(e.target.value);
                          return { ...p, bonuses };
                        })
                      }
                    />
                  </label>
                ))}
              </div>

              {state.expansions.trading_posts && (
                <div className="ep-tp">
                  {TRADING_POST_INFO.map((tp) => {
                    const checked = ((pl.trading_posts_mask >> tp.id) & 1) === 1;
                    return (
                      <label key={tp.id} className="tp-check">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() =>
                            updatePlayer(seat, (p) => ({
                              ...p,
                              trading_posts_mask: p.trading_posts_mask ^ (1 << tp.id),
                            }))
                          }
                        />
                        <span>{tp.req}</span>
                      </label>
                    );
                  })}
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="modal-foot">
          <button className="btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn-primary" onClick={handleSave}>
            Apply Position & Re-Solve
          </button>
        </div>
      </div>
    </div>
  );
};
