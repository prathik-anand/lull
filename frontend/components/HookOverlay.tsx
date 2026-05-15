'use client';
import { motion } from 'framer-motion';
import { useEffect, useState } from 'react';

export function HookOverlay({ visible }: { visible: boolean }) {
  const [clock, setClock] = useState('03:47:12');
  useEffect(() => {
    if (!visible) return;
    let t = 12;
    const id = setInterval(() => {
      t += 1;
      const s = (t % 60).toString().padStart(2, '0');
      const m = (47 + Math.floor(t / 60)).toString().padStart(2, '0');
      setClock(`03:${m}:${s}`);
    }, 1000);
    return () => clearInterval(id);
  }, [visible]);

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: visible ? 1 : 0 }}
      transition={{ duration: 0.32, ease: [0.4, 0, 0.2, 1] }}
      className="absolute inset-0 z-50 flex items-center justify-center bg-gradient-to-b from-black to-bg pointer-events-none"
      aria-hidden={!visible}
    >
      <div className="max-w-[880px] px-8 text-center">
        <p className="font-mono text-text-muted text-sm tracking-widest uppercase">
          {clock} · P1 Page
        </p>
        <h2 className="mt-8 text-hook leading-none">
          3 a.m. P1 page.
          <br />
          Your agent already drafted the rollback.
        </h2>
      </div>
    </motion.div>
  );
}
