import { useEffect, useRef, type ReactNode } from 'react';
import { usePointerFx } from './usePointerFx';

interface ProximityProps {
  children: ReactNode;
  /** Distance (px) beyond the element's edge at which it starts reacting. */
  radius?: number;
  className?: string;
}

/**
 * Exposes how close the cursor is to its child as the CSS variable `--prox` (0 = far, 1 = touching).
 * Buttons use it to brighten their outline and halo as the pointer approaches — they react, but
 * never move. Updated in requestAnimationFrame, so pointer movement doesn't re-render React.
 */
export function Proximity({ children, radius = 120, className }: ProximityProps) {
  const ref = useRef<HTMLDivElement>(null);
  const enabled = usePointerFx();

  useEffect(() => {
    const el = ref.current;
    if (!enabled || !el) return;
    let frame = 0;
    let last = -1;

    const onMove = (e: PointerEvent) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const rect = el.getBoundingClientRect();
        const dx = Math.max(rect.left - e.clientX, 0, e.clientX - rect.right);
        const dy = Math.max(rect.top - e.clientY, 0, e.clientY - rect.bottom);
        const distance = Math.hypot(dx, dy);
        // Ease-in curve: barely visible at the edge of the radius, strong when close.
        const t = Math.max(0, 1 - distance / radius);
        const value = Math.round(t * t * 100) / 100;
        if (value !== last) {
          el.style.setProperty('--prox', String(value));
          last = value;
        }
      });
    };
    const reset = () => {
      el.style.setProperty('--prox', '0');
      last = 0;
    };

    window.addEventListener('pointermove', onMove, { passive: true });
    document.documentElement.addEventListener('pointerleave', reset);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
      document.documentElement.removeEventListener('pointerleave', reset);
    };
  }, [enabled, radius]);

  return (
    <div ref={ref} className={className ?? 'inline-flex'}>
      {children}
    </div>
  );
}
