'use client';
import { useEffect, useRef, useState } from 'react';

const FIXED_CPS = 32;

export function TypeIn({ text, className }: { text: string; className?: string }) {
  const [shown, setShown] = useState(0);
  const startRef = useRef<number | null>(null);

  useEffect(() => {
    startRef.current = null;
    setShown(0);
    let raf = 0;
    const tick = (t: number) => {
      if (startRef.current == null) startRef.current = t;
      const elapsed = (t - startRef.current) / 1000;
      const chars = Math.min(text.length, Math.floor(elapsed * FIXED_CPS));
      setShown(chars);
      if (chars < text.length) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [text]);

  return <span className={className}>{text.slice(0, shown)}</span>;
}
