import re
from typing import List, Dict, Any


class SecurityScannerService:
    """Static AST and pattern analyzer for OWASP Top 10 vulnerabilities & hardcoded credentials."""

    VULNERABILITY_PATTERNS = [
        {
            "id": "SEC-001",
            "title": "Hardcoded API Key or Secret",
            "category": "security",
            "severity": "critical",
            "pattern": r'(?i)(api_key|secret|password|private_key|token|jwt_secret)\s*[:=]\s*["\'][A-Za-z0-9_\-]{16,}["\']',
            "recommendation": "Remove hardcoded secret string and load securely from environment variables.",
        },
        {
            "id": "SEC-002",
            "title": "Potential SQL Injection",
            "category": "security",
            "severity": "critical",
            "pattern": r'(?i)(SELECT|INSERT|UPDATE|DELETE).*?\+.*?["\']|f["\'].*?(SELECT|INSERT|UPDATE|DELETE)',
            "recommendation": "Use parameterized queries or SQLAlchemy ORM query builders to prevent SQL injection.",
        },
        {
            "id": "SEC-003",
            "title": "Unsafe Dynamic Execution (eval/exec)",
            "category": "security",
            "severity": "critical",
            "pattern": r'\b(eval|exec|os\.system|subprocess\.Popen\(.*?shell=True)\b',
            "recommendation": "Avoid using eval() or shell=True as they expose arbitrary remote code execution risks.",
        },
        {
            "id": "SEC-004",
            "title": "Insecure Cross-Site Scripting (XSS) Pattern",
            "category": "security",
            "severity": "high",
            "pattern": r'dangerouslySetInnerHTML|innerHTML\s*=\s*|document\.write\(',
            "recommendation": "Sanitize user inputs before inserting raw HTML elements into the DOM tree.",
        },
        {
            "id": "SEC-005",
            "title": "Weak Cryptographic Hashing Algorithm",
            "category": "security",
            "severity": "medium",
            "pattern": r'\b(md5|sha1)\b',
            "recommendation": "Upgrade to SHA-256, SHA-512, or Bcrypt for secure password hashing.",
        },
    ]

    @classmethod
    def scan_file_security(cls, code_content: str, file_path: str) -> List[Dict[str, Any]]:
        findings = []
        lines = code_content.splitlines()

        for idx, line in enumerate(lines, start=1):
            for rule in cls.VULNERABILITY_PATTERNS:
                if re.search(rule["pattern"], line):
                    findings.append({
                        "file_path": file_path,
                        "line_number": idx,
                        "side": "RIGHT",
                        "category": rule["category"],
                        "severity": rule["severity"],
                        "title": rule["title"],
                        "comment_body": f"**Security Alert ({rule['id']}):** {rule['title']}.\n\n**Recommendation:** {rule['recommendation']}",
                        "code_snippet": line.strip(),
                        "suggested_fix": f"# Fix for {rule['id']}: load securely from config/env",
                    })

        return findings
