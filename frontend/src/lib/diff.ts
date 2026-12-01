// Minimal unified-diff parser (mirrors backend/app/services/diff_parser.py).

export type DiffLineKind = 'add' | 'del' | 'context' | 'hunk';

export interface DiffLine {
  kind: DiffLineKind;
  content: string;
  oldNo: number | null;
  newNo: number | null;
}

export interface DiffFile {
  oldPath: string | null;
  newPath: string | null;
  path: string;
  isBinary: boolean;
  additions: number;
  deletions: number;
  lines: DiffLine[];
}

const HUNK = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$/;

function stripPrefix(path: string): string | null {
  const p = path.trim();
  if (p === '/dev/null') return null;
  return p.startsWith('a/') || p.startsWith('b/') ? p.slice(2) : p;
}

export function parseUnifiedDiff(text: string): DiffFile[] {
  const files: DiffFile[] = [];
  let current: DiffFile | null = null;
  let oldNo = 0;
  let newNo = 0;
  let inHunk = false;

  for (const raw of text.split('\n')) {
    if (raw.startsWith('diff --git ')) {
      const [a, b] = raw.slice('diff --git '.length).split(' b/');
      const oldPath = stripPrefix(a);
      const newPath = b ?? oldPath;
      current = { oldPath, newPath, path: newPath ?? oldPath ?? 'unknown', isBinary: false, additions: 0, deletions: 0, lines: [] };
      files.push(current);
      inHunk = false;
      continue;
    }
    if (!current) continue;

    if (!inHunk) {
      if (raw.startsWith('--- ')) {
        current.oldPath = stripPrefix(raw.slice(4));
        continue;
      }
      if (raw.startsWith('+++ ')) {
        current.newPath = stripPrefix(raw.slice(4));
        current.path = current.newPath ?? current.oldPath ?? current.path;
        continue;
      }
      if (raw.startsWith('Binary files') || raw.startsWith('GIT binary patch')) {
        current.isBinary = true;
        continue;
      }
    }

    const hunk = HUNK.exec(raw);
    if (hunk) {
      oldNo = Number(hunk[1]);
      newNo = Number(hunk[2]);
      inHunk = true;
      current.lines.push({ kind: 'hunk', content: raw, oldNo: null, newNo: null });
      continue;
    }
    if (!inHunk) continue;

    if (raw.startsWith('+')) {
      current.lines.push({ kind: 'add', content: raw.slice(1), oldNo: null, newNo: newNo++ });
      current.additions++;
    } else if (raw.startsWith('-')) {
      current.lines.push({ kind: 'del', content: raw.slice(1), oldNo: oldNo++, newNo: null });
      current.deletions++;
    } else if (raw.startsWith(' ')) {
      current.lines.push({ kind: 'context', content: raw.slice(1), oldNo: oldNo++, newNo: newNo++ });
    }
  }
  return files;
}
