import React from 'react';
import {
  SEAT_COLORS,
  type ActionData,
  type AvailableModel,
  type GameStateData,
  type MoveGrade,
  type SolveReportData,
} from '../types';

interface SolverPanelProps {
  state: GameStateData;
  report: SolveReportData | null;
  solving: boolean;
  simulations: number;
  cfrIterations: number;
  useEndgame: boolean;
  showCoachHints: boolean;
  modelMode: string;
  availableModels: AvailableModel[];
  lastGrade: MoveGrade | null;
  moveLog: string[];
  onSimulationsChange: (n: number) => void;
  onCfrChange: (n: number) => void;
  onUseEndgameChange: (v: boolean) => void;
  onShowCoachHintsChange: (v: boolean) => void;
  onModelModeChange: (mode: string) => void;
  onSolve: () => void;
  onStepGto: (sampleMixed: boolean) => void;
  onExecuteAction: (action: ActionData) => void;
}

export const SolverPanel: React.FC<SolverPanelProps> = ({
  state,
  report,
  solving,
  simulations,
  cfrIterations,
  useEndgame,
  showCoachHints,
  modelMode,
  availableModels,
  lastGrade,
  moveLog,
  onSimulationsChange,
  onCfrChange,
  onUseEndgameChange,
  onShowCoachHintsChange,
  onModelModeChange,
  onSolve,
  onStepGto,
  onExecuteAction,
}) => {
  const topMove = report && report.moves.length > 0 ? report.moves[0] : null;

  return (
    <aside className="solver-panel">
      <div className="solver-header">
        <div>
          <h2>ML Coach & GTO Solver</h2>
          <p className="solver-sub">
            Player {state.current_player + 1} to act • Round {state.round}
            {state.final_round ? ' • FINAL ROUND' : ''}
          </p>
        </div>
        <button
          className="btn-primary"
          disabled={solving || state.is_terminal}
          onClick={onSolve}
        >
          {solving ? 'Thinking…' : 'Ask Coach'}
        </button>
      </div>

      {/* Coach Brain Switcher (Hybrid GTO vs Trained PyTorch Neural Models) */}
      <div className="brain-bar">
        <label className="ctrl-field">
          <span>Coach Brain</span>
          <select value={modelMode} onChange={(e) => onModelModeChange(e.target.value)}>
            <option value="hybrid">Hybrid GTO (IS-MCTS + 4p CFR + Exact Endgame)</option>
            {availableModels.map((m) => (
              <option key={m.id} value={m.id}>
                ML: {m.label}
              </option>
            ))}
          </select>
        </label>
        <label className="ctrl-check" title="Highlight recommended chips and cards directly on the board">
          <input
            type="checkbox"
            checked={showCoachHints}
            onChange={(e) => onShowCoachHintsChange(e.target.checked)}
          />
          <span>Board Hints</span>
        </label>
      </div>

      {/* Fixed-Height Live Move Grader Slot (prevents vertical bounce!) */}
      <div className="grade-slot">
        {lastGrade ? (
          <div className={`grade-banner grade-${lastGrade.verdict}`}>
            <div className="grade-head">
              <span className="grade-pill">
                {lastGrade.verdict === 'optimal'
                  ? '★ GTO OPTIMAL'
                  : lastGrade.verdict === 'good'
                  ? '✓ GOOD MOVE'
                  : lastGrade.verdict === 'inaccuracy'
                  ? '⚠ INACCURACY'
                  : '✗ BLUNDER'}
              </span>
              <span className="grade-dev">
                P{lastGrade.player + 1}: {lastGrade.playedLabel} (
                {lastGrade.deltaEv >= -0.0005 ? '0.0%' : `${(lastGrade.deltaEv * 100).toFixed(1)}%`} EV)
              </span>
            </div>
            {lastGrade.verdict !== 'optimal' && lastGrade.playedLabel !== lastGrade.bestLabel && (
              <div className="grade-alt">
                Coach preferred: <strong>{lastGrade.bestLabel}</strong>
              </div>
            )}
          </div>
        ) : (
          <div className="grade-placeholder">
            Play any move manually to get an instant GTO grade • Use ◀ / ▶ keys to time-travel
          </div>
        )}
      </div>

      {/* Fixed-Height ML Coach Recommendation Card */}
      <div className="coach-card">
        {report && topMove && !state.is_terminal ? (
          <>
            <div className="coach-card-top">
              <div>
                <div className="coach-kicker">
                  COACH FOR PLAYER {state.current_player + 1}
                  {report.using_neural_net ? ` • ${report.neural_net_name}` : ''}
                </div>
                <div className="coach-headline">{report.coach_summary || topMove.action.label}</div>
              </div>
              <button
                className="btn-coach-do"
                disabled={solving}
                onClick={() => onExecuteAction(topMove.action)}
                title="Execute the Coach's top recommended move right now"
              >
                Do It →
              </button>
            </div>

            {report.coach_reasons && report.coach_reasons.length > 0 && (
              <ul className="coach-reasons">
                {report.coach_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            )}

            <div className="coach-stats-row">
              <span>
                GTO Freq: <strong>{(topMove.gto_frequency * 100).toFixed(1)}%</strong>
              </span>
              <span>
                Win EV: <strong>{(topMove.ev_win_prob * 100).toFixed(1)}%</strong>
              </span>
              <span>
                {report.elapsed_ms} ms • ε-Gap {(report.epsilon_nash_gap * 100).toFixed(2)}%
              </span>
            </div>
          </>
        ) : (
          <div className="coach-idle">
            {state.is_terminal
              ? 'Game finished! Use the Replay bar above to scrub back and inspect any turning point.'
              : 'Analyzing position…'}
          </div>
        )}
      </div>

      {/* Solver Parameters */}
      <div className="solver-controls">
        <label className="ctrl-field">
          <span>IS-MCTS Sims</span>
          <select
            value={simulations}
            onChange={(e) => onSimulationsChange(Number(e.target.value))}
          >
            <option value={400}>400 (Instant)</option>
            <option value={1600}>1,600 (Fast)</option>
            <option value={4000}>4,000 (Deep)</option>
            <option value={8000}>8,000 (Pro)</option>
          </select>
        </label>
        <label className="ctrl-field">
          <span>CFR Iters</span>
          <select
            value={cfrIterations}
            onChange={(e) => onCfrChange(Number(e.target.value))}
          >
            <option value={200}>200</option>
            <option value={400}>400</option>
            <option value={800}>800</option>
            <option value={1500}>1,500</option>
          </select>
        </label>
        <label className="ctrl-check">
          <input
            type="checkbox"
            checked={useEndgame}
            onChange={(e) => onUseEndgameChange(e.target.checked)}
          />
          <span>Exact Endgame</span>
        </label>
      </div>

      <div className="solver-play-row">
        <button
          className="btn-secondary"
          disabled={solving || state.is_terminal}
          onClick={() => onStepGto(false)}
        >
          Play Best GTO
        </button>
        <button
          className="btn-secondary"
          disabled={solving || state.is_terminal}
          onClick={() => onStepGto(true)}
          title="Sample an action according to the GTO mixed strategy frequencies"
        >
          Sample Mixed GTO
        </button>
      </div>

      {report ? (
        <>
          {/* Mode Badges */}
          <div className="mode-row">
            <span className={`mode-badge ${report.endgame_exact ? 'exact' : ''}`}>
              {report.solver_mode}
            </span>
            {report.forced_win && <span className="forced-badge">FORCED WIN</span>}
            {report.using_neural_net && (
              <span className="nn-badge">PyTorch NN Active</span>
            )}
          </div>

          {/* 4-Player Win Equity Stacked Bar */}
          <div className="equity-section">
            <div className="eq-header">
              <span>4-Player Equilibrium Win Equity</span>
            </div>
            <div className="eq-bar">
              {report.root_equity.map((eq, i) => (
                <div
                  key={i}
                  className="eq-seg"
                  style={{
                    width: `${Math.max(eq * 100, 0)}%`,
                    background: SEAT_COLORS[i],
                  }}
                  title={`Player ${i + 1}: ${(eq * 100).toFixed(1)}%`}
                >
                  {eq >= 0.1 ? `P${i + 1} ${(eq * 100).toFixed(0)}%` : ''}
                </div>
              ))}
            </div>
            <div className="eq-legend">
              {report.root_equity.map((eq, i) => (
                <span key={i} style={{ color: SEAT_COLORS[i] }}>
                  P{i + 1}: {(eq * 100).toFixed(1)}%
                </span>
              ))}
            </div>
          </div>

          {/* GTO Wizard Strategy Table (ALL legal moves with distinct EVs) */}
          <div className="gto-table-wrap">
            <div className="gto-table-head">
              <span>All {report.moves.length} Legal Actions (Click to Play)</span>
              <span className="num">GTO %</span>
              <span className="num">Win EV</span>
              <span className="num">ΔEV</span>
            </div>
            <div className="gto-rows" style={{ maxHeight: 380, overflowY: 'auto' }}>
              {report.moves.map((m, idx) => {
                const freqPct = m.gto_frequency * 100;
                const evPct = m.ev_win_prob * 100;
                const dEvPct = m.delta_ev * 100;
                const deltaClass =
                  dEvPct > -0.4 ? 'delta-opt' : dEvPct > -3.0 ? 'delta-ok' : 'delta-bad';

                return (
                  <div
                    key={idx}
                    className={`gto-row ${idx === 0 ? 'top-move' : ''}`}
                    onClick={() => onExecuteAction(m.action)}
                    title={`Click to play "${m.action.label}" | Visits: ${m.mcts_visits} | 4p Equity: ${m.equity_4p
                      .map((v, i) => `P${i + 1}:${(v * 100).toFixed(1)}%`)
                      .join(' ')}`}
                  >
                    <div
                      className="freq-bg"
                      style={{ width: `${Math.min(freqPct, 100)}%` }}
                    />
                    <div className="gto-act-cell">
                      <span className="gto-act-label">{m.action.label}</span>
                      {m.tags.length > 0 && (
                        <div className="tag-list">
                          {m.tags.slice(0, 2).map((t, ti) => (
                            <span key={ti} className="strat-tag">
                              {t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    <span className="num freq-val">{freqPct.toFixed(1)}%</span>
                    <span className="num">{evPct.toFixed(1)}%</span>
                    <span className={`num ${deltaClass}`}>
                      {dEvPct >= -0.05 ? '0.0%' : `${dEvPct.toFixed(1)}%`}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Principal Variation */}
          {report.principal_variation.length > 0 && (
            <div className="pv-box">
              <div className="pv-label">Principal Variation (Best Line)</div>
              <div className="pv-line">
                {report.principal_variation.map((a, i) => (
                  <span key={i} className="pv-step">
                    {i > 0 ? ' → ' : ''}
                    {a.label}
                  </span>
                ))}
              </div>
            </div>
          )}
        </>
      ) : (
        <div className="solver-empty">
          Click <strong>Ask Coach</strong> to analyze this turn.
        </div>
      )}

      {/* Move History */}
      {moveLog.length > 0 && (
        <div className="log-box">
          <div className="pv-label">Move Log</div>
          <div className="log-entries">
            {moveLog
              .slice()
              .reverse()
              .slice(0, 8)
              .map((entry, i) => (
                <div key={i} className="log-item">
                  {entry}
                </div>
              ))}
          </div>
        </div>
      )}
    </aside>
  );
};
