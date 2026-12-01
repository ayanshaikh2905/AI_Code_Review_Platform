import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

export interface UserProfile {
  id: string;
  email: string;
  full_name?: string | null;
  github_username?: string | null;
  github_connected: boolean;
  avatar_url?: string | null;
  role: 'admin' | 'developer' | 'viewer';
}

interface AuthState {
  user: UserProfile | null;
  accessToken: string | null;
  refreshToken: string | null;
  setSession: (tokens: { access_token: string; refresh_token: string }, user?: UserProfile) => void;
  setUser: (user: UserProfile) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      setSession: (tokens, user) =>
        set((state) => ({
          accessToken: tokens.access_token,
          refreshToken: tokens.refresh_token,
          user: user ?? state.user,
        })),
      setUser: (user) => set({ user }),
      clear: () => set({ user: null, accessToken: null, refreshToken: null }),
    }),
    {
      name: 'reviewiq-auth',
      storage: createJSONStorage(() => localStorage),
      version: 1,
    },
  ),
);

export const selectIsAuthenticated = (s: AuthState) => Boolean(s.accessToken);
