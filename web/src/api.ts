import type {
  ActionData,
  CatalogResponse,
  ExpansionConfig,
  HealthResponse,
  SessionResponse,
  SolveReportData,
} from './types';

const API_BASE = '';

async function req<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data as T;
}

export const api = {
  health: () => req<HealthResponse>('/api/health'),
  catalog: () => req<CatalogResponse>('/api/catalog'),
  newGame: (opts: { expansions?: ExpansionConfig; preset?: string; seed?: number }) =>
    req<SessionResponse>('/api/game/new', opts),
  applyAction: (session_id: string, action: ActionData) =>
    req<SessionResponse>('/api/game/action', { session_id, action }),
  undo: (session_id: string) => req<SessionResponse>('/api/game/undo', { session_id }),
  seek: (session_id: string, step: number) =>
    req<SessionResponse>('/api/game/seek', { session_id, step }),
  editState: (session_id: string, patch: unknown) =>
    req<SessionResponse>('/api/game/edit', { session_id, patch }),
  solve: (opts: {
    session_id: string;
    simulations: number;
    cfr_iterations: number;
    use_endgame_solver: boolean;
  }) => req<SolveReportData>('/api/solve', opts),
  stepGto: (opts: { session_id: string; simulations: number; sample_mixed: boolean }) =>
    req<SessionResponse & { played_action: ActionData; report: SolveReportData }>(
      '/api/game/step_gto',
      opts
    ),
  selectModel: (mode: string) =>
    req<{ status: string; neural_model: string | null }>('/api/model/select', { mode }),
};
