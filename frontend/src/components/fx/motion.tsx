import type { ReactNode } from 'react';
import { motion } from 'framer-motion';
import { EASE_OUT, riseItem, staggerContainer } from './variants';

/** Children wrapped in <StaggerItem> cascade in one after another. */
export function Stagger({ children, className, as = 'div' }: { children: ReactNode; className?: string; as?: 'div' | 'ul' }) {
  const Component = as === 'ul' ? motion.ul : motion.div;
  return (
    <Component variants={staggerContainer} initial="hidden" animate="show" className={className}>
      {children}
    </Component>
  );
}

export function StaggerItem({ children, className, as = 'div' }: { children: ReactNode; className?: string; as?: 'div' | 'li' }) {
  const Component = as === 'li' ? motion.li : motion.div;
  return (
    <Component variants={riseItem} className={className}>
      {children}
    </Component>
  );
}

/** Page-level enter animation, keyed by route in the layout. */
export function PageTransition({ children }: { children: ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35, ease: EASE_OUT }}>
      {children}
    </motion.div>
  );
}

/** Gentle idle bob for decorative icons. */
export function Float({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div
      className={className}
      animate={{ y: [0, -5, 0] }}
      transition={{ duration: 3.2, repeat: Infinity, ease: 'easeInOut' }}
    >
      {children}
    </motion.div>
  );
}

