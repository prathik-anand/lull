'use client';
import { motion } from 'framer-motion';
import { useDemo } from '@/lib/store';

export function EvalPane() {
  const evalScore = useDemo((s) => s.evalScore);
  const phase = useDemo((s) => s.phase);
  const visible = phase === 'action' || phase === 'resolving' || phase === 'closed';

  return (
    <motion.section
      animate={{ opacity: visible ? 1 : 0 }}
      transition={{ duration: 0.24, ease: [0.4, 0, 0.2, 1] }}
      className="bg-surface border border-border rounded-md p-4 mt-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-widest text-text-muted">
        Hypothesis eval · Phoenix
      </p>
      {!evalScore ? (
        <p className="mt-3 font-mono text-xs text-text-muted">— scoring pending —</p>
      ) : (
        <>
          <Bar label="Faithfulness" value={evalScore.faithfulness} />
          <Bar label="Groundedness" value={evalScore.groundedness} />
          <p className="mt-3 font-mono text-[10px] text-text-muted leading-snug">
            {evalScore.rubric}
          </p>
        </>
      )}
    </motion.section>
  );
}

function Bar({ label, value }: { label: string; value: number }) {
  const pct = Math.round(value * 100);
  return (
    <div className="mt-3">
      <div className="flex items-baseline justify-between">
        <span className="font-mono text-[11px] text-text-muted uppercase tracking-widest">
          {label}
        </span>
        <span className="font-mono text-sm text-text tabular-nums">{value.toFixed(2)}</span>
      </div>
      <div className="mt-1 h-1.5 rounded-full bg-surface2 overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
          className="h-full bg-accent-muted"
        />
      </div>
    </div>
  );
}
