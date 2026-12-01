import re
from typing import Any


class ASTParserService:
    """AST parser & code analyzer for multi-language semantic chunking & complexity metrics."""

    @staticmethod
    def calculate_code_metrics(code: str, file_path: str) -> dict[str, Any]:
        lines = code.splitlines()
        loc = len(lines)
        comment_lines = 0
        blank_lines = 0

        # Pattern matches for comments
        for line in lines:
            stripped = line.strip()
            if not stripped:
                blank_lines += 1
            elif stripped.startswith(("#", "//", "/*", "*", "'''", '"""')):
                comment_lines += 1

        effective_loc = max(1, loc - comment_lines - blank_lines)

        # Estimate Cyclomatic Complexity based on control flow branching keywords
        decision_points = len(
            re.findall(r"\b(if|elif|else|while|for|switch|case|catch|try|except|&&|\|\||and|or)\b", code)
        )
        cyclomatic_complexity = round(1.0 + decision_points * 0.5, 2)

        # Estimate Maintainability Index (0 to 100 scale based on Halstead Volume proxy)
        maintainability_index = max(
            0.0, min(100.0, round(171.0 - 5.2 * (effective_loc**0.3) - 0.23 * cyclomatic_complexity, 2))
        )

        return {
            "file_path": file_path,
            "lines_of_code": loc,
            "comment_lines": comment_lines,
            "blank_lines": blank_lines,
            "cyclomatic_complexity": cyclomatic_complexity,
            "maintainability_index": maintainability_index,
        }

    @staticmethod
    def chunk_code_semantically(code: str, file_path: str, max_chunk_lines: int = 40) -> list[dict[str, Any]]:
        """Chunk code into semantic units (functions/classes/blocks) with line range boundaries."""
        lines = code.splitlines()
        chunks = []

        # Regex to detect top-level function/class definitions
        def_pattern = re.compile(
            r"^\s*(def|class|function|async def|const|type|struct|interface|pub fn|func)\s+([A-Za-z0-9_]+)"
        )

        current_chunk_lines = []
        start_line = 1
        current_symbol_name = "module"
        current_symbol_type = "module"

        for idx, line in enumerate(lines, start=1):
            match = def_pattern.match(line)
            if match and current_chunk_lines and len(current_chunk_lines) >= 10:
                # Flush previous chunk
                chunks.append(
                    {
                        "file_path": file_path,
                        "chunk_index": len(chunks),
                        "start_line": start_line,
                        "end_line": idx - 1,
                        "chunk_content": "\n".join(current_chunk_lines),
                        "symbol_name": current_symbol_name,
                        "symbol_type": current_symbol_type,
                    }
                )
                current_chunk_lines = []
                start_line = idx
                current_symbol_type = match.group(1)
                current_symbol_name = match.group(2)

            current_chunk_lines.append(line)

            if len(current_chunk_lines) >= max_chunk_lines:
                chunks.append(
                    {
                        "file_path": file_path,
                        "chunk_index": len(chunks),
                        "start_line": start_line,
                        "end_line": idx,
                        "chunk_content": "\n".join(current_chunk_lines),
                        "symbol_name": current_symbol_name,
                        "symbol_type": current_symbol_type,
                    }
                )
                current_chunk_lines = []
                start_line = idx + 1

        if current_chunk_lines:
            chunks.append(
                {
                    "file_path": file_path,
                    "chunk_index": len(chunks),
                    "start_line": start_line,
                    "end_line": len(lines),
                    "chunk_content": "\n".join(current_chunk_lines),
                    "symbol_name": current_symbol_name,
                    "symbol_type": current_symbol_type,
                }
            )

        return chunks
