import { api } from './api';

export interface PullRequest {
  id: string;
  repository_id: string;
  github_pr_number: number;
  github_pr_id: number;
  title: string;
  description?: string;
  author_github_username: string;
  author_avatar_url?: string;
  state: 'open' | 'closed' | 'merged';
  head_branch: string;
  base_branch: string;
  head_sha: string;
  base_sha: string;
  additions: number;
  deletions: number;
  changed_files: number;
  diff_url?: string;
  created_at: string;
  diff_content?: string;
}

export const prService = {
  syncPullRequests: async (repoId: string): Promise<PullRequest[]> => {
    const res = await api.post(`/pull-requests/sync/${repoId}`);
    return res.data;
  },
  getRepoPullRequests: async (repoId: string): Promise<PullRequest[]> => {
    const res = await api.get(`/pull-requests/repo/${repoId}`);
    return res.data;
  },
  getPullRequestDetail: async (prId: string): Promise<PullRequest> => {
    const res = await api.get(`/pull-requests/${prId}`);
    return res.data;
  },
};
