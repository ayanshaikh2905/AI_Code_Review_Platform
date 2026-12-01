import { useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ChevronRight, FolderGit2, GitBranch, GitPullRequest, RefreshCw } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Avatar, Card, EmptyState, ErrorState, PageHeader, Skeleton } from '../components/ui/primitives';
import { PRStateBadge } from '../components/review/badges';
import { useRepoPullRequests, useRepositories, useSyncPullRequests } from '../services/queries';
import { toast } from '../store/useToastStore';
import { formatRelativeTime, getErrorMessage } from '../lib/utils';

export default function PullRequestsPage() {
  const [params, setParams] = useSearchParams();
  const repos = useRepositories();
  const repoId = params.get('repo');

  // Default to the first connected repository so the page is never empty for no reason.
  useEffect(() => {
    if (!repoId && repos.data?.length) setParams({ repo: repos.data[0].id }, { replace: true });
  }, [repoId, repos.data, setParams]);

  const prs = useRepoPullRequests(repoId);
  const sync = useSyncPullRequests();
  const selectedRepo = repos.data?.find((r) => r.id === repoId);

  const handleSync = () => {
    if (!repoId) return;
    sync.mutate(repoId, {
      onSuccess: (data) => toast.success('Pull requests synced', `${data.length} pull requests from GitHub`),
    });
  };

  if (!repos.isLoading && repos.data?.length === 0) {
    return (
      <div className="space-y-6">
        <PageHeader title="Pull requests" />
        <Card>
          <EmptyState
            icon={<FolderGit2 className="h-5 w-5" />}
            title="Connect a repository first"
            description="Pull requests are synced from the repositories you connect."
            action={
              <Link to="/repositories">
                <Button>Connect repository</Button>
              </Link>
            }
          />
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pull requests"
        description="Select a pull request to view its diff and AI review."
        actions={
          <>
            <select
              className="input h-9 w-auto min-w-[14rem] py-0"
              value={repoId ?? ''}
              onChange={(e) => setParams({ repo: e.target.value })}
              aria-label="Repository"
              disabled={repos.isLoading}
            >
              {repos.data?.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.full_name}
                </option>
              ))}
            </select>
            <Button variant="secondary" icon={<RefreshCw className="h-4 w-4" />} loading={sync.isPending} onClick={handleSync} disabled={!repoId}>
              Sync from GitHub
            </Button>
          </>
        }
      />

      <Card className="overflow-hidden">
        {prs.isLoading || repos.isLoading ? (
          <div className="divide-y divide-border">
            {[0, 1, 2].map((i) => (
              <div key={i} className="flex items-center gap-4 p-4">
                <Skeleton className="h-8 w-8 rounded-full" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-2/3" />
                  <Skeleton className="h-3 w-1/3" />
                </div>
              </div>
            ))}
          </div>
        ) : prs.isError ? (
          <ErrorState message={getErrorMessage(prs.error)} onRetry={() => prs.refetch()} />
        ) : !prs.data?.length ? (
          <EmptyState
            icon={<GitPullRequest className="h-5 w-5" />}
            title="No pull requests synced"
            description={`Fetch the latest pull requests for ${selectedRepo?.full_name ?? 'this repository'} from GitHub.`}
            action={
              <Button icon={<RefreshCw className="h-4 w-4" />} loading={sync.isPending} onClick={handleSync}>
                Sync from GitHub
              </Button>
            }
          />
        ) : (
          <ul className="divide-y divide-border">
            {prs.data.map((pr) => (
              <li key={pr.id}>
                <Link to={`/review/${pr.id}`} className="group flex items-center gap-4 px-4 py-3.5 transition-colors hover:bg-surface-raised">
                  <Avatar src={pr.author_avatar_url} name={pr.author_github_username} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="truncate text-sm font-medium text-foreground group-hover:text-indigo-200">{pr.title}</span>
                      <PRStateBadge state={pr.state} />
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
                      <span>
                        #{pr.github_pr_number} by {pr.author_github_username}
                      </span>
                      <span className="hidden items-center gap-1 font-mono sm:flex">
                        <GitBranch className="h-3 w-3" />
                        {pr.head_branch} → {pr.base_branch}
                      </span>
                      {pr.changed_files > 0 && (
                        <span className="font-mono">
                          <span className="text-emerald-400">+{pr.additions}</span> <span className="text-rose-400">−{pr.deletions}</span>
                        </span>
                      )}
                      <span>updated {formatRelativeTime(pr.updated_at)}</span>
                    </div>
                  </div>
                  <ChevronRight className="h-4 w-4 shrink-0 text-muted group-hover:text-foreground" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
