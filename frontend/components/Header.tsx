'use client';
import { useEffect, useState } from 'react';
import { useDemo } from '@/lib/store';
import { fetchHealth } from '@/lib/api';

function fmtMttr(s: number) {
  const m = Math.floor(s / 60).toString();
  const r = (s % 60).toString().padStart(2, '0');
  return `${m}m${r}s`;
}

export function Header() {
  const phase = useDemo((s) => s.phase);
  const mttr = useDemo((s) => s.mttrSeconds);
  const tick = useDemo((s) => s.tickMttr);
  const [healthy, setHealthy] = useState(true);
  const buildId = process.env.NEXT_PUBLIC_BUILD_ID || 'dev';

  useEffect(() => {
    if (phase === 'thinking' || phase === 'action' || phase === 'resolving') {
      const id = setInterval(tick, 1000);
      return () => clearInterval(id);
    }
  }, [phase, tick]);

  useEffect(() => {
    const poll = async () => setHealthy(await fetchHealth());
    poll();
    const id = setInterval(poll, 5000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="flex items-center justify-between px-6 h-11 border-b border-border">
      <div className="flex items-center gap-3">
        <span className="inline-flex items-center gap-2 font-semibold text-[18px]">
          <span className="h-1.5 w-1.5 rounded-full bg-accent" />
          Lull
        </span>
        <span className="font-mono text-xs text-text-muted">LIVE INCIDENT · P-25-3401</span>
      </div>
      <div className="flex items-center gap-6">
        <div className="font-mono text-sm">
          <span className="text-text-muted mr-1">MTTR</span>
          <span className="text-text tabular-nums">{fmtMttr(mttr)}</span>
        </div>
        <div className="flex items-center gap-2 font-mono text-xs text-text-muted">
          <span className={`h-2 w-2 rounded-full ${healthy ? 'bg-ok' : 'bg-sev-p1'}`} />
          Status: {healthy ? 'operational' : 'offline'}
        </div>
        <div className="font-mono text-[11px] text-text-muted">build {buildId}</div>
      </div>
    </header>
  );
}
