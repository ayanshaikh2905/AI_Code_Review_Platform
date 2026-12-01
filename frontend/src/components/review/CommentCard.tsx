import { Github } from 'lucide-react';
import { cn } from '../../lib/utils';
import type { ReviewComment } from '../../services/types';
import { Badge } from '../ui/primitives';
import { CategoryBadge, SeverityBadge } from './badges';

export function CommentCard({ comment, compact = false }: { comment: ReviewComment; compact?: boolean }) {
  return (
    <article className={cn('rounded-lg border border-border bg-surface p-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-lg hover:shadow-indigo-950/40', compact && 'max-w-3xl')}>
      <header className="flex flex-wrap items-center gap-2">
        <SeverityBadge severity={comment.severity} />
        <CategoryBadge category={comment.category} />
        <h4 className="min-w-0 flex-1 text-sm font-medium text-foreground">{comment.title}</h4>
        {comment.is_posted_to_github && (
          <Badge tone="neutral">
            <Github className="h-3 w-3" /> Posted
          </Badge>
        )}
      </header>
      {!compact && (
        <p className="mt-1 font-mono text-[11px] text-muted">
          {comment.file_path}
          {comment.line_number ? `:${comment.line_number}` : ''}
        </p>
      )}
      <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-300">{comment.comment_body.replace(/\*\*/g, '')}</p>
      {comment.suggested_fix && (
        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <div className="border-b border-border bg-surface-raised px-3 py-1 text-[11px] font-medium text-muted">Suggested change</div>
          <pre className="overflow-x-auto bg-background px-3 py-2 font-mono text-xs text-emerald-200">{comment.suggested_fix}</pre>
        </div>
      )}
    </article>
  );
}
