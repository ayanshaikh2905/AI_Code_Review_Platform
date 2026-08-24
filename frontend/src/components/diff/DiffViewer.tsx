import React, { useState } from 'react';
import ReactDiffViewer, { DiffMethod } from 'react-diff-viewer-continued';
import { AlertTriangle, CheckCircle2, ShieldAlert, Sparkles, Code2 } from 'lucide-react';
import { ReviewComment } from '../../services/reviewService';

interface DiffViewerProps {
  oldValue: string;
  newValue: string;
  comments?: ReviewComment[];
  splitView?: boolean;
}

export const DiffViewer: React.FC<DiffViewerProps> = ({
  oldValue,
  newValue,
  comments = [],
  splitView = false,
}) => {
  const [isSplit, setIsSplit] = useState(splitView);

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'bg-rose-500/20 text-rose-400 border-rose-500/40';
      case 'high':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40';
      case 'medium':
        return 'bg-yellow-500/20 text-yellow-400 border-yellow-500/40';
      default:
        return 'bg-indigo-500/20 text-indigo-400 border-indigo-500/40';
    }
  };

  return (
    <div className="space-y-4">
      {/* Diff Toolbar */}
      <div className="flex items-center justify-between bg-slate-900/90 border border-slate-800 p-3 rounded-xl">
        <div className="flex items-center space-x-2">
          <Code2 className="h-4 w-4 text-indigo-400" />
          <span className="text-xs font-semibold text-slate-200">PR File Changes & Inline AI Comments</span>
        </div>
        <button
          onClick={() => setIsSplit(!isSplit)}
          className="text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition"
        >
          {isSplit ? 'Unified View' : 'Side-by-Side View'}
        </button>
      </div>

      {/* Code Diff Display */}
      <div className="rounded-xl overflow-hidden border border-slate-800 font-mono text-xs shadow-xl">
        <ReactDiffViewer
          oldValue={oldValue}
          newValue={newValue}
          splitView={isSplit}
          useDarkTheme={true}
          compareMethod={DiffMethod.WORDS}
          styles={{
            variables: {
              dark: {
                diffViewerBackground: '#0b0f19',
                diffViewerColor: '#cbd5e1',
                addedBackground: '#064e3b33',
                addedColor: '#34d399',
                removedBackground: '#88133733',
                removedColor: '#f87171',
                wordAddedBackground: '#065f46',
                wordRemovedBackground: '#9f1239',
                lineNumberColor: '#475569',
              },
            },
          }}
        />
      </div>

      {/* Inline AI Review Annotations */}
      {comments.length > 0 && (
        <div className="space-y-3 pt-2">
          <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">AI Review Suggestions ({comments.length})</h4>
          {comments.map((comment) => (
            <div key={comment.id} className="glass-card p-4 rounded-xl space-y-2 border border-slate-800">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full border ${getSeverityBadge(comment.severity)}`}>
                    {comment.severity}
                  </span>
                  <span className="text-xs font-semibold text-slate-200">{comment.title}</span>
                </div>
                <span className="text-[11px] text-slate-400 font-mono">{comment.file_path}:{comment.line_number}</span>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed">{comment.comment_body}</p>

              {comment.suggested_fix && (
                <div className="mt-2 bg-slate-950 p-3 rounded-lg border border-slate-800 font-mono text-[11px] text-emerald-400 space-y-1">
                  <div className="text-[10px] text-slate-500 font-semibold uppercase">Suggested Fix:</div>
                  <pre className="overflow-x-auto">{comment.suggested_fix}</pre>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
