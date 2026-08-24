import { api } from './api';

export interface Repository {
  id: string;
  github_repo_id: number;
  name: string;
  full_name: string;
  clone_url: string;
  default_branch: string;
  is_private: boolean;
  language?: string;
  description?: string;
  status: 'active' | 'syncing' | 'indexing' | 'inactive';
  auto_review_enabled: boolean;
  post_inline_comments: boolean;
}

export const repoService = {
  getAvailableGitHubRepos: async () => {
    const res = await api.get('/repos/github-available');
    return res.data;
  },
  importRepo: async (payload: Partial<Repository>) => {
    const res = await api.post('/repos/import', payload);
    return res.data;
  },
  getUserRepos: async (): Promise<Repository[]> => {
    const res = await api.get('/repos');
    return res.data;
  },
  getRepoDetail: async (repoId: string): Promise<Repository> => {
    const res = await api.get(`/repos/${repoId}`);
    return res.data;
  },
  updateRepoSettings: async (repoId: string, payload: Partial<Repository>) => {
    const res = await api.put(`/repos/${repoId}`, payload);
    return res.data;
  },
};
