import json
import re
from typing import Any

_FENCE = re.compile(r"^```(?:json|JSON)?\s*\n?(.*?)\n?```$", re.DOTALL)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Best-effort extraction of a JSON object from an LLM response.

    Handles bare JSON, ```json fenced blocks, and objects surrounded by prose. Returns None
    if no valid JSON object can be recovered; callers must treat that as a failure rather than
    inventing values.
    """
    if not text:
        return None
    candidate = text.strip()

    fenced = _FENCE.match(candidate)
    if fenced:
        candidate = fenced.group(1).strip()

    for attempt in (candidate, _outermost_braces(candidate)):
        if not attempt:
            continue
        try:
            parsed = json.loads(attempt)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _outermost_braces(text: str) -> str | None:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    return text[start : end + 1]
