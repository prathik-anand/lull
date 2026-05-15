'use client';
import { useState } from 'react';
import { useDemo } from '@/lib/store';
import { SpanRow } from './SpanRow';

export function TracePane() {
  const spans = useDemo((s) => s.spans);
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? spans : spans.slice(-3);
  return (
    <section
      className={`bg-surface border border-border rounded-md transition-[height] duration-300 ease-phase overflow-hidden ${
        expanded ? 'h-[240px]' : 'h-[96px]'
      }`}
    >
      <div className="flex items-center justify-between px-4 pt-3">
        <p className="font-mono text-[11px] uppercase tracking-widest text-text-muted">
          Trace — agent's own actions
        </p>
        <button
          onClick={() => setExpanded((x) => !x)}
          className="font-mono text-[11px] text-text-muted hover:text-text"
        >
          {expanded ? 'collapse' : 'expand'}
        </button>
      </div>
      <ul className="px-4 pb-3 overflow-y-auto h-full">
        {visible.map((s) => (
          <SpanRow key={s.id + s.state} span={s} />
        ))}
      </ul>
    </section>
  );
}
