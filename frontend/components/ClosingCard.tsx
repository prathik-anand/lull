'use client';
import { motion } from 'framer-motion';

export function ClosingCard({ visible }: { visible: boolean }) {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: visible ? 1 : 0 }}
      transition={{ duration: 0.32, ease: [0.4, 0, 0.2, 1] }}
      className="absolute inset-0 z-40 flex items-center justify-center bg-bg/95 pointer-events-none"
      aria-hidden={!visible}
    >
      <div className="text-center max-w-[760px] px-8">
        <p className="font-mono text-xs text-text-muted tracking-widest uppercase">
          Resolved · MTTR 4m12s
        </p>
        <h2 className="mt-6 text-6xl font-bold text-text leading-none">Lull.</h2>
        <p className="mt-4 text-xl text-text-muted">Triages while you sleep.</p>
        <p className="mt-8 font-mono text-sm text-text-muted">
          Built on Gemini 3 · Google Cloud Agent Builder · Dynatrace MCP Server · GitLab
        </p>
      </div>
    </motion.div>
  );
}
