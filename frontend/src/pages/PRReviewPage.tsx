import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertTriangle, ArrowLeft, ExternalLink, GitBranch, Inbox, ListChecks, RotateCw, Sparkles } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { motion } from 'framer-motion';
import { InteractiveCard } from '../components/fx/InteractiveCard';
import { Magnetic } from '../components/fx/Magnetic';
import { ScoreRing } from '../components/fx/ScoreRing';
import { Stagger, StaggerItem } from '../components/fx/motion';
import { Alert, CardHeader, EmptyState, ErrorState, Skeleton, Spinner } from '../components/ui/primitives';
import { DiffViewer } from '../components/diff/DiffViewer';
import { CommentCard } from '../components/review/CommentCard';
import { PRStateBadge, ReviewStatusBadge, RiskBadge } from '../components/review/badges';
import { usePRReviews, usePullRequest, useTriggerReview } from '../services/queries';
import type { Review, Severity } from '../services/types';
import { cn, formatRelativeTime, getErrorMessage, shortSha } from '../lib/utils';

const SEVERITY_ORDER: Severity[] = ['critical', 'high', 'medium', 'low', 'info'];

export default function PRReviewPage() {
  const { prId = '' } = useParams<{ prId: string }>();
  const pr = usePullRequest(prId);
  const reviews = usePRReviews(prId);
  const trigger = useTriggerReview();
  const [tab, setTab] = useState<'findings' | 'diff'>('findings');

  const latest: Review | undefined = reviews.data?.[0];
  const isRunning = latest?.status === 'pending' || latest?.status === 'in_progress';
  const stale = latest && pr.data && latest.commit_sha !== pr.data.head_sha;

  const sortedComments = useMemo(
    () => [...(latest?.comments ?? [])].sort((a, b) => SEVERITY_ORDER.indexOf(a.severity) - SEVERITY_ORDER.indexOf(b.severity)),
    [latest],
  );

  if (pr.isError) {
    return <ErrorState message={getErrorMessage(pr.error)} onRetry={() => pr.refetch()} />;
  }

  const runReview = () => trigger.mutate(prId);

  return (
    <div className="space-y-6">
      <Link
        to={pr.data ? `/pull-requests?repo=${pr.data.repository_id}` : '/pull-requests'}
        className="inline-flex items-center gap-1 text-sm text-muted hover:text-foreground"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Pull requests
      </Link>

      {/* Header */}
      {pr.isLoading ? (
        <Skeleton className="h-24" />
      ) : (
        pr.data && (
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <PRStateBadge state={pr.data.state} />
                {pr.data.repository_full_name && <span className="text-sm text-muted">{pr.data.repository_full_name}</span>}
              </div>
              <h1 className="mt-2 text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
                {pr.data.title} <span className="font-normal text-muted">#{pr.data.github_pr_number}</span>
              </h1>
              <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                <span>by {pr.data.author_github_username}</span>
                <span className="flex items-center gap-1 font-mono">
                  <GitBranch className="h-3 w-3" /> {pr.data.head_branch} → {pr.data.base_branch}
                </span>
                <span className="font-mono">{shortSha(pr.data.head_sha)}</span>
                {pr.data.repository_full_name && (
                  <a
                    href={`https://github.com/${pr.data.repository_full_name}/pull/${pr.data.github_pr_number}`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1 hover:text-foreground"
                  >
                    View on GitHub <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
            <Magnetic>
              <Button
                onClick={runReview}
                loading={trigger.isPending}
                disabled={isRunning}
                icon={latest ? <RotateCw className="h-4 w-4" /> : <Sparkles className="h-4 w-4" />}
              >
                {isRunning ? 'Review running…' : latest ? 'Re-run review' : 'Run AI review'}
              </Button>
            </Magnetic>
          </div>
        )
      )}

      {/* Review summary */}
      {reviews.isLoading ? (
        <Skeleton className="h-48" />
      ) : !latest ? (
        <InteractiveCard>
          <EmptyState
            icon={<Sparkles className="h-5 w-5" />}
            title="Not reviewed yet"
            description="Run an AI review to get quality scores, security findings and inline suggestions for this pull request."
            action={
              <Magnetic>
                <Button onClick={runReview} loading={trigger.isPending} icon={<Sparkles className="h-4 w-4" />}>
                  Run AI review
                </Button>
              </Magnetic>
            }
          />
        </InteractiveCard>
      ) : isRunning ? (
        <InteractiveCard className="relative flex items-center gap-4 overflow-hidden p-6">
          <motion.span
            aria-hidden
            className="pointer-events-none absolute inset-y-0 w-1/3 bg-gradient-to-r from-transparent via-indigo-500/15 to-transparent"
            animate={{ x: ['-100%', '300%'] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
          />
          <Spinner className="h-6 w-6 text-indigo-300" />
          <div>
            <p className="text-sm font-medium text-foreground">{latest.status === 'pending' ? 'Review queued' : 'Reviewing changes…'}</p>
            <p className="text-sm text-muted">Fetching the diff, scanning for vulnerabilities and asking the AI reviewer. This page updates automatically.</p>
          </div>
        </InteractiveCard>
      ) : latest.status === 'failed' ? (
        <Alert>
          <p className="font-medium">The last review failed</p>
          <p className="mt-0.5 opacity-90">{latest.error_message || 'Unknown error'}</p>
        </Alert>
      ) : (
        <InteractiveCard>
          <CardHeader
            title={
              <span className="flex flex-wrap items-center gap-2">
                Review summary <ReviewStatusBadge status={latest.status} /> <RiskBadge risk={latest.risk_level} />
              </span>
            }
            description={
              <>
                {latest.ai_model_used} · {formatRelativeTime(latest.completed_at ?? latest.created_at)}
                {latest.execution_time_seconds != null && ` · ${latest.execution_time_seconds.toFixed(1)}s`}
                {' · commit '}
                <span className="font-mono">{shortSha(latest.commit_sha)}</span>
              </>
            }
          />
          <div className="space-y-5 p-5">
            {stale && (
              <Alert tone="warning">New commits were pushed since this review. Re-run the review to analyse the latest changes.</Alert>
            )}
            <div className="grid grid-cols-2 gap-6 rounded-lg border border-border bg-background/40 py-5 sm:grid-cols-4">
              <ScoreRing label="Overall" score={latest.overall_score} />
              <ScoreRing label="Security" score={latest.security_score} />
              <ScoreRing label="Performance" score={latest.performance_score} />
              <ScoreRing label="Maintainability" score={latest.maintainability_score} />
            </div>
            {latest.executive_summary && <p className="text-sm leading-relaxed text-slate-300">{latest.executive_summary}</p>}
            {!!latest.breaking_changes?.length && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4">
                <p className="flex items-center gap-2 text-sm font-medium text-amber-200">
                  <AlertTriangle className="h-4 w-4" /> Potential breaking changes
                </p>
                <ul className="mt-2 list-disc space-y-1 pl-6 text-sm text-amber-100/80">
                  {latest.breaking_changes.map((b) => (
                    <li key={b}>{b}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </InteractiveCard>
      )}

      {/* Findings / diff */}
      <div>
        <div className="mb-3 flex items-center gap-1 border-b border-border" role="tablist">
          {(
            [
              ['findings', `Findings${latest?.status === 'completed' ? ` (${sortedComments.length})` : ''}`, ListChecks],
              ['diff', 'Files changed', GitBranch],
            ] as const
          ).map(([key, label, Icon]) => (
            <button
              key={key}
              role="tab"
              aria-selected={tab === key}
              onClick={() => setTab(key)}
              className={cn(
                'relative -mb-px flex items-center gap-2 px-3 py-2 text-sm font-medium transition-colors',
                tab === key ? 'text-foreground' : 'text-muted hover:text-foreground',
              )}
            >
              <Icon className="h-4 w-4" /> {label}
              {tab === key && (
                <motion.span
                  layoutId="review-tab-underline"
                  className="absolute inset-x-0 -bottom-px h-0.5 rounded-full bg-primary shadow-[0_0_12px] shadow-primary/60"
                  transition={{ type: 'spring', stiffness: 500, damping: 38 }}
                />
              )}
            </button>
          ))}
        </div>

        <motion.div key={tab} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
        {tab === 'findings' ? (
          latest?.status !== 'completed' ? (
            <p className="py-8 text-center text-sm text-muted">Findings appear here once a review completes.</p>
          ) : sortedComments.length === 0 ? (
            <InteractiveCard>
              <EmptyState icon={<Inbox className="h-5 w-5" />} title="No issues found" description="The reviewer didn't flag anything in this change." />
            </InteractiveCard>
          ) : (
            <Stagger key={latest.id} className="space-y-3">
              {sortedComments.map((c) => (
                <StaggerItem key={c.id}>
                  <CommentCard comment={c} />
                </StaggerItem>
              ))}
            </Stagger>
          )
        ) : pr.isLoading ? (
          <Skeleton className="h-64" />
        ) : pr.data?.diff_content ? (
          <DiffViewer diff={pr.data.diff_content} comments={latest?.status === 'completed' ? latest.comments : []} />
        ) : (
          <Alert tone="warning">{pr.data?.diff_error || 'The diff is unavailable.'}</Alert>
        )}
        </motion.div>
      </div>
    </div>
  );
}
