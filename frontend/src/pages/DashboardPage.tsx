import React, { useEffect, useState } from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, BarChart, Bar } from 'recharts';
import { ShieldCheck, Cpu, AlertTriangle, Clock, GitPullRequest, FolderGit2, Sparkles, TrendingUp, Inbox } from 'lucide-react';
import { api } from '../services/api';

interface MetricSummary {
  total_repositories: number;
  total_pull_requests: number;
  total_reviews: number;
  average_overall_score: number;
  average_security_score: number;
  average_performance_score: number;
  total_technical_debt_hours: number;
}

export const DashboardPage: React.FC = () => {
  const [metrics, setMetrics] = useState<MetricSummary | null>(null);
  const [chartData, setChartData] = useState<any[]>([]);

  useEffect(() => {
    api.get('/analytics/dashboard')
      .then((res) => {
        setMetrics(res.data);
      })
      .catch(() => {
        setMetrics({
          total_repositories: 0,
          total_pull_requests: 0,
          total_reviews: 0,
          average_overall_score: 0,
          average_security_score: 0,
          average_performance_score: 0,
          total_technical_debt_hours: 0,
        });
      });
  }, []);

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 glass-panel p-6 rounded-2xl border border-indigo-500/20 bg-gradient-to-r from-slate-900 via-indigo-950/30 to-slate-900">
        <div>
          <div className="inline-flex items-center space-x-2 bg-indigo-500/10 border border-indigo-500/30 px-3 py-1 rounded-full text-indigo-400 text-xs font-semibold uppercase tracking-wider mb-2">
            <Sparkles className="h-3.5 w-3.5" />
            <span>AI Code Review Platform</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-100 tracking-tight">Enterprise Code Quality & Security Overview</h1>
          <p className="text-slate-400 text-xs mt-1">Real-time analysis powered by Tree-sitter AST, static OWASP security rules, and LLM reasoning.</p>
        </div>
      </div>

      {/* KPI Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="glass-card p-5 rounded-2xl space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Overall Quality Score</span>
            <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Cpu className="h-4 w-4" />
            </div>
          </div>
          <div className="text-3xl font-bold text-slate-100">{metrics?.average_overall_score ?? 0}<span className="text-sm font-normal text-slate-400">/100</span></div>
          <div className="text-[11px] text-slate-400 font-medium">Real-time repository average</div>
        </div>

        <div className="glass-card p-5 rounded-2xl space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Security Rating</span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <ShieldCheck className="h-4 w-4" />
            </div>
          </div>
          <div className="text-3xl font-bold text-slate-100">{metrics?.average_security_score ?? 0}<span className="text-sm font-normal text-slate-400">/100</span></div>
          <div className="text-[11px] text-slate-400 font-medium">OWASP security score</div>
        </div>

        <div className="glass-card p-5 rounded-2xl space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Technical Debt</span>
            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <Clock className="h-4 w-4" />
            </div>
          </div>
          <div className="text-3xl font-bold text-slate-100">{metrics?.total_technical_debt_hours ?? 0}<span className="text-sm font-normal text-slate-400"> hrs</span></div>
          <div className="text-[11px] text-slate-400 font-medium">Accumulated refactoring debt</div>
        </div>

        <div className="glass-card p-5 rounded-2xl space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Reviewed Pull Requests</span>
            <div className="p-2 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <GitPullRequest className="h-4 w-4" />
            </div>
          </div>
          <div className="text-3xl font-bold text-slate-100">{metrics?.total_reviews ?? 0}</div>
          <div className="text-[11px] text-indigo-400 font-medium">Across {metrics?.total_repositories ?? 0} repositories</div>
        </div>
      </div>

      {/* Analytics Charts & Empty States */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="text-sm font-semibold text-slate-200">Security & Code Quality Trends</h3>
          {chartData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }} />
                  <Area type="monotone" dataKey="security" stroke="#10b981" fill="#10b98133" name="Security Rating" />
                  <Area type="monotone" dataKey="quality" stroke="#6366f1" fill="#6366f133" name="Code Quality" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center p-6 border border-dashed border-slate-800 rounded-xl space-y-2">
              <Inbox className="h-8 w-8 text-slate-600" />
              <p className="text-xs font-semibold text-slate-400">No Review Analytics Yet</p>
              <p className="text-[11px] text-slate-500 max-w-xs">Connect a GitHub repository and execute your first PR review to view live quality trend graphs.</p>
            </div>
          )}
        </div>

        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="text-sm font-semibold text-slate-200">Technical Debt Hours Reduced</h3>
          {chartData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }} />
                  <Bar dataKey="debt" fill="#f59e0b" radius={[4, 4, 0, 0]} name="Debt Hours" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center p-6 border border-dashed border-slate-800 rounded-xl space-y-2">
              <Inbox className="h-8 w-8 text-slate-600" />
              <p className="text-xs font-semibold text-slate-400">No Technical Debt Data Recorded</p>
              <p className="text-[11px] text-slate-500 max-w-xs">Refactoring debt will automatically calculate as code reviews complete.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
