import { NavLink } from 'react-router-dom';
import { X } from 'lucide-react';
import { motion } from 'framer-motion';
import { cn } from '../../lib/utils';
import { useSystemInfo } from '../../services/queries';
import { Logo } from './Logo';
import { NAV_ITEMS } from './navigation';

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { data: system } = useSystemInfo();

  return (
    <>
      {/* Mobile backdrop */}
      <div
        className={cn('fixed inset-0 z-40 bg-black/60 backdrop-blur-sm transition-opacity lg:hidden', open ? 'opacity-100' : 'pointer-events-none opacity-0')}
        onClick={onClose}
        aria-hidden
      />
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-border bg-surface transition-transform lg:sticky lg:top-0 lg:z-auto lg:h-screen lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
        aria-label="Main navigation"
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-5">
          <Logo />
          <button onClick={onClose} className="rounded-md p-1 text-muted hover:text-foreground lg:hidden" aria-label="Close menu">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto p-3">
          {NAV_ITEMS.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'group relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                  isActive ? 'text-indigo-100' : 'text-muted hover:text-foreground',
                )
              }
            >
              {({ isActive }) => (
                <>
                  {/* One shared pill that glides between items (layout animation). */}
                  {isActive && (
                    <motion.span
                      layoutId="nav-active-pill"
                      className="absolute inset-0 -z-0 rounded-lg bg-primary/15 ring-1 ring-inset ring-primary/25"
                      transition={{ type: 'spring', stiffness: 420, damping: 34 }}
                    />
                  )}
                  {!isActive && (
                    <span className="absolute inset-0 rounded-lg bg-surface-raised opacity-0 transition-opacity group-hover:opacity-100" />
                  )}
                  <Icon className="relative h-4 w-4 shrink-0 transition-transform duration-200 group-hover:scale-110" />
                  <span className="relative">{label}</span>
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {system && (
          <div className="m-3 rounded-lg border border-border bg-background/60 p-3">
            <div className="flex items-center gap-2 text-xs font-medium text-foreground">
              <span className="relative flex h-1.5 w-1.5" aria-hidden>
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-emerald-400" />
              </span>
              AI engine
            </div>
            <p className="mt-1 truncate font-mono text-[11px] text-muted" title={`${system.llm_provider}:${system.llm_model}`}>
              {system.llm_provider} · {system.llm_model}
            </p>
          </div>
        )}
      </aside>
    </>
  );
}
