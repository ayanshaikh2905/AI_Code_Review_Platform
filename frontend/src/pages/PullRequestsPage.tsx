import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { prService, PullRequest } from '../services/prService';
import { reviewService } from '../services/reviewService';
import { GitPullRequest, RefreshCw, Sparkles, ArrowRight, Inbox } from 'lucide-react';

export const PullRequestsPage: React.FC = () => {
  const [prs, setPrs] = useState<PullRequest[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchParams] = useSearchParams();
  const repoId = searchParams.get('repo');
  const navigate = useNavigate();

  useEffect(() => {
    if (repoId) {
      prService.getRepoPullRequests(repoId)
        .then((data) => setPrs(data))
        .catch(() => setPrs([]))
        .finally(() => setLoading(false));
    } else {
      setPrs([]);
      setLoading(false);
    }
  }, [repoId]);

  const handleTriggerReview = (prId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    reviewService.triggerReview(prId).then(() => {
      navigate(`/review/${prId}`);
    });
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Pull Requests</h1>
          <p className="text-xs text-slate-400 mt-1">Review active pull requests and trigger deep multi-file AI code quality analysis.</p>
        </div>
      </div>

      {/* PR Cards List */}
      {prs.length > 0 ? (
        <div className="space-y-4">
          {prs.map((pr) => (
            <div
              key={pr.id}
              onClick={() => navigate(`/review/${pr.id}`)}
              className="glass-card p-5 rounded-2xl border border-slate-800 hover:border-indigo-500/40 cursor-pointer transition flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="flex items-start space-x-4">
                <img src={pr.author_avatar_url || 'https://github.com/github.png'} alt="Author" className="h-9 w-9 rounded-full border border-slate-700 mt-1" />
                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-bold text-indigo-400">#{pr.github_pr_number}</span>
                    <h3 className="font-semibold text-sm text-slate-100 hover:text-indigo-300 transition">{pr.title}</h3>
                  </div>
                  <p className="text-xs text-slate-400 line-clamp-1">{pr.description}</p>
                  <div className="flex items-center space-x-3 text-[11px] text-slate-400 pt-1 font-mono">
                    <span>author: {pr.author_github_username}</span>
                    <span>•</span>
                    <span className="text-emerald-400">+{pr.additions}</span>
                    <span className="text-rose-400">-{pr.deletions}</span>
                    <span>•</span>
                    <span>{pr.head_branch} → {pr.base_branch}</span>
                  </div>
                </div>
              </div>

              <div className="flex items-center space-x-3 self-end md:self-center">
                <button
                  onClick={(e) => handleTriggerReview(pr.id, e)}
                  className="flex items-center space-x-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-3.5 py-2 rounded-xl transition shadow-lg shadow-indigo-600/20"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Run AI Review</span>
                </button>
                <ArrowRight className="h-4 w-4 text-slate-500" />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="glass-panel p-12 rounded-2xl border border-slate-800 flex flex-col items-center justify-center text-center space-y-4">
          <Inbox className="h-12 w-12 text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-slate-200">No Synced Pull Requests Found</h3>
            <p className="text-xs text-slate-400 max-w-md">Connect a GitHub repository and click 'Sync Pull Requests' to fetch active PRs for review.</p>
          </div>
        </div>
      )}
    </div>
  );
};
