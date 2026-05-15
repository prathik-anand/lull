'use client';
import { motion } from 'framer-motion';
import { useDemo } from '@/lib/store';
import { TypeIn } from './TypeIn';
import type { Citation } from '@/lib/types';

export function TriageBrief() {
  const signal = useDemo((s) => s.signal);
  const context = useDemo((s) => s.context);
  const hypothesis = useDemo((s) => s.hypothesis);
  const phase = useDemo((s) => s.phase);

  const dimmed = phase === 'action' || phase === 'resolving' || phase === 'closed';

  return (
    <section
      className={`flex-1 bg-surface border border-border rounded-md p-6 transition-opacity duration-300 ease-phase ${
        dimmed ? 'opacity-80' : 'opacity-100'
      }`}
    >
      <h2 className="font-mono text-[11px] uppercase tracking-widest text-text-muted">
        Triage brief
      </h2>

      <Section visible={!!signal} title="Signal">
        {signal && (
          <>
            <TypeIn text={signal.text} className="text-text text-base leading-relaxed" />
            <Citations c={signal.citations} />
          </>
        )}
      </Section>

      <Section visible={context.length > 0} title="Context">
        <div className="space-y-3">
          {context.map((c, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.14, ease: 'easeOut' }}
              className="rounded border border-border bg-surface2 p-3"
            >
              <p className="flex items-center justify-between text-sm">
                <span className="text-text font-medium">{c.title}</span>
                <span className="font-mono text-[11px] text-text-muted">{c.age}</span>
              </p>
              <p className="mt-1 text-sm text-text-muted">{c.detail}</p>
            </motion.div>
          ))}
        </div>
      </Section>

      <Section visible={!!hypothesis} title="Hypothesis">
        {hypothesis && (
          <>
            <div className="flex items-baseline justify-between">
              <p className="text-text-muted text-xs font-mono uppercase tracking-widest">
                Confidence
              </p>
              <p className="text-metric text-accent tabular-nums">
                {hypothesis.confidence.toFixed(2)}
              </p>
            </div>
            <p className="mt-2 text-text text-base leading-relaxed">
              <TypeIn text={hypothesis.text} />
            </p>
            <Citations c={hypothesis.citations} />
          </>
        )}
      </Section>
    </section>
  );
}

function Section({
  visible,
  title,
  children,
}: {
  visible: boolean;
  title: string;
  children: React.ReactNode;
}) {
  if (!visible) return null;
  return (
    <div className="mt-6">
      <h3 className="text-text font-semibold text-[18px] flex items-center gap-2">
        <span className="text-accent">▸</span> {title}
      </h3>
      <div className="mt-2">{children}</div>
    </div>
  );
}

function Citations({ c }: { c: Citation[] }) {
  if (!c.length) return null;
  return (
    <ul className="mt-2 flex flex-wrap gap-1.5">
      {c.map((cit) => (
        <li
          key={`${cit.kind}-${cit.id}`}
          className="rounded border border-accent/40 bg-surface2 px-2 py-0.5 font-mono text-[11px] text-accent"
          title={cit.label}
        >
          {cit.kind}:{cit.id}
        </li>
      ))}
    </ul>
  );
}
