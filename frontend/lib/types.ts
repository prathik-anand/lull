export type Phase = 'hook' | 'thinking' | 'action' | 'resolving' | 'closed' | 'idle';

export type Citation = {
  kind: 'trace' | 'deploy' | 'memory';
  id: string;
  label: string;
};

export type Signal = {
  text: string;
  metric?: string;
  window?: string;
  citations: Citation[];
};

export type ContextItem = {
  kind: 'deploy' | 'memory' | 'config';
  title: string;
  detail: string;
  age: string;
  citation: Citation;
};

export type Hypothesis = {
  text: string;
  confidence: number;
  citations: Citation[];
};

export type Action = {
  action_id: string;
  label: string;
  kind: 'gitlab.revert_mr' | 'config.revert' | 'runbook.step';
  target: string;
  diff_summary?: string;
  sast_clean: boolean;
  secrets_clean: boolean;
};

export type Span = {
  id: string;
  name: string;
  state: 'in_flight' | 'completed' | 'failed';
  duration_s: number | null;
  attrs: Record<string, unknown>;
  started_at: number;
};

export type StatusEvent = { label: string; detail?: string };

export type EvalScore = {
  faithfulness: number;
  groundedness: number;
  rubric: string;
};
