'use client';
import { motion } from 'framer-motion';
import { useDemo } from '@/lib/store';

type Stage = { key: string; label: string };
const STAGES: Stage[] = [
  { key: 'merged', label: 'MR merged' },
  { key: 'pipeline_running', label: 'Pipeline deploying' },
  { key: 'resolved', label: 'Problem resolved' },
];

export function DeployTimeline() {
  const statuses = useDemo((s) => s.statuses);
  const phase = useDemo((s) => s.phase);
  const visible = phase === 'resolving' || phase === 'closed';
  if (!visible) return null;

  const reached = new Set(statuses.map((s) => s.label));
  const completedCount = STAGES.filter((s) => reached.has(s.key)).length;
  const progressPct = (completedCount / STAGES.length) * 100;

  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24, ease: 'easeOut' }}
      className="mt-3 rounded border border-border bg-surface2 p-4"
    >
      <p className="font-mono text-[11px] uppercase tracking-widest text-text-muted">
        Rollback in flight
      </p>
      <div className="mt-3 relative">
        <div className="absolute top-1/2 left-0 right-0 h-px -translate-y-1/2 bg-border" />
        <motion.div
          className="absolute top-1/2 left-0 h-px -translate-y-1/2 bg-accent"
          initial={{ width: 0 }}
          animate={{ width: `${progressPct}%` }}
          transition={{ duration: 0.4, ease: 'easeOut' }}
        />
        <ul className="relative flex justify-between">
          {STAGES.map((s) => {
            const done = reached.has(s.key);
            return (
              <li key={s.key} className="flex flex-col items-center gap-2">
                <span
                  className={`h-3 w-3 rounded-full ${
                    done ? 'bg-accent' : 'bg-surface border border-border'
                  }`}
                />
                <span
                  className={`font-mono text-[10px] tracking-wide ${
                    done ? 'text-text' : 'text-text-muted'
                  }`}
                >
                  {s.label}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </motion.div>
  );
}
