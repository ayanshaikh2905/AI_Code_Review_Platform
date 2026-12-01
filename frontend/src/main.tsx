import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { isAxiosError } from 'axios';
import { MotionConfig } from 'framer-motion';
import App from './App';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Toaster } from './components/ui/Toaster';
import { getErrorMessage } from './lib/utils';
import { toast } from './store/useToastStore';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      // Don't retry client errors (401/403/404/422); they won't succeed on retry.
      retry: (failureCount, error) =>
        !(isAxiosError(error) && error.response && error.response.status < 500) && failureCount < 2,
    },
  },
  // Surface every failed mutation unless the call site handles it (meta.silent).
  mutationCache: new MutationCache({
    onError: (error, _vars, _ctx, mutation) => {
      if (!mutation.meta?.silent) toast.error('Request failed', getErrorMessage(error));
    },
  }),
});

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        {/* reducedMotion="user": every framer-motion animation respects the OS reduce-motion setting. */}
        <MotionConfig reducedMotion="user">
          <BrowserRouter>
            <App />
            <Toaster />
          </BrowserRouter>
        </MotionConfig>
      </QueryClientProvider>
    </ErrorBoundary>
  </React.StrictMode>,
);
