import { motion } from 'framer-motion';
import { scoreTone } from '../../lib/utils';
import { AnimatedNumber } from './AnimatedNumber';

const toneStroke = { success: '#34d399', warning: '#fbbf24', danger: '#fb7185', neutral: '#475569' };

/** Circular gauge that sweeps to `score` (0–100) and counts up in the middle. */
export function ScoreRing({ score, label, size = 88 }: { score: number | null | undefined; label: string; size?: number }) {
  const stroke = 7;
  const r = (size - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const pct = score == null ? 0 : Math.max(0, Math.min(100, score)) / 100;
  const color = toneStroke[scoreTone(score)];

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90" aria-hidden>
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="hsl(217 25% 17%)" strokeWidth={stroke} />
          <motion.circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={color}
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            whileInView={{ strokeDashoffset: circumference * (1 - pct) }}
            viewport={{ once: true }}
            transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1], delay: 0.1 }}
            style={{ filter: `drop-shadow(0 0 6px ${color}55)` }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xl font-semibold text-foreground">
            {score == null ? '—' : <AnimatedNumber value={Math.round(score)} />}
          </span>
        </div>
      </div>
      <span className="text-xs text-muted" role="img" aria-label={`${label}: ${score == null ? 'not available' : `${Math.round(score)} out of 100`}`}>
        {label}
      </span>
    </div>
  );
}
