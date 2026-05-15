'use client';

import { create } from 'zustand';
import type { Action, ContextItem, EvalScore, Hypothesis, Phase, Signal, Span, StatusEvent } from './types';

type Store = {
  phase: Phase;
  signal: Signal | null;
  context: ContextItem[];
  hypothesis: Hypothesis | null;
  action: Action | null;
  spans: Span[];
  statuses: StatusEvent[];
  evalScore: EvalScore | null;
  mttrSeconds: number;
  setPhase: (p: Phase) => void;
  setSignal: (s: Signal) => void;
  setContext: (c: ContextItem[]) => void;
  setHypothesis: (h: Hypothesis) => void;
  setAction: (a: Action) => void;
  setEval: (e: EvalScore) => void;
  upsertSpan: (s: Span) => void;
  appendStatus: (s: StatusEvent) => void;
  tickMttr: () => void;
  reset: () => void;
};

const initial = {
  phase: 'idle' as Phase,
  signal: null,
  context: [],
  hypothesis: null,
  action: null,
  spans: [] as Span[],
  statuses: [] as StatusEvent[],
  evalScore: null,
  mttrSeconds: 0,
};

export const useDemo = create<Store>((set) => ({
  ...initial,
  setPhase: (phase) => set({ phase }),
  setSignal: (signal) => set({ signal }),
  setContext: (context) => set({ context }),
  setHypothesis: (hypothesis) => set({ hypothesis }),
  setAction: (action) => set({ action }),
  setEval: (evalScore) => set({ evalScore }),
  upsertSpan: (s) =>
    set((st) => {
      const idx = st.spans.findIndex((x) => x.id === s.id);
      if (idx === -1) return { spans: [...st.spans, s] };
      const next = st.spans.slice();
      next[idx] = s;
      return { spans: next };
    }),
  appendStatus: (s) => set((st) => ({ statuses: [...st.statuses, s] })),
  tickMttr: () => set((st) => ({ mttrSeconds: st.mttrSeconds + 1 })),
  reset: () => set(initial),
}));
