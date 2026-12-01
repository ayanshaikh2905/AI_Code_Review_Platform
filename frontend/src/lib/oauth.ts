import { authApi } from '../services/queries';

const STATE_KEY = 'reviewiq-oauth-state';
const NEXT_KEY = 'reviewiq-oauth-next';

function randomState(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(24));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

/** Only allow same-origin relative paths (prevents open redirects via ?next=). */
export function safeNext(next: string | null | undefined): string {
  return next && next.startsWith('/') && !next.startsWith('//') ? next : '/';
}

/** Redirect the browser to GitHub's consent screen with a CSRF `state` we can verify on return. */
export async function startGitHubOAuth(next: string): Promise<void> {
  const state = randomState();
  sessionStorage.setItem(STATE_KEY, state);
  sessionStorage.setItem(NEXT_KEY, safeNext(next));
  window.location.assign(await authApi.githubUrl(state));
}

/** Consume the stored state; returns where to go next, or null if `state` doesn't match. */
export function consumeGitHubOAuthState(returnedState: string | null): string | null {
  const expected = sessionStorage.getItem(STATE_KEY);
  const next = safeNext(sessionStorage.getItem(NEXT_KEY));
  sessionStorage.removeItem(STATE_KEY);
  sessionStorage.removeItem(NEXT_KEY);
  return expected && returnedState && expected === returnedState ? next : null;
}
