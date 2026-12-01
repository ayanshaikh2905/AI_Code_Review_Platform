"""Lightweight static security scanner (regex rules, line-based).

This is a fast pre-filter whose findings are fed to the LLM as hints and stored as review
comments. It is intentionally conservative; it is not a replacement for a full SAST tool.
"""

import re
from dataclasses import dataclass
from typing import Any

from app.services.diff_parser import DiffFile


@dataclass(frozen=True, slots=True)
class SecurityRule:
    id: str
    title: str
    severity: str
    pattern: re.Pattern[str]
    recommendation: str
    category: str = "security"


RULES: tuple[SecurityRule, ...] = (
    SecurityRule(
        id="SEC-001",
        title="Hardcoded API Key or Secret",
        severity="critical",
        pattern=re.compile(
            r"(?i)(api[_-]?key|secret|password|passwd|private[_-]?key|access[_-]?token|auth[_-]?token|jwt[_-]?secret)"
            r"\w*\s*[:=]\s*[\"'][A-Za-z0-9_\-\/+=]{16,}[\"']"
        ),
        recommendation=(
            "Remove the hardcoded secret, rotate it, and load it from environment variables or a secrets manager."
        ),
    ),
    SecurityRule(
        id="SEC-002",
        title="Potential SQL Injection",
        severity="critical",
        pattern=re.compile(
            r"(?i)[\"']\s*(SELECT|INSERT|UPDATE|DELETE)\b[^\"']*[\"']\s*(\+|%)"
            r"|f[\"'][^\"']*\b(SELECT|INSERT|UPDATE|DELETE)\b[^\"']*\{"
            r"|\.format\(.*\b(SELECT|INSERT|UPDATE|DELETE)\b"
            r"|(SELECT|INSERT|UPDATE|DELETE)\b.*[\"']\s*\+\s*\w+"
        ),
        recommendation="Use parameterized queries or an ORM query builder instead of string interpolation.",
    ),
    SecurityRule(
        id="SEC-003",
        title="Unsafe Dynamic Code or Shell Execution",
        severity="critical",
        pattern=re.compile(r"\b(eval|exec)\s*\(|\bos\.system\s*\(|\bsubprocess\.\w+\(.*shell\s*=\s*True"),
        recommendation="Avoid eval/exec and shell=True; pass argument lists to subprocess and validate all inputs.",
    ),
    SecurityRule(
        id="SEC-004",
        title="Potential Cross-Site Scripting (XSS)",
        severity="high",
        pattern=re.compile(r"dangerouslySetInnerHTML|\.innerHTML\s*=|document\.write\s*\("),
        recommendation="Avoid injecting raw HTML; sanitize with a vetted library (e.g. DOMPurify) if unavoidable.",
    ),
    SecurityRule(
        id="SEC-005",
        title="Weak Cryptographic Hash Algorithm",
        severity="medium",
        pattern=re.compile(r"(?i)\b(hashlib\.)?(md5|sha1)\s*\(|createHash\(\s*[\"'](md5|sha1)[\"']"),
        recommendation="Use SHA-256+ for integrity checks and bcrypt/argon2 for password hashing.",
    ),
    SecurityRule(
        id="SEC-006",
        title="TLS Certificate Verification Disabled",
        severity="high",
        pattern=re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true"),
        recommendation="Keep certificate verification enabled; configure a trusted CA bundle instead.",
    ),
    SecurityRule(
        id="SEC-007",
        title="Unsafe Deserialization",
        severity="high",
        pattern=re.compile(r"\bpickle\.loads?\s*\(|\byaml\.load\s*\((?!.*Loader\s*=\s*yaml\.SafeLoader)"),
        recommendation="Never deserialize untrusted data with pickle; use yaml.safe_load or a schema-validated format.",
    ),
)


def _finding(rule: SecurityRule, file_path: str, line_number: int, line: str) -> dict[str, Any]:
    return {
        "file_path": file_path,
        "line_number": line_number,
        "side": "RIGHT",
        "category": rule.category,
        "severity": rule.severity,
        "title": rule.title,
        "rule_id": rule.id,
        "comment_body": f"**{rule.id}: {rule.title}**\n\n{rule.recommendation}",
        "code_snippet": line.strip()[:500],
        # Static rules can't produce a safe drop-in replacement, so never suggest one.
        "suggested_fix": None,
    }


class SecurityScannerService:
    @staticmethod
    def scan_file_security(code_content: str, file_path: str) -> list[dict[str, Any]]:
        """Scan full file content; every line is considered."""
        findings = []
        for idx, line in enumerate(code_content.splitlines(), start=1):
            for rule in RULES:
                if rule.pattern.search(line):
                    findings.append(_finding(rule, file_path, idx, line))
        return findings

    @staticmethod
    def scan_diff(files: list[DiffFile]) -> list[dict[str, Any]]:
        """Scan only lines *added* by a pull request, reporting real file paths and new line numbers."""
        findings = []
        for f in files:
            if f.is_binary or f.is_deleted:
                continue
            for line in f.added_lines():
                for rule in RULES:
                    if rule.pattern.search(line.content):
                        findings.append(_finding(rule, f.path, line.new_lineno or 1, line.content))
        return findings
