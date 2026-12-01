import pytest

from app.services.diff_parser import parse_unified_diff
from app.services.security_service import SecurityScannerService


def _rule_ids(code: str) -> set[str]:
    return {f["rule_id"] for f in SecurityScannerService.scan_file_security(code, "x.py")}


@pytest.mark.parametrize(
    ("code", "rule"),
    [
        ('API_KEY = "dummy_secret_key_1234567890abcdef"', "SEC-001"),
        ('query = "SELECT * FROM users WHERE name = \'" + user_input + "\'"', "SEC-002"),
        ('cursor.execute(f"SELECT * FROM t WHERE id = {user_id}")', "SEC-002"),
        ("result = eval(user_data)", "SEC-003"),
        ("subprocess.run(cmd, shell=True)", "SEC-003"),
        ("el.innerHTML = userHtml", "SEC-004"),
        ("digest = hashlib.md5(data).hexdigest()", "SEC-005"),
        ("requests.get(url, verify=False)", "SEC-006"),
        ("obj = pickle.loads(blob)", "SEC-007"),
    ],
)
def test_detects_vulnerabilities(code, rule):
    assert rule in _rule_ids(code)


@pytest.mark.parametrize(
    "code",
    [
        "def safe_func(x: int):\n    return x * 2",
        "evaluation = evaluate(model)",
        'cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))',
        "password = os.environ['DB_PASSWORD']",
    ],
)
def test_no_false_positives_on_safe_code(code):
    assert _rule_ids(code) == set()


def test_findings_never_include_a_fake_suggested_fix():
    findings = SecurityScannerService.scan_file_security("eval(x)", "a.py")
    assert findings and findings[0]["suggested_fix"] is None


def test_scan_diff_only_inspects_added_lines():
    diff = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,2 +1,2 @@
-result = eval(old_input)
+result = ast.literal_eval(new_input)
 eval_count = 0
"""
    findings = SecurityScannerService.scan_diff(parse_unified_diff(diff))
    assert findings == []

    diff_added = diff.replace("+result = ast.literal_eval(new_input)", "+os.system(cmd)")
    findings = SecurityScannerService.scan_diff(parse_unified_diff(diff_added))
    assert [(f["file_path"], f["line_number"], f["rule_id"]) for f in findings] == [("a.py", 1, "SEC-003")]
