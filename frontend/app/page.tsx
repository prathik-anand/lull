import Link from 'next/link';

export default function Home() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center px-6">
      <div className="max-w-2xl text-center">
        <p className="font-mono text-sm text-text-muted tracking-wide">
          AI on-call assistant · for teams running AI-agent systems
        </p>
        <h1 className="mt-4 text-6xl font-bold leading-none">Lull.</h1>
        <p className="mt-6 text-xl text-text">Triages while you sleep.</p>
        <p className="mt-3 text-base text-text-muted">
          When your production agent misbehaves at 3 a.m., Lull is already on it. By the time
          you've reached for your phone, the rollback is drafted.
        </p>
        <div className="mt-10 flex items-center justify-center gap-4">
          <Link
            href="/demo"
            className="inline-flex items-center justify-center rounded-md bg-action-prim px-5 py-3 text-bg font-semibold hover:brightness-110 transition"
          >
            Replay last incident →
          </Link>
          <a
            href="https://github.com/prathik-anand/lull"
            className="inline-flex items-center justify-center rounded-md border border-border px-5 py-3 text-text hover:bg-surface transition"
            target="_blank"
            rel="noreferrer"
          >
            Source on GitHub
          </a>
        </div>
        <p className="mt-12 font-mono text-xs text-text-muted">
          Built on Gemini 3 · Google Cloud Agent Builder · Dynatrace MCP · GitLab
        </p>
      </div>
    </main>
  );
}
