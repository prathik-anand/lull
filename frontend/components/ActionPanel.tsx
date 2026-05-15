'use client';
import { motion } from 'framer-motion';
import { useState } from 'react';
import { useDemo } from '@/lib/store';
import { approveAction } from '@/lib/api';

export function ActionPanel() {
  const action = useDemo((s) => s.action);
  const phase = useDemo((s) => s.phase);
  const [submitting, setSubmitting] = useState(false);

  const active = phase === 'action' && !!action;
  const dimmed = phase === 'thinking' || phase === 'hook';
  const opacity = dimmed ? 0.3 : 1;

  async function onApprove() {
    if (!action) return;
    setSubmitting(true);
    try {
      await approveAction('P-25-3401', action.action_id);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <motion.aside
      animate={{ opacity }}
      transition={{ duration: 0.24, ease: [0.4, 0, 0.2, 1] }}
      className="w-[320px] shrink-0 bg-surface border border-border rounded-md p-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-widest text-text-muted">Action</p>
      {!action ? (
        <p className="mt-4 font-mono text-xs text-text-muted">— waiting for hypothesis —</p>
      ) : (
        <>
          <p className="mt-3 text-text text-base font-medium leading-snug">{action.label}</p>
          <div className="mt-3 rounded border border-border bg-surface2 p-3 font-mono text-xs">
            <div className="flex items-center justify-between">
              <span className="text-text-muted">target</span>
              <span className="text-text">{action.target}</span>
            </div>
            {action.diff_summary && (
              <div className="mt-1.5 flex items-center justify-between">
                <span className="text-text-muted">diff</span>
                <span className="text-text">{action.diff_summary}</span>
              </div>
            )}
            <div className="mt-3 flex items-center gap-4">
              <Badge ok={action.sast_clean} label="SAST" />
              <Badge ok={action.secrets_clean} label="Secrets" />
            </div>
          </div>
          <button
            onClick={onApprove}
            disabled={!active || submitting}
            className="mt-5 w-full rounded-md bg-action-prim px-4 py-3 text-bg font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:brightness-110 transition"
          >
            {submitting ? 'Approving…' : `▶ ${action.label}`}
          </button>
          <p className="mt-3 font-mono text-[11px] text-text-muted text-center">
            Lull will not execute without your click.
          </p>
        </>
      )}
    </motion.aside>
  );
}

function Badge({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-text-muted">
      <span className={`h-2 w-2 rounded-full ${ok ? 'bg-ok' : 'bg-sev-p1'}`} />
      {label}
    </span>
  );
}
