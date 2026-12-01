import { useEffect, useRef, type ReactNode } from 'react';
import { motion, useMotionValue, useSpring } from 'framer-motion';
import { usePointerFx } from './usePointerFx';

interface MagneticProps {
  children: ReactNode;
  /** How far beyond the element's edge (px) the pull starts. */
  radius?: number;
  /** Fraction of the cursor offset the element follows (0–1). */
  strength?: number;
  className?: string;
}

/**
 * Pulls its child toward the cursor once the pointer comes within `radius` px of it — before it's
 * even hovered — and springs back when the pointer leaves. Uses motion values, so pointer movement
 * never re-renders React.
 */
export function Magnetic({ children, radius = 80, strength = 0.35, className }: MagneticProps) {
  const ref = useRef<HTMLDivElement>(null);
  const enabled = usePointerFx();
  const x = useMotionValue(0);
  const y = useMotionValue(0);
  const springX = useSpring(x, { stiffness: 260, damping: 18, mass: 0.4 });
  const springY = useSpring(y, { stiffness: 260, damping: 18, mass: 0.4 });

  useEffect(() => {
    if (!enabled) return;
    let frame = 0;
    const onMove = (e: PointerEvent) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const el = ref.current;
        if (!el) return;
        const rect = el.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        const dx = e.clientX - cx;
        const dy = e.clientY - cy;
        // Distance from the element's edge (0 when inside it).
        const outsideX = Math.max(0, Math.abs(dx) - rect.width / 2);
        const outsideY = Math.max(0, Math.abs(dy) - rect.height / 2);
        const edgeDistance = Math.hypot(outsideX, outsideY);
        if (edgeDistance > radius) {
          x.set(0);
          y.set(0);
          return;
        }
        // Pull ramps up smoothly as the cursor approaches.
        const falloff = 1 - edgeDistance / radius;
        x.set(dx * strength * falloff);
        y.set(dy * strength * falloff);
      });
    };
    const reset = () => {
      x.set(0);
      y.set(0);
    };
    window.addEventListener('pointermove', onMove, { passive: true });
    document.addEventListener('pointerleave', reset);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerleave', reset);
    };
  }, [enabled, radius, strength, x, y]);

  return (
    <motion.div ref={ref} style={enabled ? { x: springX, y: springY } : undefined} className={className ?? 'inline-flex'}>
      {children}
    </motion.div>
  );
}
