import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { LogOut, Menu, Settings } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { popoverMotion } from '../fx/variants';
import { useAuthStore } from '../../store/useAuthStore';
import { authApi } from '../../services/queries';
import { Avatar } from '../ui/primitives';
import { titleForPath } from './navigation';

export function Topbar({ onMenuClick }: { onMenuClick: () => void }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, refreshToken, clear } = useAuthStore();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menuOpen) return;
    const close = (e: MouseEvent) => !menuRef.current?.contains(e.target as Node) && setMenuOpen(false);
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setMenuOpen(false);
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', esc);
    return () => {
      document.removeEventListener('mousedown', close);
      document.removeEventListener('keydown', esc);
    };
  }, [menuOpen]);

  const handleLogout = async () => {
    if (refreshToken) {
      // Revoke server-side; don't block sign-out if the request fails.
      await authApi.logout(refreshToken).catch(() => undefined);
    }
    clear();
    queryClient.clear();
    navigate('/login', { replace: true });
  };

  const displayName = user?.full_name || user?.email || 'Account';

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-border bg-background/80 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-3">
        <button onClick={onMenuClick} className="rounded-md p-1.5 text-muted hover:text-foreground lg:hidden" aria-label="Open menu">
          <Menu className="h-5 w-5" />
        </button>
        <h2 className="text-sm font-medium text-foreground">{titleForPath(pathname)}</h2>
      </div>

      <div className="relative" ref={menuRef}>
        <button
          onClick={() => setMenuOpen((o) => !o)}
          className="flex items-center gap-2.5 rounded-full py-1 pl-1 pr-3 ring-1 ring-transparent transition-all hover:bg-surface-raised hover:ring-border"
          aria-haspopup="menu"
          aria-expanded={menuOpen}
        >
          <Avatar src={user?.avatar_url} name={displayName} className="h-7 w-7" />
          <span className="hidden max-w-[12rem] truncate text-sm text-foreground sm:block">{displayName}</span>
        </button>

        <AnimatePresence>
        {menuOpen && (
          <motion.div {...popoverMotion} style={{ transformOrigin: 'top right' }} role="menu" className="absolute right-0 mt-2 w-56 overflow-hidden rounded-lg border border-border bg-surface-raised shadow-xl shadow-black/40">
            <div className="border-b border-border px-3.5 py-3">
              <p className="truncate text-sm font-medium text-foreground">{displayName}</p>
              <p className="truncate text-xs text-muted">{user?.email}</p>
            </div>
            <button
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                navigate('/settings');
              }}
              className="flex w-full items-center gap-2 px-3.5 py-2 text-left text-sm text-foreground hover:bg-border/50"
            >
              <Settings className="h-4 w-4 text-muted" /> Settings
            </button>
            <button
              role="menuitem"
              onClick={handleLogout}
              className="flex w-full items-center gap-2 px-3.5 py-2 text-left text-sm text-rose-300 hover:bg-border/50"
            >
              <LogOut className="h-4 w-4" /> Sign out
            </button>
          </motion.div>
        )}
        </AnimatePresence>
      </div>
    </header>
  );
}
