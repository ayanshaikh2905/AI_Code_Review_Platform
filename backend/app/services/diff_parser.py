"""Unified-diff parser.

Turns the raw `git diff` text returned by GitHub into per-file structures with accurate
old/new line numbers, which we need to (a) scan only *added* code and (b) anchor inline review
comments to lines GitHub will actually accept.
"""

import re
from dataclasses import dataclass, field
from typing import Literal

LineKind = Literal["add", "del", "context"]

_HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass(slots=True)
class DiffLine:
    kind: LineKind
    content: str
    old_lineno: int | None
    new_lineno: int | None


@dataclass(slots=True)
class DiffFile:
    old_path: str | None
    new_path: str | None
    is_binary: bool = False
    lines: list[DiffLine] = field(default_factory=list)

    @property
    def path(self) -> str:
        return self.new_path or self.old_path or "unknown"

    @property
    def is_deleted(self) -> bool:
        return self.new_path is None

    @property
    def additions(self) -> int:
        return sum(1 for line in self.lines if line.kind == "add")

    @property
    def deletions(self) -> int:
        return sum(1 for line in self.lines if line.kind == "del")

    def added_lines(self) -> list[DiffLine]:
        return [line for line in self.lines if line.kind == "add"]

    def commentable_new_lines(self) -> set[int]:
        """Line numbers on the RIGHT side that GitHub accepts for inline review comments."""
        return {line.new_lineno for line in self.lines if line.kind != "del" and line.new_lineno is not None}


def _strip_prefix(path: str) -> str | None:
    path = path.strip()
    if path == "/dev/null":
        return None
    if path.startswith(("a/", "b/")):
        return path[2:]
    return path


def parse_unified_diff(diff_text: str) -> list[DiffFile]:
    files: list[DiffFile] = []
    current: DiffFile | None = None
    old_no = new_no = 0
    in_hunk = False

    for raw in diff_text.splitlines():
        if raw.startswith("diff --git "):
            parts = raw[len("diff --git ") :].split(" b/", 1)
            old_path = _strip_prefix(parts[0])
            new_path = parts[1] if len(parts) == 2 else old_path
            current = DiffFile(old_path=old_path, new_path=new_path)
            files.append(current)
            in_hunk = False
            continue

        if current is None:
            continue

        # File headers only appear before the first hunk; inside a hunk a removed line such as
        # "-- sql comment" renders as "--- sql comment" and must not be treated as a header.
        if not in_hunk:
            if raw.startswith("--- "):
                current.old_path = _strip_prefix(raw[4:])
                continue
            if raw.startswith("+++ "):
                current.new_path = _strip_prefix(raw[4:])
                continue
            if raw.startswith("Binary files") or raw.startswith("GIT binary patch"):
                current.is_binary = True
                continue

        match = _HUNK_HEADER.match(raw)
        if match:
            old_no = int(match.group(1))
            new_no = int(match.group(3))
            in_hunk = True
            continue

        if not in_hunk:
            continue

        if raw.startswith("+"):
            current.lines.append(DiffLine("add", raw[1:], None, new_no))
            new_no += 1
        elif raw.startswith("-"):
            current.lines.append(DiffLine("del", raw[1:], old_no, None))
            old_no += 1
        elif raw.startswith(" ") or raw == "":
            current.lines.append(DiffLine("context", raw[1:], old_no, new_no))
            old_no += 1
            new_no += 1
        # "\ No newline at end of file" and other markers are ignored.

    return files


def render_diff_for_prompt(files: list[DiffFile], max_chars: int) -> tuple[str, bool]:
    """Render parsed files back to a compact, line-numbered form for the LLM.

    Added lines carry their new line number so the model can cite real locations.
    Returns (text, truncated).
    """
    chunks: list[str] = []
    total = 0
    truncated = False
    for f in files:
        if f.is_binary or f.is_deleted:
            continue
        body = [f"### File: {f.path}"]
        for line in f.lines:
            if line.kind == "add":
                body.append(f"+{line.new_lineno:>5} | {line.content}")
            elif line.kind == "context":
                body.append(f" {line.new_lineno:>5} | {line.content}")
            else:
                body.append(f"-      | {line.content}")
        block = "\n".join(body) + "\n"
        if total + len(block) > max_chars:
            truncated = True
            remaining = max_chars - total
            if remaining > 200:
                chunks.append(block[:remaining] + "\n... [truncated]\n")
            break
        chunks.append(block)
        total += len(block)
    return "\n".join(chunks), truncated
