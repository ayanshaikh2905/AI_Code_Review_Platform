import { forwardRef, useRef, type HTMLAttributes, type PointerEvent } from 'react';
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion';
import { cn } from '../../lib/utils';
import { usePointerFx } from './usePointerFx';

interface InteractiveCardProps extends HTMLAttributes<HTMLDivElement> {
  /** Cursor-following radial glow + border highlight. */
  spotlight?: boolean;
  /** Max 3D tilt in degrees (0 disables). */
  tilt?: number;
}

/**
 * A card that reacts to the pointer: a spotlight glow tracks the cursor (via CSS variables, no
 * re-renders) and the card optionally tilts in 3D toward it.
 */
export const InteractiveCard = forwardRef<HTMLDivElement, InteractiveCardProps>(
  ({ spotlight = true, tilt = 0, className, children, onPointerMove, onPointerLeave, ...props }, forwardedRef) => {
    const enabled = usePointerFx();
    const localRef = useRef<HTMLDivElement | null>(null);
    const px = useMotionValue(0.5);
    const py = useMotionValue(0.5);
    const springCfg = { stiffness: 180, damping: 20, mass: 0.5 };
    const rotateX = useSpring(useTransform(py, [0, 1], [tilt, -tilt]), springCfg);
    const rotateY = useSpring(useTransform(px, [0, 1], [-tilt, tilt]), springCfg);

    const handleMove = (e: PointerEvent<HTMLDivElement>) => {
      onPointerMove?.(e);
      if (!enabled || !localRef.current) return;
      const rect = localRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      localRef.current.style.setProperty('--spot-x', `${x}px`);
      localRef.current.style.setProperty('--spot-y', `${y}px`);
      px.set(x / rect.width);
      py.set(y / rect.height);
    };

    const handleLeave = (e: PointerEvent<HTMLDivElement>) => {
      onPointerLeave?.(e);
      px.set(0.5);
      py.set(0.5);
    };

    const tiltActive = enabled && tilt > 0;

    return (
      <motion.div
        ref={(node) => {
          localRef.current = node;
          if (typeof forwardedRef === 'function') forwardedRef(node);
          else if (forwardedRef) forwardedRef.current = node;
        }}
        onPointerMove={handleMove}
        onPointerLeave={handleLeave}
        style={tiltActive ? { rotateX, rotateY, transformPerspective: 900 } : undefined}
        className={cn('card group/spot relative isolate', spotlight && enabled && 'spotlight', className)}
        {...(props as object)}
      >
        {children}
      </motion.div>
    );
  },
);
InteractiveCard.displayName = 'InteractiveCard';
