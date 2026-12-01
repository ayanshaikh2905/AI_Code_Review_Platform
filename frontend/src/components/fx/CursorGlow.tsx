import { useEffect, useRef } from 'react';
import { usePointerFx } from './usePointerFx';

/**
 * A large, faint light that trails the cursor across the app background. Positioned with a CSS
 * transform updated in requestAnimationFrame and eased toward the pointer (no React re-renders).
 */
export function CursorGlow() {
  const ref = useRef<HTMLDivElement>(null);
  const enabled = usePointerFx();

  useEffect(() => {
    if (!enabled) return;
    const el = ref.current;
    if (!el) return;
    let targetX = window.innerWidth / 2;
    let targetY = window.innerHeight / 3;
    let x = targetX;
    let y = targetY;
    let frame = 0;

    const tick = () => {
      // Exponential easing gives a soft, trailing follow.
      x += (targetX - x) * 0.12;
      y += (targetY - y) * 0.12;
      el.style.transform = `translate3d(${x - 300}px, ${y - 300}px, 0)`;
      if (Math.abs(targetX - x) > 0.5 || Math.abs(targetY - y) > 0.5) frame = requestAnimationFrame(tick);
      else frame = 0;
    };
    const onMove = (e: PointerEvent) => {
      targetX = e.clientX;
      targetY = e.clientY;
      el.style.opacity = '1';
      if (!frame) frame = requestAnimationFrame(tick);
    };
    const onLeave = () => {
      el.style.opacity = '0';
    };

    window.addEventListener('pointermove', onMove, { passive: true });
    document.documentElement.addEventListener('pointerleave', onLeave);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
      document.documentElement.removeEventListener('pointerleave', onLeave);
    };
  }, [enabled]);

  if (!enabled) return null;
  return (
    <div
      ref={ref}
      aria-hidden
      className="pointer-events-none fixed left-0 top-0 z-0 h-[600px] w-[600px] rounded-full opacity-0 transition-opacity duration-500"
      style={{ background: 'radial-gradient(circle, rgba(99,102,241,0.09) 0%, rgba(99,102,241,0.04) 35%, transparent 70%)' }}
    />
  );
}
