import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0A0E14',
        surface: '#11151D',
        surface2: '#161B25',
        border: '#1F2630',
        text: '#E4E7EB',
        'text-muted': '#8B96A8',
        accent: '#7DD3FC',
        'accent-muted': '#5B7795',
        'action-prim': '#22D3EE',
        'sev-p1': '#F87171',
        ok: '#34D399',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui'],
        mono: ['"JetBrains Mono"', 'ui-monospace'],
      },
      fontSize: {
        hook: ['56px', { lineHeight: '1.0', fontWeight: '700' }],
        metric: ['40px', { lineHeight: '1.0', fontWeight: '600' }],
      },
      transitionTimingFunction: {
        phase: 'cubic-bezier(0.4, 0, 0.2, 1)',
      },
    },
  },
  plugins: [],
};

export default config;
