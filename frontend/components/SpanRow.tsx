'use client';
import { motion } from 'framer-motion';
import type { Span } from '@/lib/types';

export function SpanRow({ span }: { span: Span }) {
  const icon =
    span.state === 'in_flight' ? (
      <span className="h-2 w-2 rounded-full bg-accent animate-[pulse_1.2s_ease-in-out_infinite]" />
    ) : span.state === 'completed' ? (
      <span className="h-2 w-2 rounded-full bg-ok" />
    ) : (
      <span className="h-2 w-2 rounded-full bg-sev-p1" />
    );
  const duration = span.duration_s != null ? `${span.duration_s.toFixed(1)}s` : '—';
  return (
    <motion.li
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.14, ease: 'easeOut' }}
      className="flex items-center gap-3 font-mono text-[13px] leading-6"
    >
      <span className="inline-flex w-2 justify-center">{icon}</span>
      <span className="text-text-muted w-12 tabular-nums">{duration}</span>
      <span className="text-text">{span.name}</span>
      {span.attrs && Object.keys(span.attrs).length > 0 && (
        <span className="text-text-muted truncate">
          ({Object.entries(span.attrs).map(([k, v]) => `${k}=${String(v)}`).join(', ')})
        </span>
      )}
    </motion.li>
  );
}
