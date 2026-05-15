import type {
  Action,
  ContextItem,
  EvalScore,
  Hypothesis,
  Phase,
  Signal,
  Span,
  StatusEvent,
} from './types';

// Talk to the backend DIRECTLY. The Next.js rewrite proxy buffers SSE chunks,
// which stalls EventSource — events arrive only on connection close. The backend
// sets permissive CORS, so the browser can hit it cross-origin in dev/demo.
// Falls back to same-origin (rewrite) only if the env var is unset.
const BACKEND =
  process.env.NEXT_PUBLIC_BACKEND_URL && process.env.NEXT_PUBLIC_BACKEND_URL.length > 0
    ? process.env.NEXT_PUBLIC_BACKEND_URL
    : '';

export type IncidentHandlers = {
  onPhase?: (phase: Phase) => void;
  onSignal?: (signal: Signal) => void;
  onContext?: (items: ContextItem[]) => void;
  onHypothesis?: (h: Hypothesis) => void;
  onAction?: (a: Action) => void;
  onStatus?: (s: StatusEvent) => void;
  onEval?: (e: EvalScore) => void;
};

export type TraceHandlers = {
  onSpan?: (span: Span) => void;
};

export function openIncidentStream(incidentId: string, h: IncidentHandlers): () => void {
  const es = new EventSource(`${BACKEND}/api/incident/stream/${incidentId}`);
  es.addEventListener('phase', (e) => {
    const data = JSON.parse((e as MessageEvent).data);
    h.onPhase?.(data.phase);
  });
  es.addEventListener('section', (e) => {
    const data = JSON.parse((e as MessageEvent).data);
    if (data.section === 'signal') h.onSignal?.(data.payload);
    else if (data.section === 'context') h.onContext?.(data.payload.items);
    else if (data.section === 'hypothesis') h.onHypothesis?.(data.payload);
    else if (data.section === 'action') h.onAction?.(data.payload);
  });
  es.addEventListener('status', (e) => {
    const data = JSON.parse((e as MessageEvent).data);
    h.onStatus?.(data);
  });
  es.addEventListener('eval', (e) => {
    const data = JSON.parse((e as MessageEvent).data);
    h.onEval?.({
      faithfulness: data.faithfulness,
      groundedness: data.groundedness,
      rubric: data.rubric,
    });
  });
  return () => es.close();
}

export function openTraceStream(h: TraceHandlers): () => void {
  const es = new EventSource(`${BACKEND}/api/trace/stream`);
  es.addEventListener('span', (e) => {
    const data = JSON.parse((e as MessageEvent).data);
    h.onSpan?.(data);
  });
  return () => es.close();
}

export async function replayIncident(incidentId: string): Promise<void> {
  await fetch(`${BACKEND}/api/incident/replay?incident_id=${encodeURIComponent(incidentId)}`, {
    method: 'POST',
  });
}

export async function approveAction(incidentId: string, actionId: string): Promise<void> {
  await fetch(`${BACKEND}/api/action/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ incident_id: incidentId, action_id: actionId }),
  });
}

export async function fetchHealth(): Promise<boolean> {
  try {
    const r = await fetch(`${BACKEND}/api/health`);
    return r.ok;
  } catch {
    return false;
  }
}
