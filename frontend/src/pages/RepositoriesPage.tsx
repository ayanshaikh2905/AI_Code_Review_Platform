import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Check, FolderGit2, Github, Lock, Plus, Search, Trash2, X } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { AnimatePresence, motion } from 'framer-motion';
import { InteractiveCard } from '../components/fx/InteractiveCard';
import { Magnetic } from '../components/fx/Magnetic';
import { Stagger, StaggerItem } from '../components/fx/motion';
import { dialogMotion, overlayMotion } from '../components/fx/variants';
import { Badge, EmptyState, ErrorState, PageHeader, Skeleton, Spinner, Switch } from '../components/ui/primitives';
import {
  useDisconnectRepository,
  useGitHubRepositories,
  useImportRepository,
  useMe,
  useRepositories,
  useUpdateRepository,
} from '../services/queries';
import type { Repository } from '../services/types';
import { toast } from '../store/useToastStore';
import { getErrorMessage } from '../lib/utils';

export default function RepositoriesPage() {
  const repos = useRepositories();
  const [importOpen, setImportOpen] = useState(false);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Repositories"
        description="Repositories connected for automated AI pull request review."
        actions={
          <Magnetic>
            <Button icon={<Plus className="h-4 w-4" />} onClick={() => setImportOpen(true)}>
              Connect repository
            </Button>
          </Magnetic>
        }
      />

      {repos.isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {[0, 1].map((i) => (
            <Skeleton key={i} className="h-44" />
          ))}
        </div>
      ) : repos.isError ? (
        <ErrorState message={getErrorMessage(repos.error)} onRetry={() => repos.refetch()} />
      ) : repos.data!.length === 0 ? (
        <InteractiveCard>
          <EmptyState
            icon={<FolderGit2 className="h-5 w-5" />}
            title="No repositories connected"
            description="Connect a GitHub repository to start reviewing its pull requests."
            action={
              <Magnetic>
                <Button onClick={() => setImportOpen(true)}>Connect repository</Button>
              </Magnetic>
            }
          />
        </InteractiveCard>
      ) : (
        <Stagger className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {repos.data!.map((repo) => (
            <StaggerItem key={repo.id}>
              <RepositoryCard repo={repo} />
            </StaggerItem>
          ))}
        </Stagger>
      )}

      <AnimatePresence>{importOpen && <ImportDialog onClose={() => setImportOpen(false)} />}</AnimatePresence>
    </div>
  );
}

function RepositoryCard({ repo }: { repo: Repository }) {
  const update = useUpdateRepository();
  const disconnect = useDisconnectRepository();

  const handleDisconnect = () => {
    if (!window.confirm(`Disconnect ${repo.full_name}? Its synced pull requests and reviews will be deleted.`)) return;
    disconnect.mutate(repo.id, { onSuccess: () => toast.success('Repository disconnected', repo.full_name) });
  };

  return (
    <InteractiveCard tilt={2} className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3 p-5">
        <div className="flex min-w-0 items-start gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-raised text-muted transition-all duration-300 group-hover/spot:border-primary/40 group-hover/spot:text-indigo-300">
            <FolderGit2 className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <a
              href={`https://github.com/${repo.full_name}`}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-1.5 truncate text-sm font-semibold text-foreground hover:text-indigo-300"
            >
              {repo.is_private && <Lock className="h-3 w-3 shrink-0 text-muted" aria-label="Private" />}
              <span className="truncate">{repo.full_name}</span>
            </a>
            <p className="mt-0.5 text-xs text-muted">
              {repo.language || 'Unknown language'} · <span className="font-mono">{repo.default_branch}</span>
            </p>
          </div>
        </div>
        <button
          onClick={handleDisconnect}
          disabled={disconnect.isPending}
          className="rounded-md p-1.5 text-muted hover:bg-rose-500/10 hover:text-rose-300"
          aria-label={`Disconnect ${repo.full_name}`}
          title="Disconnect"
        >
          {disconnect.isPending ? <Spinner className="h-4 w-4" /> : <Trash2 className="h-4 w-4" />}
        </button>
      </div>

      <div className="space-y-3 border-t border-border px-5 py-4">
        <Switch
          label="Auto-review new pull requests"
          description="Runs when a PR is opened or updated (requires webhook)"
          checked={repo.auto_review_enabled}
          onChange={(v) => update.mutate({ id: repo.id, auto_review_enabled: v })}
        />
        <Switch
          label="Post comments to GitHub"
          description="Publish the review and inline findings on the PR"
          checked={repo.post_inline_comments}
          onChange={(v) => update.mutate({ id: repo.id, post_inline_comments: v })}
        />
      </div>

      <div className="mt-auto border-t border-border px-5 py-3">
        <Link
          to={`/pull-requests?repo=${repo.id}`}
          className="group/link inline-flex items-center gap-1 text-sm font-medium text-indigo-300 hover:text-indigo-200"
        >
          View pull requests <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover/link:translate-x-1" />
        </Link>
      </div>
    </InteractiveCard>
  );
}

function ImportDialog({ onClose }: { onClose: () => void }) {
  const me = useMe();
  const githubConnected = Boolean(me.data?.github_connected);
  const available = useGitHubRepositories(githubConnected);
  const importRepo = useImportRepository();
  const [filter, setFilter] = useState('');
  const [importingId, setImportingId] = useState<number | null>(null);

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    return (available.data ?? []).filter((r) => !q || r.full_name.toLowerCase().includes(q));
  }, [available.data, filter]);

  return (
    <motion.div {...overlayMotion} className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 p-0 backdrop-blur-sm sm:items-center sm:p-4" onClick={onClose}>
      <motion.div
        {...dialogMotion}
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-title"
        className="flex max-h-[85vh] w-full max-w-lg flex-col rounded-t-xl border border-border bg-surface shadow-2xl sm:rounded-xl"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.key === 'Escape' && onClose()}
      >
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <h2 id="import-title" className="text-sm font-semibold text-foreground">
            Connect a GitHub repository
          </h2>
          <button onClick={onClose} className="rounded-md p-1 text-muted hover:text-foreground" aria-label="Close">
            <X className="h-4 w-4" />
          </button>
        </div>

        {me.isLoading ? (
          <div className="flex justify-center p-10">
            <Spinner />
          </div>
        ) : !githubConnected ? (
          <EmptyState
            icon={<Github className="h-5 w-5" />}
            title="GitHub account not connected"
            description="Sign in with GitHub to grant access to your repositories."
            action={
              <Link to="/settings">
                <Button variant="secondary">Go to settings</Button>
              </Link>
            }
          />
        ) : (
          <>
            <div className="border-b border-border p-3">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
                <input
                  autoFocus
                  className="input pl-9"
                  placeholder="Filter repositories…"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                  aria-label="Filter repositories"
                />
              </div>
            </div>
            <div className="flex-1 overflow-y-auto p-2">
              {available.isLoading ? (
                <div className="flex justify-center p-10">
                  <Spinner />
                </div>
              ) : available.isError ? (
                <ErrorState message={getErrorMessage(available.error)} onRetry={() => available.refetch()} />
              ) : filtered.length === 0 ? (
                <p className="p-8 text-center text-sm text-muted">No repositories match.</p>
              ) : (
                <ul className="space-y-1">
                  {filtered.map((r) => (
                    <li key={r.github_repo_id} className="flex items-center justify-between gap-3 rounded-lg px-3 py-2.5 transition-colors hover:bg-surface-raised">
                      <div className="min-w-0">
                        <p className="flex items-center gap-1.5 truncate text-sm text-foreground">
                          {r.is_private && <Lock className="h-3 w-3 shrink-0 text-muted" />}
                          <span className="truncate">{r.full_name}</span>
                        </p>
                        <p className="truncate text-xs text-muted">{r.description || r.language || 'No description'}</p>
                      </div>
                      {r.is_connected ? (
                        <Badge tone="success">
                          <Check className="h-3 w-3" /> Connected
                        </Badge>
                      ) : (
                        <Button
                          size="sm"
                          variant="secondary"
                          loading={importingId === r.github_repo_id}
                          disabled={importRepo.isPending}
                          onClick={() => {
                            setImportingId(r.github_repo_id);
                            importRepo.mutate(r, {
                              onSuccess: () => {
                                toast.success('Repository connected', r.full_name);
                                onClose();
                              },
                              onSettled: () => setImportingId(null),
                            });
                          }}
                        >
                          Connect
                        </Button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </>
        )}
      </motion.div>
    </motion.div>
  );
}
