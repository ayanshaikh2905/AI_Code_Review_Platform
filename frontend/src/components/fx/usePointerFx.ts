import { useEffect, useState } from 'react';

const QUERY = '(pointer: fine) and (prefers-reduced-motion: no-preference)';

/**
 * True when pointer-driven effects should run: a precise pointer (mouse/trackpad) and the user
 * hasn't asked for reduced motion. Touch devices and reduced-motion users get static UI.
 */
export function usePointerFx(): boolean {
  const [enabled, setEnabled] = useState(() => typeof window !== 'undefined' && window.matchMedia(QUERY).matches);

  useEffect(() => {
    const mq = window.matchMedia(QUERY);
    const update = () => setEnabled(mq.matches);
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, []);

  return enabled;
}
