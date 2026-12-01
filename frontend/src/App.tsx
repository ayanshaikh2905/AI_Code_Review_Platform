import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import { AppLayout, PageFallback } from './components/layout/AppLayout';
import { LoginPage } from './pages/LoginPage';

// Route-level code splitting keeps the initial bundle small (charts load only on the dashboard).
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const RepositoriesPage = lazy(() => import('./pages/RepositoriesPage'));
const PullRequestsPage = lazy(() => import('./pages/PullRequestsPage'));
const PRReviewPage = lazy(() => import('./pages/PRReviewPage'));
const GeneratorsPage = lazy(() => import('./pages/GeneratorsPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'));

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="repositories" element={<RepositoriesPage />} />
        <Route path="pull-requests" element={<PullRequestsPage />} />
        <Route path="review/:prId" element={<PRReviewPage />} />
        <Route path="generators" element={<GeneratorsPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route
        path="*"
        element={
          <Suspense fallback={<PageFallback />}>
            <NotFoundPage />
          </Suspense>
        }
      />
    </Routes>
  );
}
