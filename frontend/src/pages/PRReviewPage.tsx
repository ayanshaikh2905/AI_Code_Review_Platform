import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { reviewService, Review } from '../services/reviewService';
import { prService, PullRequest } from '../services/prService';
import { DiffViewer } from '../components/diff/DiffViewer';
import { ShieldCheck, Cpu, AlertTriangle, Clock, Sparkles, CheckCircle2, FileText, Code2, Inbox } from 'lucide-react';

export const PRReviewPage: React.FC = () => {
  const { prId } = useParams<{ prId: string }>();
  const [pr, setPr] = useState<PullRequest | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    if (prId) {
      prService.getPullRequestDetail(prId)
        .then((data) => setPr(data))
        .catch(() => setPr(null));

      reviewService.getPRReviews(prId)
        .then((reviews) => {
          if (reviews.length > 0) setReview(reviews[0]);
        })
        .catch(() => setReview(null))
        .finally(() => setLoading(false));
    }
  }, [prId]);

  if (!pr && !loading) {
    return (
      <div className="p-8 max-w-7xl mx-auto">
        <div className="glass-panel p-12 rounded-2xl border border-slate-800 flex flex-col items-center justify-center text-center space-y-4">
          <Inbox className="h-12 w-12 text-slate-600" />
          <h3 className="text-base font-semibold text-slate-200">Pull Request Not Found</h3>
          <p className="text-xs text-slate-400">Select a valid pull request from your connected repositories to view AI code reviews.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      {/* Header Bar */}
      <div className="glass-panel p-6 rounded-2xl border border-indigo-500/20 space-y-3">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-xs font-semibold text-indigo-400">
              <Sparkles className="h-3.5 w-3.5" />
              <span>AI Senior Engineer Review Scorecard</span>
            </div>
            <h1 className="text-xl font-bold text-slate-100 mt-1">#{pr?.github_pr_number}: {pr?.title}</h1>
            <span className="text-xs text-slate-400 font-mono">commit {pr?.head_sha} • author @{pr?.author_github_username}</span>
          </div>

          {review && (
            <div className="flex items-center space-x-3">
              <span className="text-xs font-bold uppercase px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Risk Level: {review.risk_level}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Review Executive Summary & Scorecards */}
      {review ? (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-5">
            <div className="glass-card p-5 rounded-2xl space-y-2 border border-slate-800 text-center">
              <span className="text-xs text-slate-400 font-semibold">Overall Quality</span>
              <div className="text-3xl font-bold text-slate-100">{review.overall_score}<span className="text-sm font-normal text-slate-400">/100</span></div>
            </div>
            <div className="glass-card p-5 rounded-2xl space-y-2 border border-slate-800 text-center">
              <span className="text-xs text-slate-400 font-semibold">Security Score</span>
              <div className="text-3xl font-bold text-emerald-400">{review.security_score}<span className="text-sm font-normal text-slate-400">/100</span></div>
            </div>
            <div className="glass-card p-5 rounded-2xl space-y-2 border border-slate-800 text-center">
              <span className="text-xs text-slate-400 font-semibold">Performance Score</span>
              <div className="text-3xl font-bold text-indigo-400">{review.performance_score}<span className="text-sm font-normal text-slate-400">/100</span></div>
            </div>
            <div className="glass-card p-5 rounded-2xl space-y-2 border border-slate-800 text-center">
              <span className="text-xs text-slate-400 font-semibold">Tech Debt</span>
              <div className="text-3xl font-bold text-amber-400">{review.technical_debt_hours}<span className="text-sm font-normal text-slate-400"> hrs</span></div>
            </div>
          </div>

          {review.executive_summary && (
            <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-2">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center space-x-2">
                <FileText className="h-4 w-4 text-indigo-400" />
                <span>Executive Summary</span>
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">{review.executive_summary}</p>
            </div>
          )}

          <DiffViewer
            oldValue={pr?.diff_content || ''}
            newValue={pr?.diff_content || ''}
            comments={review.comments || []}
          />
        </>
      ) : (
        <div className="glass-panel p-8 rounded-2xl border border-slate-800 text-center space-y-3">
          <p className="text-xs text-slate-300">No AI review analysis executed for this pull request yet.</p>
          <button
            onClick={() => {
              if (prId) reviewService.triggerReview(prId).then(() => window.location.reload());
            }}
            className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs px-4 py-2 rounded-xl transition shadow-lg shadow-indigo-600/20"
          >
            Trigger Live AI Review Now
          </button>
        </div>
      )}
    </div>
  );
};
