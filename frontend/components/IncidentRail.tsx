'use client';

export function IncidentRail() {
  return (
    <aside className="w-[224px] shrink-0 bg-surface border border-border rounded-md p-4">
      <p className="font-mono text-[11px] uppercase tracking-widest text-text-muted">
        Dynatrace
      </p>
      <p className="mt-2 font-mono text-sm text-text">P-25-3401</p>
      <dl className="mt-6 space-y-3 text-sm">
        <Row label="Severity">
          <span className="inline-flex items-center rounded-sm bg-sev-p1/10 px-2 py-0.5 font-mono text-[12px] text-sev-p1">
            P1
          </span>
        </Row>
        <Row label="Entity">
          <span className="font-mono text-[12px] text-text">agent-checkout-sdr</span>
        </Row>
        <Row label="Region">
          <span className="font-mono text-[12px] text-text">us-c1</span>
        </Row>
        <Row label="Since">
          <span className="font-mono text-[12px] text-text">5m 02s</span>
        </Row>
        <Row label="Affected">
          <span className="font-mono text-[12px] text-text">1,200 sessions</span>
        </Row>
        <Row label="Fingerprint">
          <span className="font-mono text-[11px] text-text-muted leading-tight">
            fp:agent.over_generation.token_explosion
          </span>
        </Row>
      </dl>
    </aside>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="font-mono text-[11px] uppercase tracking-widest text-text-muted">{label}</dt>
      <dd className="mt-1">{children}</dd>
    </div>
  );
}
