// Types mirror the backend Pydantic response schemas (backend/app/schemas).

export type RepoStatus = 'active' | 'syncing' | 'indexing' | 'inactive';
export type PRState = 'open' | 'closed' | 'merged';
export type ReviewStatus = 'pending' | 'in_progress' | 'completed' | 'failed';
export type RiskLevel = 'low' | 'medium' | 'high' | 'critical';
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export type Category =
  | 'bug'
  | 'security'
  | 'performance'
  | 'style'
  | 'refactor'
  | 'documentation'
  | 'testing'
  | 'architecture';

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface Repository {
  id: string;
  github_repo_id: number;
  name: string;
  full_name: string;
  clone_url: string;
  default_branch: string;
  is_private: boolean;
  language?: string | null;
  description?: string | null;
  status: RepoStatus;
  auto_review_enabled: boolean;
  post_inline_comments: boolean;
  created_at: string;
  updated_at: string;
}

export interface GitHubRepositorySummary {
  github_repo_id: number;
  name: string;
  full_name: string;
  clone_url: string;
  default_branch: string;
  is_private: boolean;
  language?: string | null;
  description?: string | null;
  is_connected: boolean;
}

export interface PullRequest {
  id: string;
  repository_id: string;
  github_pr_number: number;
  github_pr_id: number;
  title: string;
  description?: string | null;
  author_github_username: string;
  author_avatar_url?: string | null;
  state: PRState;
  head_branch: string;
  base_branch: string;
  head_sha: string;
  base_sha: string;
  additions: number;
  deletions: number;
  changed_files: number;
  created_at: string;
  updated_at: string;
}

export interface PullRequestDetail extends PullRequest {
  repository_full_name?: string | null;
  diff_content?: string | null;
  diff_error?: string | null;
}

export interface ReviewComment {
  id: string;
  review_id: string;
  file_path: string;
  line_number?: number | null;
  side: string;
  category: Category;
  severity: Severity;
  title: string;
  comment_body: string;
  code_snippet?: string | null;
  suggested_fix?: string | null;
  is_posted_to_github: boolean;
  created_at: string;
}

export interface Review {
  id: string;
  pull_request_id: string;
  status: ReviewStatus;
  commit_sha: string;
  overall_score?: number | null;
  security_score?: number | null;
  performance_score?: number | null;
  maintainability_score?: number | null;
  technical_debt_hours?: number | null;
  risk_level: RiskLevel;
  executive_summary?: string | null;
  breaking_changes?: string[] | null;
  ai_model_used?: string | null;
  execution_time_seconds?: number | null;
  error_message?: string | null;
  created_at: string;
  completed_at?: string | null;
  comments: ReviewComment[];
}

export interface ReviewTriggerResponse {
  review_id: string;
  pull_request_id: string;
  status: ReviewStatus;
}

export interface DashboardMetrics {
  total_repositories: number;
  total_pull_requests: number;
  total_reviews: number;
  average_overall_score: number | null;
  average_security_score: number | null;
  average_performance_score: number | null;
  total_technical_debt_hours: number;
  critical_findings_count: number;
}

export interface TrendPoint {
  day: string;
  reviews: number;
  average_overall_score: number | null;
  average_security_score: number | null;
  technical_debt_hours: number;
}

export interface SystemInfo {
  version: string;
  environment: string;
  llm_provider: 'ollama' | 'openai' | 'gemini';
  llm_model: string;
  github_oauth_enabled: boolean;
  webhooks_enabled: boolean;
}

export type TestFramework = 'pytest' | 'unittest' | 'jest' | 'vitest' | 'junit' | 'go-test';
export type DocType = 'func_doc' | 'readme' | 'api_doc';
export type Language = 'python' | 'typescript' | 'javascript' | 'java' | 'go' | 'rust' | 'csharp' | 'cpp';
