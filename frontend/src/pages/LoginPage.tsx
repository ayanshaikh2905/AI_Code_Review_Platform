import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { Github } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/primitives';
import { Logo } from '../components/layout/Logo';
import { authApi } from '../services/queries';
import type { TokenPair } from '../services/types';
import { selectIsAuthenticated, useAuthStore } from '../store/useAuthStore';
import { cn, getErrorMessage } from '../lib/utils';
import { consumeGitHubOAuthState, safeNext, startGitHubOAuth } from '../lib/oauth';

export function LoginPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore(selectIsAuthenticated);
  const setSession = useAuthStore((s) => s.setSession);

  const [mode, setMode] = useState<'signin' | 'register'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [githubLoading, setGithubLoading] = useState(false);
  const oauthHandled = useRef(false);

  const next = safeNext(params.get('next'));

  const completeSignIn = async (tokens: TokenPair, destination: string) => {
    const user = await authApi.me(tokens.access_token);
    setSession(tokens, user);
    navigate(destination, { replace: true });
  };

  // GitHub OAuth callback: /login?code=...&state=...
  useEffect(() => {
    const code = params.get('code');
    const oauthError = params.get('error_description') || params.get('error');
    if (oauthError) {
      setError(`GitHub sign-in was cancelled: ${oauthError}`);
      return;
    }
    // Codes are single-use; guard against StrictMode's double effect invocation.
    if (!code || oauthHandled.current) return;
    oauthHandled.current = true;

    const destination = consumeGitHubOAuthState(params.get('state'));
    window.history.replaceState(null, '', '/login');

    if (!destination) {
      setError('GitHub sign-in could not be verified (state mismatch). Please try again.');
      return;
    }

    setGithubLoading(true);
    authApi
      .githubCallback(code)
      .then((tokens) => completeSignIn(tokens, destination))
      .catch((err) => setError(getErrorMessage(err, 'GitHub sign-in failed.')))
      .finally(() => setGithubLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (isAuthenticated && !params.get('code')) {
    return <Navigate to={next} replace />;
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === 'register') {
        await authApi.register(email, password, fullName || undefined);
      }
      const tokens = await authApi.login(email, password);
      await completeSignIn(tokens, next);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleGitHub = async () => {
    setError(null);
    setGithubLoading(true);
    try {
      await startGitHubOAuth(next);
    } catch (err) {
      setError(getErrorMessage(err, 'GitHub sign-in is unavailable.'));
      setGithubLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-12">
      <div
        aria-hidden
        className="pointer-events-none absolute left-1/2 top-0 h-[480px] w-[760px] -translate-x-1/2 rounded-full bg-indigo-600/10 blur-3xl"
      />
      <div className="relative w-full max-w-sm">
        <div className="mb-8 flex flex-col items-center text-center">
          <Logo />
          <h1 className="mt-6 text-xl font-semibold tracking-tight text-foreground">
            {mode === 'signin' ? 'Sign in to your account' : 'Create your account'}
          </h1>
          <p className="mt-1 text-sm text-muted">AI-assisted pull request reviews for your GitHub repositories.</p>
        </div>

        <div className="card space-y-5 p-6 shadow-2xl shadow-black/30">
          <Button variant="secondary" className="w-full" size="lg" onClick={handleGitHub} loading={githubLoading} icon={<Github className="h-4 w-4" />}>
            Continue with GitHub
          </Button>

          <div className="flex items-center gap-3 text-xs text-muted">
            <span className="h-px flex-1 bg-border" /> or with email <span className="h-px flex-1 bg-border" />
          </div>

          {error && <Alert>{error}</Alert>}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate={false}>
            {mode === 'register' && (
              <div>
                <label htmlFor="full-name" className="label">
                  Full name
                </label>
                <input id="full-name" className="input" autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} maxLength={255} />
              </div>
            )}
            <div>
              <label htmlFor="email" className="label">
                Email
              </label>
              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                className="input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
              />
            </div>
            <div>
              <label htmlFor="password" className="label">
                Password
              </label>
              <input
                id="password"
                type="password"
                required
                minLength={mode === 'register' ? 8 : 1}
                maxLength={72}
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                className="input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {mode === 'register' && <p className="mt-1 text-xs text-muted">At least 8 characters.</p>}
            </div>
            <Button type="submit" className="w-full" size="lg" loading={submitting}>
              {mode === 'signin' ? 'Sign in' : 'Create account'}
            </Button>
          </form>
        </div>

        <p className="mt-6 text-center text-sm text-muted">
          {mode === 'signin' ? "Don't have an account?" : 'Already have an account?'}{' '}
          <button
            type="button"
            onClick={() => {
              setMode(mode === 'signin' ? 'register' : 'signin');
              setError(null);
            }}
            className={cn('font-medium text-indigo-300 hover:text-indigo-200')}
          >
            {mode === 'signin' ? 'Create one' : 'Sign in'}
          </button>
        </p>
      </div>
    </div>
  );
}
