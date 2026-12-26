import React from 'react';
import { SEAT_COLORS, type TimelinePoint } from '../types';

interface ReplayBarProps {
  timelineIndex: number;
  timelineLen: number;
  timeline: TimelinePoint[];
  lastActionLabel: string;
  autoRunning: boolean;
  autoDelayMs: number;
  onSeek: (step: number) => void;
  onAutoDelayChange: (ms: number) => void;
}

export const ReplayBar: React.FC<ReplayBarProps> = ({
  timelineIndex,
  timelineLen,
  timeline,
  lastActionLabel,
  autoRunning,
  autoDelayMs,
  onSeek,
  onAutoDelayChange,
}) => {
  const maxStep = Math.max(0, timelineLen - 1);
  const atStart = timelineIndex <= 0;
  const atEnd = timelineIndex >= maxStep;
  const curPoint = timeline[timelineIndex];
  const actorColor =
    curPoint && curPoint.actor !== null ? SEAT_COLORS[curPoint.actor] : '#94a3b8';

  return (
    <div className="replay-bar">
      <div className="replay-controls">
        <button
          className="btn-vcr"
          disabled={atStart}
          onClick={() => onSeek(0)}
          title="Jump to Initial Deal (Step 0)"
        >
          ⏮
        </button>
        <button
          className="btn-vcr"
          disabled={atStart}
          onClick={() => onSeek(Math.max(0, timelineIndex - 4))}
          title="Back 4 actions (~1 round)"
        >
          ◀◀
        </button>
        <button
          className="btn-vcr"
          disabled={atStart}
          onClick={() => onSeek(Math.max(0, timelineIndex - 1))}
          title="Step Back 1 action (Left Arrow)"
        >
          ◀
        </button>

        <input
          type="range"
          className="replay-slider"
          min={0}
          max={maxStep}
          value={timelineIndex}
          disabled={maxStep === 0}
          onChange={(e) => onSeek(Number(e.target.value))}
          title="Scrub to any point in the game"
        />

        <button
          className="btn-vcr"
          disabled={atEnd}
          onClick={() => onSeek(Math.min(maxStep, timelineIndex + 1))}
          title="Step Forward 1 action (Right Arrow)"
        >
          ▶
        </button>
        <button
          className="btn-vcr"
          disabled={atEnd}
          onClick={() => onSeek(Math.min(maxStep, timelineIndex + 4))}
          title="Forward 4 actions (~1 round)"
        >
          ▶▶
        </button>
        <button
          className="btn-vcr"
          disabled={atEnd}
          onClick={() => onSeek(maxStep)}
          title="Jump to Latest Move"
        >
          ⏭
        </button>
      </div>

      <div className="replay-status">
        <span className="step-counter">
          Step <strong>{timelineIndex}</strong>/{maxStep}
        </span>
        <span className="step-dot" style={{ background: actorColor }} />
        <span className="step-label" title={lastActionLabel}>
          {lastActionLabel || 'Initial Deal'}
        </span>
        {!atEnd && (
          <span className="branch-pill" title="Viewing history — play any move to branch an alternate line">
            HISTORY VIEW
          </span>
        )}
      </div>

      <div className="replay-speed">
        <span className="speed-lbl">{autoRunning ? 'Playing:' : 'Auto Speed:'}</span>
        <select
          value={autoDelayMs}
          onChange={(e) => onAutoDelayChange(Number(e.target.value))}
          title="Delay between turns during Auto-Play 4p GTO"
        >
          <option value={1300}>Slow (1.3s)</option>
          <option value={700}>Normal (0.7s)</option>
          <option value={300}>Fast (0.3s)</option>
        </select>
      </div>
    </div>
  );
};
