import { forwardRef, useRef, type ButtonHTMLAttributes, type PointerEvent, type ReactNode } from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '../../lib/utils';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger';
type Size = 'sm' | 'md' | 'lg';

const variants: Record<Variant, string> = {
  primary: 'btn-light bg-primary text-primary-foreground hover:bg-white',
  secondary: 'btn-dark bg-surface-raised text-foreground border border-border hover:border-neutral-600',
  ghost: 'btn-dark text-muted hover:text-foreground hover:bg-surface-raised',
  danger: 'btn-dark bg-red-600 text-white hover:bg-red-500',
};

const sizes: Record<Size, string> = {
  sm: 'h-8 px-3 text-xs gap-1.5',
  md: 'h-9 px-4 text-sm gap-2',
  lg: 'h-11 px-5 text-sm gap-2',
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: ReactNode;
}

/**
 * Buttons react to the pointer without moving: a light tracks the cursor across the surface
 * (CSS variables, no re-renders) and, inside <Proximity>, the outline brightens as it approaches.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    { className, variant = 'primary', size = 'md', loading = false, icon, children, disabled, type, onPointerMove, ...props },
    ref,
  ) => {
    const local = useRef<HTMLButtonElement | null>(null);

    const handleMove = (e: PointerEvent<HTMLButtonElement>) => {
      onPointerMove?.(e);
      const el = local.current;
      if (!el || e.pointerType !== 'mouse') return;
      const rect = el.getBoundingClientRect();
      el.style.setProperty('--bx', `${e.clientX - rect.left}px`);
      el.style.setProperty('--by', `${e.clientY - rect.top}px`);
    };

    return (
      <button
        ref={(node) => {
          local.current = node;
          if (typeof ref === 'function') ref(node);
          else if (ref) ref.current = node;
        }}
        type={type ?? 'button'}
        disabled={disabled || loading}
        onPointerMove={handleMove}
        className={cn(
          'btn-react inline-flex items-center justify-center whitespace-nowrap rounded-lg font-medium active:scale-[0.98] disabled:pointer-events-none disabled:opacity-50',
          variants[variant],
          sizes[size],
          className,
        )}
        {...props}
      >
        {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : icon}
        {children}
      </button>
    );
  },
);
Button.displayName = 'Button';
