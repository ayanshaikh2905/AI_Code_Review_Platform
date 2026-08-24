import pytest
from app.services.security_service import SecurityScannerService


def test_scan_hardcoded_secrets():
    code_with_secret = 'API_KEY = "dummy_secret_key_1234567890abcdef"'
    findings = SecurityScannerService.scan_file_security(code_with_secret, "config.py")

    assert len(findings) >= 1
    assert findings[0]["severity"] == "critical"
    assert "Hardcoded" in findings[0]["title"]


def test_scan_sql_injection():
    code_with_sqli = 'query = "SELECT * FROM users WHERE name = \'" + user_input + "\'"'
    findings = SecurityScannerService.scan_file_security(code_with_sqli, "db.py")

    assert len(findings) >= 1
    assert findings[0]["severity"] == "critical"
    assert "SQL Injection" in findings[0]["title"]


def test_clean_code_security():
    clean_code = "def safe_func(x: int):\n    return x * 2"
    findings = SecurityScannerService.scan_file_security(clean_code, "safe.py")

    assert len(findings) == 0
