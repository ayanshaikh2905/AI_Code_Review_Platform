import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../lib/api';
import type { UserProfile } from '../store/useAuthStore';
import type {
  DashboardMetrics,
  DocType,
  GitHubRepositorySummary,
  Language,
  PullRequest,
  PullRequestDetail,
  Repository,
  Review,
  ReviewTriggerResponse,
  SystemInfo,
  TestFramework,
  TokenPair,
  TrendPoint,
} from './types';

export const queryKeys = {
  me: ['me'] as const,
  system: ['system'] as const,
  dashboard: ['analytics', 'dashboard'] as const,
  trends: (days: number) => ['analytics', 'trends', days] as const,
  repos: ['repos'] as const,
  githubRepos: ['repos', 'github'] as const,
  repoPRs: (repoId: string) => ['pull-requests', 'repo', repoId] as const,
  pr: (prId: string) => ['pull-requests', prId] as const,
  prReviews: (prId: string) => ['reviews', 'pr', prId] as const,
};

// --- Auth (plain functions; used outside React Query in the login flow) -----------------------
export const authApi = {
  login: (email: string, password: string) =>
    api.post<TokenPair>('/auth/login', { email, password }).then((r) => r.data),
  register: (email: string, password: string, full_name?: string) =>
    api.post<UserProfile>('/auth/register', { email, password, full_name }).then((r) => r.data),
  githubUrl: (state: string) =>
    api.get<{ url: string }>('/auth/github/url', { params: { state } }).then((r) => r.data.url),
  githubCallback: (code: string) => api.post<TokenPair>('/auth/github/callback', { code }).then((r) => r.data),
  logout: (refresh_token: string) => api.post('/auth/logout', { refresh_token }),
  me: (accessToken?: string) =>
    api
      .get<UserProfile>('/users/me', accessToken ? { headers: { Authorization: `Bearer ${accessToken}` } } : {})
      .then((r) => r.data),
};

// --- Profile & system ----------------------------------------------------------------------
export function useMe() {
  return useQuery({ queryKey: queryKeys.me, queryFn: () => authApi.me() });
}

export function useUpdateProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { full_name: string }) => api.patch<UserProfile>('/users/me', payload).then((r) => r.data),
    onSuccess: (user) => qc.setQueryData(queryKeys.me, user),
  });
}

export function useDisconnectGitHub() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.delete<UserProfile>('/users/me/github').then((r) => r.data),
    onSuccess: (user) => {
      qc.setQueryData(queryKeys.me, user);
      qc.removeQueries({ queryKey: queryKeys.githubRepos });
    },
  });
}

export function useSystemInfo() {
  return useQuery({
    queryKey: queryKeys.system,
    queryFn: () => api.get<SystemInfo>('/analytics/system').then((r) => r.data),
    staleTime: 5 * 60_000,
  });
}

// --- Analytics -------------------------------------------------------------------------------
export function useDashboard() {
  return useQuery({
    queryKey: queryKeys.dashboard,
    queryFn: () => api.get<DashboardMetrics>('/analytics/dashboard').then((r) => r.data),
  });
}

export function useTrends(days = 30) {
  return useQuery({
    queryKey: queryKeys.trends(days),
    queryFn: () => api.get<TrendPoint[]>('/analytics/trends', { params: { days } }).then((r) => r.data),
  });
}

// --- Repositories ----------------------------------------------------------------------------
export function useRepositories() {
  return useQuery({
    queryKey: queryKeys.repos,
    queryFn: () => api.get<Repository[]>('/repos').then((r) => r.data),
  });
}

export function useGitHubRepositories(enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.githubRepos,
    queryFn: () => api.get<GitHubRepositorySummary[]>('/repos/github-available').then((r) => r.data),
    enabled,
    staleTime: 60_000,
  });
}

export function useImportRepository() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (repo: GitHubRepositorySummary) => {
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { is_connected, ...payload } = repo;
      return api.post<Repository>('/repos/import', payload).then((r) => r.data);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.repos });
      qc.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useUpdateRepository() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }: { id: string } & Partial<Pick<Repository, 'auto_review_enabled' | 'post_inline_comments'>>) =>
      api.patch<Repository>(`/repos/${id}`, payload).then((r) => r.data),
    // Optimistic update so toggles feel instant; rolled back on error.
    onMutate: async ({ id, ...payload }) => {
      await qc.cancelQueries({ queryKey: queryKeys.repos });
      const previous = qc.getQueryData<Repository[]>(queryKeys.repos);
      qc.setQueryData<Repository[]>(queryKeys.repos, (repos) =>
        repos?.map((r) => (r.id === id ? { ...r, ...payload } : r)),
      );
      return { previous };
    },
    onError: (_err, _vars, ctx) => ctx?.previous && qc.setQueryData(queryKeys.repos, ctx.previous),
    onSettled: () => qc.invalidateQueries({ queryKey: queryKeys.repos }),
  });
}

export function useDisconnectRepository() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.delete(`/repos/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.repos });
      qc.invalidateQueries({ queryKey: queryKeys.githubRepos });
      qc.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

// --- Pull requests -----------------------------------------------------------------------------
export function useRepoPullRequests(repoId: string | null) {
  return useQuery({
    queryKey: queryKeys.repoPRs(repoId ?? ''),
    queryFn: () => api.get<PullRequest[]>(`/pull-requests/repo/${repoId}`).then((r) => r.data),
    enabled: Boolean(repoId),
  });
}

export function useSyncPullRequests() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (repoId: string) => api.post<PullRequest[]>(`/pull-requests/sync/${repoId}`).then((r) => r.data),
    onSuccess: (_data, repoId) => {
      qc.invalidateQueries({ queryKey: queryKeys.repoPRs(repoId) });
      qc.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function usePullRequest(prId: string) {
  return useQuery({
    queryKey: queryKeys.pr(prId),
    queryFn: () => api.get<PullRequestDetail>(`/pull-requests/${prId}`).then((r) => r.data),
    staleTime: 60_000,
  });
}

// --- Reviews -------------------------------------------------------------------------------
const ACTIVE_STATUSES = new Set(['pending', 'in_progress']);

export function usePRReviews(prId: string) {
  return useQuery({
    queryKey: queryKeys.prReviews(prId),
    queryFn: () => api.get<Review[]>(`/reviews/pr/${prId}`).then((r) => r.data),
    // Poll while the latest review is still running.
    refetchInterval: (query) => (query.state.data?.[0] && ACTIVE_STATUSES.has(query.state.data[0].status) ? 3000 : false),
  });
}

export function useTriggerReview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (pullRequestId: string) =>
      api.post<ReviewTriggerResponse>('/reviews/trigger', { pull_request_id: pullRequestId }).then((r) => r.data),
    onSuccess: (_data, prId) => qc.invalidateQueries({ queryKey: queryKeys.prReviews(prId) }),
  });
}

// --- Generators ----------------------------------------------------------------------------
export function useGenerateTests() {
  return useMutation({
    mutationFn: (payload: { code_snippet: string; framework: TestFramework; language: Language }) =>
      api
        .post<{ test_code: string; framework: string; edge_cases_covered: string[] }>('/generator/test', payload, {
          timeout: 300_000,
        })
        .then((r) => r.data),
  });
}

export function useGenerateDocs() {
  return useMutation({
    mutationFn: (payload: { code_snippet: string; doc_type: DocType; language: Language }) =>
      api
        .post<{ documentation: string; doc_type: string }>('/generator/doc', payload, { timeout: 300_000 })
        .then((r) => r.data),
  });
}
