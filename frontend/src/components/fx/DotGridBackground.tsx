import { useEffect, useRef } from 'react';
import { usePointerFx } from './usePointerFx';

/** Full-bleed dot grid whose dots light up in a wide circle around the cursor. */
export function DotGridBackground() {
  const ref = useRef<HTMLDivElement>(null);
  const enabled = usePointerFx();

  useEffect(() => {
    if (!enabled) return;
    let frame = 0;
    const onMove = (e: PointerEvent) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        ref.current?.style.setProperty('--mx', `${e.clientX}px`);
        ref.current?.style.setProperty('--my', `${e.clientY}px`);
      });
    };
    window.addEventListener('pointermove', onMove, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
    };
  }, [enabled]);

  return (
    <div
      ref={ref}
      aria-hidden
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
      style={{ ['--mx' as string]: '-500px', ['--my' as string]: '-500px' }}
    >
      <div className="dot-grid absolute inset-0" />
      {enabled && <div className="dot-grid dot-grid-bright absolute inset-0" />}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_35%,hsl(var(--background))_85%)]" />
    </div>
  );
}
