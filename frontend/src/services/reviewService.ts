import { api } from './api';

export interface ReviewComment {
  id: string;
  review_id: string;
  file_path: string;
  line_number?: number;
  side: string;
  category: 'bug' | 'security' | 'performance' | 'style' | 'refactor' | 'documentation' | 'testing' | 'architecture';
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
  title: string;
  comment_body: string;
  code_snippet?: string;
  suggested_fix?: string;
  is_posted_to_github: boolean;
}

export interface Review {
  id: string;
  pull_request_id: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  commit_sha: string;
  overall_score?: number;
  security_score?: number;
  performance_score?: number;
  maintainability_score?: number;
  technical_debt_hours?: number;
  risk_level: 'critical' | 'high' | 'medium' | 'low';
  executive_summary?: string;
  breaking_changes?: string[];
  ai_model_used?: string;
  execution_time_seconds?: number;
  created_at: string;
  comments: ReviewComment[];
}

export const reviewService = {
  triggerReview: async (pullRequestId: string) => {
    const res = await api.post('/reviews/trigger', { pull_request_id: pullRequestId });
    return res.data;
  },
  getPRReviews: async (prId: string): Promise<Review[]> => {
    const res = await api.get(`/reviews/pr/${prId}`);
    return res.data;
  },
  getReviewDetail: async (reviewId: string): Promise<Review> => {
    const res = await api.get(`/reviews/${reviewId}`);
    return res.data;
  },
};
