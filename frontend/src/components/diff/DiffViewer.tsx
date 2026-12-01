import { Fragment, useMemo, useState } from 'react';
import { ChevronDown, ChevronRight, FileCode2, MessageSquareWarning } from 'lucide-react';
import { parseUnifiedDiff, type DiffFile, type DiffLine } from '../../lib/diff';
import { cn } from '../../lib/utils';
import type { ReviewComment } from '../../services/types';
import { CommentCard } from '../review/CommentCard';

interface DiffViewerProps {
  diff: string;
  comments?: ReviewComment[];
}

const MAX_LINES_EXPANDED = 400;

export function DiffViewer({ diff, comments = [] }: DiffViewerProps) {
  const files = useMemo(() => parseUnifiedDiff(diff), [diff]);

  // file path -> new line number -> comments
  const commentIndex = useMemo(() => {
    const index = new Map<string, Map<number, ReviewComment[]>>();
    for (const c of comments) {
      if (!c.line_number) continue;
      const byLine = index.get(c.file_path) ?? new Map<number, ReviewComment[]>();
      byLine.set(c.line_number, [...(byLine.get(c.line_number) ?? []), c]);
      index.set(c.file_path, byLine);
    }
    return index;
  }, [comments]);

  if (files.length === 0) {
    return <p className="px-5 py-10 text-center text-sm text-muted">This pull request has no textual changes.</p>;
  }

  return (
    <div className="space-y-3">
      {files.map((file) => (
        <DiffFileView key={file.path} file={file} comments={commentIndex.get(file.path)} />
      ))}
    </div>
  );
}

function DiffFileView({ file, comments }: { file: DiffFile; comments?: Map<number, ReviewComment[]> }) {
  const commentCount = comments ? [...comments.values()].reduce((n, list) => n + list.length, 0) : 0;
  const [open, setOpen] = useState(file.lines.length <= MAX_LINES_EXPANDED || commentCount > 0);

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-background">
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center gap-2 border-b border-border bg-surface px-3 py-2 text-left hover:bg-surface-raised"
        aria-expanded={open}
      >
        {open ? <ChevronDown className="h-4 w-4 text-muted" /> : <ChevronRight className="h-4 w-4 text-muted" />}
        <FileCode2 className="h-4 w-4 shrink-0 text-muted" />
        <span className="min-w-0 flex-1 truncate font-mono text-xs text-foreground">{file.path}</span>
        {commentCount > 0 && (
          <span className="flex items-center gap-1 text-xs text-amber-300">
            <MessageSquareWarning className="h-3.5 w-3.5" />
            {commentCount}
          </span>
        )}
        <span className="font-mono text-xs text-emerald-400">+{file.additions}</span>
        <span className="font-mono text-xs text-rose-400">−{file.deletions}</span>
      </button>

      {open &&
        (file.isBinary ? (
          <p className="px-4 py-3 text-xs text-muted">Binary file not shown.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse font-mono text-xs leading-5">
              <tbody>
                {file.lines.map((line, i) => (
                  <Fragment key={i}>
                    <DiffRow line={line} />
                    {line.newNo !== null && line.kind !== 'del' && comments?.get(line.newNo) && (
                      <tr>
                        <td colSpan={3} className="border-y border-border bg-surface/60 px-3 py-3">
                          <div className="space-y-2 font-sans">
                            {comments.get(line.newNo)!.map((c) => (
                              <CommentCard key={c.id} comment={c} compact />
                            ))}
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        ))}
    </div>
  );
}

function DiffRow({ line }: { line: DiffLine }) {
  if (line.kind === 'hunk') {
    return (
      <tr className="bg-primary/5">
        <td colSpan={3} className="select-none px-3 py-1 text-indigo-300/80">
          {line.content}
        </td>
      </tr>
    );
  }
  const styles = {
    add: 'bg-emerald-500/10',
    del: 'bg-rose-500/10',
    context: '',
  }[line.kind];
  const marker = { add: '+', del: '−', context: ' ' }[line.kind];

  return (
    <tr className={styles}>
      <td className="w-12 select-none border-r border-border/60 px-2 text-right text-slate-600">{line.oldNo ?? ''}</td>
      <td className="w-12 select-none border-r border-border/60 px-2 text-right text-slate-600">{line.newNo ?? ''}</td>
      <td className={cn('whitespace-pre px-3', line.kind === 'add' ? 'text-emerald-200' : line.kind === 'del' ? 'text-rose-200' : 'text-slate-300')}>
        <span className="mr-2 select-none text-slate-500">{marker}</span>
        {line.content}
      </td>
    </tr>
  );
}
