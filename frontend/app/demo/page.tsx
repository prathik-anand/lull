'use client';
import { useEffect } from 'react';
import { useDemo } from '@/lib/store';
import { openIncidentStream, openTraceStream, replayIncident } from '@/lib/api';
import { HookOverlay } from '@/components/HookOverlay';
import { Header } from '@/components/Header';
import { IncidentRail } from '@/components/IncidentRail';
import { TriageBrief } from '@/components/TriageBrief';
import { ActionPanel } from '@/components/ActionPanel';
import { EvalPane } from '@/components/EvalPane';
import { DeployTimeline } from '@/components/DeployTimeline';
import { TracePane } from '@/components/TracePane';
import { ClosingCard } from '@/components/ClosingCard';

const INCIDENT_ID = 'P-25-3401';

export default function DemoPage() {
  const {
    phase,
    setPhase,
    setSignal,
    setContext,
    setHypothesis,
    setAction,
    setEval,
    upsertSpan,
    appendStatus,
    reset,
  } = useDemo();

  useEffect(() => {
    const closeI = openIncidentStream(INCIDENT_ID, {
      onPhase: setPhase,
      onSignal: setSignal,
      onContext: setContext,
      onHypothesis: setHypothesis,
      onAction: setAction,
      onStatus: appendStatus,
      onEval: setEval,
    });
    const closeT = openTraceStream({ onSpan: upsertSpan });
    replayIncident(INCIDENT_ID);
    return () => {
      closeI();
      closeT();
    };
  }, [setPhase, setSignal, setContext, setHypothesis, setAction, setEval, upsertSpan, appendStatus]);

  async function onReplay() {
    reset();
    await replayIncident(INCIDENT_ID);
  }

  return (
    <main className="relative min-h-screen w-full px-6 py-6 max-w-[1440px] mx-auto">
      <HookOverlay visible={phase === 'hook'} />
      <ClosingCard visible={phase === 'closed'} />
      <Header />
      <div className="mt-4 flex gap-6">
        <IncidentRail />
        <TriageBrief />
        <div className="w-[320px] shrink-0">
          <ActionPanel />
          <DeployTimeline />
          <EvalPane />
        </div>
      </div>
      <div className="mt-6">
        <TracePane />
      </div>
      <div className="mt-6 flex items-center justify-between font-mono text-[11px] text-text-muted">
        <p>Lull — AI on-call buddy for AI-agent systems.</p>
        <div className="flex items-center gap-4">
          <button
            onClick={onReplay}
            className="rounded-md border border-border px-3 py-1 hover:bg-surface transition"
          >
            ▶ Replay incident
          </button>
          <p>built {new Date().toISOString().slice(0, 16)}Z</p>
        </div>
      </div>
    </main>
  );
}
