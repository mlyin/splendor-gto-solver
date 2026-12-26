import React, { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api';
import { GameBoard } from './components/GameBoard';
import { PlayerInspectorModal } from './components/PlayerInspectorModal';
import { PlayerPanel } from './components/PlayerPanel';
import { ReplayBar } from './components/ReplayBar';
import { SolverPanel } from './components/SolverPanel';
import { StateEditor } from './components/StateEditor';
import type {
  AcquisitionEventData,
  ActionData,
  ExpansionConfig,
  GameStateData,
  HealthResponse,
  MoveGrade,
  PresetMeta,
  SessionResponse,
  SolveReportData,
  TimelinePoint,
} from './types';

function sameAction(a: ActionData, b: ActionData): boolean {
  return (
    a.type === b.type &&
    a.mask === b.mask &&
    a.color === b.color &&
    a.slot === b.slot &&
    a.deck === b.deck &&
    a.idx === b.idx &&
    a.double_golds === b.double_golds &&
    a.from === b.from &&
    a.to === b.to &&
    a.token === b.token
  );
}

export const App: React.FC = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [presets, setPresets] = useState<PresetMeta[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [state, setState] = useState<GameStateData | null>(null);
  const [legalActions, setLegalActions] = useState<ActionData[]>([]);
  const [moveLog, setMoveLog] = useState<string[]>([]);
  const [acquisitions, setAcquisitions] = useState<AcquisitionEventData[]>([]);
  const [timelineIndex, setTimelineIndex] = useState<number>(0);
  const [timelineLen, setTimelineLen] = useState<number>(1);
  const [timeline, setTimeline] = useState<TimelinePoint[]>([]);
  const [lastActionLabel, setLastActionLabel] = useState<string>('Initial Deal');
  const [inspectSeat, setInspectSeat] = useState<number | null>(null);
  const [report, setReport] = useState<SolveReportData | null>(null);
  const [solving, setSolving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [expansions, setExpansions] = useState<ExpansionConfig>({
    cities: false,
    trading_posts: false,
    orient: false,
    strongholds: false,
  });
  const [selectedPreset, setSelectedPreset] = useState<string>('base_opening');
  const [simulations, setSimulations] = useState<number>(1600);
  const [cfrIterations, setCfrIterations] = useState<number>(400);
  const [useEndgame, setUseEndgame] = useState<boolean>(true);
  const [selectedGems, setSelectedGems] = useState<number[]>([]);
  const [editorOpen, setEditorOpen] = useState<boolean>(false);
  const [autoRunning, setAutoRunning] = useState<boolean>(false);
  const [autoDelayMs, setAutoDelayMs] = useState<number>(700);
  const [showCoachHints, setShowCoachHints] = useState<boolean>(true);
  const [modelMode, setModelMode] = useState<string>('hybrid');
  const [lastGrade, setLastGrade] = useState<MoveGrade | null>(null);
  const autoRef = useRef<boolean>(false);
  const autoDelayRef = useRef<number>(700);
  autoDelayRef.current = autoDelayMs;

  const applySessionPayload = useCallback((res: SessionResponse) => {
    setSessionId(res.session_id);
    setState(res.state);
    setLegalActions(res.legal_actions);
    setMoveLog(res.move_log);
    setAcquisitions(res.acquisitions || []);
    setTimelineIndex(res.timeline_index ?? 0);
    setTimelineLen(res.timeline_len ?? 1);
    setTimeline(res.timeline || []);
    setLastActionLabel(res.last_action_label || 'Initial Deal');
  }, []);

  const runSolve = useCallback(
    async (sid: string, sims = simulations, cfr = cfrIterations, eg = useEndgame) => {
      setSolving(true);
      setError(null);
      try {
        const rep = await api.solve({
          session_id: sid,
          simulations: sims,
          cfr_iterations: cfr,
          use_endgame_solver: eg,
        });
        setReport(rep);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setSolving(false);
      }
    },
    [simulations, cfrIterations, useEndgame]
  );

  const startGame = useCallback(
    async (opts: { preset?: string; expansions?: ExpansionConfig }) => {
      setAutoRunning(false);
      autoRef.current = false;
      setSelectedGems([]);
      setLastGrade(null);
      setError(null);
      try {
        const res = await api.newGame(opts);
        applySessionPayload(res);
        setExpansions(res.state.expansions);
        await runSolve(res.session_id);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [runSolve, applySessionPayload]
  );

  useEffect(() => {
    (async () => {
      try {
        const [h, cat] = await Promise.all([api.health(), api.catalog()]);
        setHealth(h);
        setPresets(cat.presets || []);
        await startGame({ preset: 'base_opening' });
      } catch (e: unknown) {
        setError(
          `Cannot reach Rust Solver API at /api (${e instanceof Error ? e.message : String(e)})`
        );
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleToggleGem = (color: number) => {
    setSelectedGems((prev) => {
      // Allow selecting same color twice if >=4 in bank and nothing else selected
      if (prev.length === 1 && prev[0] === color && state && state.bank_gems[color] >= 4) {
        return [color, color];
      }
      if (prev.includes(color)) {
        return prev.filter((c) => c !== color);
      }
      // If currently holding a pair, reset to new single
      if (prev.length === 2 && prev[0] === prev[1]) {
        return [color];
      }
      if (prev.length >= 3) {
        return [prev[1], prev[2], color];
      }
      return [...prev, color];
    });
  };

  const handleExecuteAction = async (action: ActionData) => {
    if (!sessionId) return;
    // Grade the user's chosen move against the current ML Coach report!
    if (state && report && report.moves.length > 0) {
      const matched = report.moves.find((m) => sameAction(m.action, action));
      const best = report.moves[0];
      if (matched) {
        const dEv = matched.delta_ev;
        const verdict: MoveGrade['verdict'] =
          dEv >= -0.005 ? 'optimal' : dEv >= -0.02 ? 'good' : dEv >= -0.05 ? 'inaccuracy' : 'blunder';
        setLastGrade({
          player: state.current_player,
          playedLabel: action.label,
          bestLabel: best.action.label,
          deltaEv: dEv,
          verdict,
        });
      }
    }
    setSelectedGems([]);
    setError(null);
    try {
      const res = await api.applyAction(sessionId, action);
      applySessionPayload(res);
      if (!res.state.is_terminal) {
        await runSolve(sessionId);
      } else {
        setReport(null);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const handleModelModeChange = async (mode: string) => {
    setModelMode(mode);
    setError(null);
    try {
      const res = await api.selectModel(mode);
      setHealth((prev) => (prev ? { ...prev, neural_model: res.neural_model } : prev));
      if (sessionId && state && !state.is_terminal) {
        await runSolve(sessionId);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const handleStepGto = async (sampleMixed: boolean) => {
    if (!sessionId || !state || state.is_terminal) return;
    setSolving(true);
    setSelectedGems([]);
    setError(null);
    try {
      const res = await api.stepGto({
        session_id: sessionId,
        simulations,
        sample_mixed: sampleMixed,
      });
      applySessionPayload(res);
      setReport(res.report);
      return res.state;
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
      return null;
    } finally {
      setSolving(false);
    }
  };

  const handleToggleAutoPlay = async () => {
    if (autoRef.current) {
      autoRef.current = false;
      setAutoRunning(false);
      return;
    }
    if (!sessionId || !state || state.is_terminal) return;
    autoRef.current = true;
    setAutoRunning(true);
    let cur = state;
    while (autoRef.current && cur && !cur.is_terminal) {
      const next = await handleStepGto(true);
      if (!next || next.is_terminal) break;
      cur = next;
      await new Promise((r) => setTimeout(r, autoDelayRef.current));
    }
    autoRef.current = false;
    setAutoRunning(false);
  };

  const handleSeek = useCallback(
    async (step: number) => {
      if (!sessionId) return;
      autoRef.current = false;
      setAutoRunning(false);
      setSelectedGems([]);
      setLastGrade(null);
      try {
        const res = await api.seek(sessionId, step);
        applySessionPayload(res);
        if (!res.state.is_terminal) {
          await runSolve(sessionId);
        } else {
          setReport(null);
        }
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [sessionId, applySessionPayload, runSolve]
  );

  // Left/Right arrow keyboard shortcuts for smooth step-by-step time travel
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (editorOpen || inspectSeat !== null) return;
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
      if (e.key === 'ArrowLeft' && timelineIndex > 0) {
        e.preventDefault();
        handleSeek(timelineIndex - 1);
      } else if (e.key === 'ArrowRight' && timelineIndex + 1 < timelineLen) {
        e.preventDefault();
        handleSeek(timelineIndex + 1);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [editorOpen, inspectSeat, timelineIndex, timelineLen, handleSeek]);

  const handleUndo = async () => {
    if (!sessionId) return;
    await handleSeek(Math.max(0, timelineIndex - 1));
  };

  const handleApplyEdit = async (patch: unknown) => {
    if (!sessionId) return;
    const res = await api.editState(sessionId, patch);
    applySessionPayload(res);
    await runSolve(sessionId);
  };

  const toggleExpansion = (key: keyof ExpansionConfig) => {
    const next = { ...expansions, [key]: !expansions[key] };
    setExpansions(next);
    setSelectedPreset('custom');
    startGame({ expansions: next });
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-gem">◆</div>
          <div>
            <h1>Splendor GTO Studio</h1>
            <span className="brand-sub">
              4-Player Equilibrium Solver • Hybrid IS-MCTS + DCFR + Exact Endgame
              {health?.neural_model ? ` • NN: ${health.neural_model}` : ''}
            </span>
          </div>
        </div>

        <div className="exp-toggles">
          {(
            [
              ['cities', 'Cities'],
              ['trading_posts', 'Trading Posts'],
              ['orient', 'The Orient'],
              ['strongholds', 'Strongholds'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              className={`exp-pill ${expansions[key] ? 'on' : ''}`}
              onClick={() => toggleExpansion(key)}
            >
              {expansions[key] ? '✓ ' : ''}
              {label}
            </button>
          ))}
        </div>

        <div className="top-actions">
          <select
            className="preset-select"
            value={selectedPreset}
            onChange={(e) => {
              const p = e.target.value;
              setSelectedPreset(p);
              if (p === 'custom') {
                startGame({ expansions });
              } else {
                startGame({ preset: p });
              }
            }}
          >
            {presets.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
            <option value="custom">Custom Expansions</option>
          </select>

          <button
            className="btn-secondary"
            onClick={() =>
              selectedPreset === 'custom'
                ? startGame({ expansions })
                : startGame({ preset: selectedPreset })
            }
          >
            New Deal
          </button>
          <button className="btn-secondary" onClick={handleUndo} disabled={!sessionId}>
            Undo
          </button>
          <button
            className="btn-secondary"
            onClick={() => setEditorOpen(true)}
            disabled={!state}
          >
            Edit State
          </button>
          <a
            className="btn-episode"
            href="/Splendor_4P_GTO_Solver_Complete_Guide.pdf"
            target="_blank"
            rel="noreferrer"
            title="Read the complete 18-page technical PDF handbook explaining every algorithm, equation, expansion rule, and neural network detail"
          >
            📄 PDF Guide
          </a>
          <a
            className="btn-episode"
            href="/episode.html"
            target="_blank"
            rel="noreferrer"
            title="Watch the 1080p60 3Blue1Brown-style Manim episode explaining how the 4p GTO solver works"
          >
            ▶ 3b1b Episode
          </a>
          <button
            className={`btn-secondary ${autoRunning ? 'danger' : ''}`}
            onClick={handleToggleAutoPlay}
            disabled={!state || state.is_terminal}
          >
            {autoRunning ? 'Pause Auto' : 'Auto-Play 4p GTO'}
          </button>
        </div>
      </header>

      {state && (
        <ReplayBar
          timelineIndex={timelineIndex}
          timelineLen={timelineLen}
          timeline={timeline}
          lastActionLabel={lastActionLabel}
          autoRunning={autoRunning}
          autoDelayMs={autoDelayMs}
          onSeek={handleSeek}
          onAutoDelayChange={setAutoDelayMs}
        />
      )}

      {error && <div className="error-bar">{error}</div>}

      {state ? (
        <main className="workspace">
          <section className="left-column">
            <GameBoard
              state={state}
              legalActions={legalActions}
              report={report}
              showCoachHints={showCoachHints}
              lastActionLabel={lastActionLabel}
              selectedGems={selectedGems}
              onToggleGem={handleToggleGem}
              onExecuteAction={handleExecuteAction}
            />
            <PlayerPanel
              state={state}
              legalActions={legalActions}
              report={report}
              acquisitions={acquisitions}
              showCoachHints={showCoachHints}
              onExecuteAction={handleExecuteAction}
              onInspectPlayer={setInspectSeat}
            />
          </section>

          <SolverPanel
            state={state}
            report={report}
            solving={solving}
            simulations={simulations}
            cfrIterations={cfrIterations}
            useEndgame={useEndgame}
            showCoachHints={showCoachHints}
            modelMode={modelMode}
            availableModels={health?.available_models || []}
            lastGrade={lastGrade}
            moveLog={moveLog}
            onSimulationsChange={setSimulations}
            onCfrChange={setCfrIterations}
            onUseEndgameChange={setUseEndgame}
            onShowCoachHintsChange={setShowCoachHints}
            onModelModeChange={handleModelModeChange}
            onSolve={() => sessionId && runSolve(sessionId)}
            onStepGto={handleStepGto}
            onExecuteAction={handleExecuteAction}
          />
        </main>
      ) : (
        <div className="loading-screen">Connecting to Rust Splendor GTO Engine…</div>
      )}

      {editorOpen && state && (
        <StateEditor
          state={state}
          onApply={handleApplyEdit}
          onClose={() => setEditorOpen(false)}
        />
      )}

      {inspectSeat !== null && state && (
        <PlayerInspectorModal
          player={state.players[inspectSeat]}
          acquisitions={acquisitions}
          onClose={() => setInspectSeat(null)}
        />
      )}
    </div>
  );
};
