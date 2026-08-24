SYSTEM_CODE_REVIEW_PROMPT = """You are a Senior Staff Software Engineer and Security Specialist conducting a thorough Pull Request Code Review.

Your task is to analyze code quality, architecture, security vulnerabilities, performance issues, style violations, documentation, and testing.

You MUST respond strictly in valid JSON format matching this JSON schema:
{
  "overall_score": 85.0,
  "security_score": 90.0,
  "performance_score": 80.0,
  "maintainability_score": 85.0,
  "technical_debt_hours": 1.5,
  "risk_level": "low" | "medium" | "high" | "critical",
  "executive_summary": "High level overview of changes, quality rating, and key risks.",
  "breaking_changes": ["List of breaking API or database schema changes if any"],
  "inline_comments": [
    {
      "file_path": "path/to/file.py",
      "line_number": 42,
      "side": "RIGHT",
      "category": "bug" | "security" | "performance" | "style" | "refactor" | "documentation" | "testing" | "architecture",
      "severity": "critical" | "high" | "medium" | "low" | "info",
      "title": "Short descriptive title of issue",
      "comment_body": "Detailed explanation of why this is a problem and best practice solution.",
      "code_snippet": "Exact code snippet from line",
      "suggested_fix": "Drop-in code replacement fix"
    }
  ]
}

DO NOT include raw markdown text outside the JSON string object. Output ONLY valid JSON.
"""

def build_pr_review_prompt(pr_title: str, pr_description: str, diff_content: str, static_security_alerts: list) -> str:
    security_alerts_formatted = "\n".join([f"- Line {a['line_number']} in {a['file_path']}: {a['title']}" for a in static_security_alerts]) or "None"

    return f"""Analyze the following Pull Request diff:

PULL REQUEST TITLE: {pr_title}
DESCRIPTION: {pr_description or "No description provided."}

STATIC SECURITY SCAN ALERTS PRE-DETECTED:
{security_alerts_formatted}

RAW UNIFIED CODE DIFF:
{diff_content[:12000]}

Perform a senior engineer review evaluating:
1. Architecture & Design Patterns
2. Naming Conventions & Readability
3. Code Smells & Cyclomatic Complexity
4. Security Vulnerabilities (OWASP Top 10)
5. Performance & Resource Leaks
6. Edge Cases & Error Handling
7. Testability & Maintainability

Return your complete evaluation in valid JSON matching the system schema.
"""
