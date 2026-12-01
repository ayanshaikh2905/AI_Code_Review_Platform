import { Suspense, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { selectIsAuthenticated, useAuthStore } from '../../store/useAuthStore';
import { Spinner } from '../ui/primitives';
import { ErrorBoundary } from '../ErrorBoundary';
import { CursorGlow } from '../fx/CursorGlow';
import { PageTransition } from '../fx/motion';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';

export function PageFallback() {
  return (
    <div className="flex h-64 items-center justify-center">
      <Spinner />
    </div>
  );
}

/** Authenticated application shell. Unauthenticated visitors are redirected to /login. */
export function AppLayout() {
  const isAuthenticated = useAuthStore(selectIsAuthenticated);
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  if (!isAuthenticated) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  return (
    <div className="relative flex min-h-screen">
      <CursorGlow />
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[60] focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-sm">
        Skip to content
      </a>
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        <Topbar onMenuClick={() => setSidebarOpen(true)} />
        <main id="main" className="flex-1">
          <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:py-8">
            <ErrorBoundary key={location.pathname}>
              <Suspense fallback={<PageFallback />}>
                <PageTransition key={location.pathname}>
                  <Outlet />
                </PageTransition>
              </Suspense>
            </ErrorBoundary>
          </div>
        </main>
      </div>
    </div>
  );
}
