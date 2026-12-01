import { Link } from 'react-router-dom';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BarChart3, Clock, FolderGit2, GitPullRequest, Gauge, ShieldAlert, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { Button } from '../components/ui/Button';
import { EmptyState, ErrorState, PageHeader, Skeleton, CardHeader } from '../components/ui/primitives';
import { AnimatedNumber } from '../components/fx/AnimatedNumber';
import { InteractiveCard } from '../components/fx/InteractiveCard';
import { Magnetic } from '../components/fx/Magnetic';
import { Stagger, StaggerItem } from '../components/fx/motion';
import { useDashboard, useTrends } from '../services/queries';
import { cn, getErrorMessage, scoreTone } from '../lib/utils';

const toneText = { success: 'text-emerald-300', warning: 'text-amber-300', danger: 'text-rose-300', neutral: 'text-foreground' };
const toneIcon = {
  success: 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/20',
  warning: 'bg-amber-500/10 text-amber-300 ring-amber-500/20',
  danger: 'bg-rose-500/10 text-rose-300 ring-rose-500/20',
  neutral: 'bg-primary/10 text-indigo-300 ring-primary/20',
};

function StatCard({ label, value, decimals = 0, suffix, hint, icon, tone = 'neutral', loading }: {
  label: string;
  value: number | null | undefined;
  decimals?: number;
  suffix?: string;
  hint?: ReactNode;
  icon: ReactNode;
  tone?: keyof typeof toneText;
  loading?: boolean;
}) {
  return (
    <StaggerItem>
      <InteractiveCard tilt={6} className="h-full p-5">
        <div className="flex items-center justify-between text-muted">
          <span className="text-xs font-medium">{label}</span>
          <span className={cn('flex h-8 w-8 items-center justify-center rounded-lg ring-1 ring-inset transition-transform duration-300 group-hover/spot:scale-110 group-hover/spot:-rotate-6', toneIcon[tone])}>
            {icon}
          </span>
        </div>
        {loading ? (
          <Skeleton className="mt-3 h-8 w-20" />
        ) : (
          <p className={cn('mt-2 text-3xl font-semibold tracking-tight', toneText[tone])}>
            {value == null ? '—' : <AnimatedNumber value={value} decimals={decimals} />}
            {suffix && value != null && <span className="ml-1 text-sm font-normal text-muted">{suffix}</span>}
          </p>
        )}
        {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
      </InteractiveCard>
    </StaggerItem>
  );
}

const tooltipStyle = {
  contentStyle: { background: 'hsl(220 33% 11%)', border: '1px solid hsl(217 25% 17%)', borderRadius: 8, fontSize: 12 },
  labelStyle: { color: '#cbd5e1' },
};

const formatDay = (d: string) => new Date(`${d}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });

export default function DashboardPage() {
  const dashboard = useDashboard();
  const trends = useTrends(30);
  const m = dashboard.data;

  if (dashboard.isError) {
    return <ErrorState message={getErrorMessage(dashboard.error)} onRetry={() => dashboard.refetch()} />;
  }

  const hasData = (m?.total_reviews ?? 0) > 0;

  return (
    <div className="space-y-6">
      <PageHeader title="Overview" description="Quality and security signals across your connected repositories." />

      <Stagger className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Average quality score"
          icon={<Gauge className="h-4 w-4" />}
          value={m?.average_overall_score}
          suffix="/ 100"
          tone={scoreTone(m?.average_overall_score)}
          hint={`${m?.total_reviews ?? 0} completed reviews`}
          loading={dashboard.isLoading}
        />
        <StatCard
          label="Average security score"
          icon={<ShieldCheck className="h-4 w-4" />}
          value={m?.average_security_score}
          suffix="/ 100"
          tone={scoreTone(m?.average_security_score)}
          hint="Static rules + AI analysis"
          loading={dashboard.isLoading}
        />
        <StatCard
          label="Critical findings"
          icon={<ShieldAlert className="h-4 w-4" />}
          value={m?.critical_findings_count ?? 0}
          tone={(m?.critical_findings_count ?? 0) > 0 ? 'danger' : 'neutral'}
          hint="Across all completed reviews"
          loading={dashboard.isLoading}
        />
        <StatCard
          label="Estimated tech debt"
          icon={<Clock className="h-4 w-4" />}
          value={m?.total_technical_debt_hours ?? 0}
          decimals={1}
          suffix="hrs"
          hint={
            <span className="flex items-center gap-3">
              <span className="flex items-center gap-1"><FolderGit2 className="h-3 w-3" />{m?.total_repositories ?? 0} repos</span>
              <span className="flex items-center gap-1"><GitPullRequest className="h-3 w-3" />{m?.total_pull_requests ?? 0} PRs</span>
            </span>
          }
          loading={dashboard.isLoading}
        />
      </Stagger>

      {!dashboard.isLoading && !hasData ? (
        <InteractiveCard>
          <EmptyState
            icon={<BarChart3 className="h-5 w-5" />}
            title="No reviews yet"
            description="Connect a repository, sync its pull requests and run your first AI review to see trends here."
            action={
              <Link to={m?.total_repositories ? '/pull-requests' : '/repositories'}>
                <Magnetic>
                  <Button>{m?.total_repositories ? 'Review a pull request' : 'Connect a repository'}</Button>
                </Magnetic>
              </Link>
            }
          />
        </InteractiveCard>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <InteractiveCard>
            <CardHeader title="Quality & security trend" description="Daily average scores, last 30 days" />
            <div className="h-64 p-4">
              {trends.isLoading ? (
                <Skeleton className="h-full w-full" />
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trends.data} margin={{ left: -20, right: 8, top: 8 }}>
                    <defs>
                      <linearGradient id="q" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#6366f1" stopOpacity={0.35} />
                        <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="s" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#10b981" stopOpacity={0.3} />
                        <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke="hsl(217 25% 17%)" vertical={false} />
                    <XAxis dataKey="day" tickFormatter={formatDay} stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                    <Tooltip {...tooltipStyle} labelFormatter={formatDay} />
                    <Area type="monotone" dataKey="average_overall_score" name="Quality" stroke="#818cf8" fill="url(#q)" strokeWidth={2} connectNulls animationDuration={1200} animationEasing="ease-out" />
                    <Area type="monotone" dataKey="average_security_score" name="Security" stroke="#34d399" fill="url(#s)" strokeWidth={2} connectNulls animationDuration={1200} animationEasing="ease-out" />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </div>
          </InteractiveCard>
          <InteractiveCard>
            <CardHeader title="Review activity" description="Completed reviews per day" />
            <div className="h-64 p-4">
              {trends.isLoading ? (
                <Skeleton className="h-full w-full" />
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trends.data} margin={{ left: -20, right: 8, top: 8 }}>
                    <CartesianGrid stroke="hsl(217 25% 17%)" vertical={false} />
                    <XAxis dataKey="day" tickFormatter={formatDay} stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis allowDecimals={false} stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                    <Tooltip {...tooltipStyle} labelFormatter={formatDay} cursor={{ fill: 'hsl(217 25% 17% / 0.4)' }} />
                    <Bar dataKey="reviews" name="Reviews" fill="#6366f1" radius={[4, 4, 0, 0]} maxBarSize={28} animationDuration={900} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </InteractiveCard>
        </div>
      )}
    </div>
  );
}
