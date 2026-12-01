import { useEffect, useRef } from 'react';
import { usePointerFx } from './usePointerFx';

/**
 * Drifting aurora blobs plus a dot grid whose dots light up around the cursor (a CSS mask
 * positioned with custom properties). Used as a full-bleed background on the sign-in page.
 */
export function AuroraBackground() {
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
    <div ref={ref} aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden" style={{ ['--mx' as string]: '50%', ['--my' as string]: '30%' }}>
      <div className="aurora-blob left-[-10%] top-[-20%] h-[520px] w-[520px] bg-indigo-600/25" />
      <div className="aurora-blob animation-delay-2 right-[-12%] top-[10%] h-[460px] w-[460px] bg-violet-600/20" />
      <div className="aurora-blob animation-delay-4 bottom-[-25%] left-[25%] h-[560px] w-[560px] bg-sky-600/15" />
      {/* Base dot grid */}
      <div className="dot-grid absolute inset-0 opacity-[0.35]" />
      {/* Brighter dots revealed only near the cursor */}
      {enabled && <div className="dot-grid dot-grid-bright absolute inset-0" />}
      {/* Vignette */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_30%,hsl(var(--background))_80%)]" />
    </div>
  );
}
