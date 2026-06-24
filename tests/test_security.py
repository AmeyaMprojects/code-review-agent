from review_agent.state import FileChange
from review_agent.tools.security import scan_files


def _python_file(content: str) -> list[FileChange]:
    return [FileChange(filename="snippet.py", language="python", content=content)]


def _js_file(content: str) -> list[FileChange]:
    return [FileChange(filename="snippet.js", language="javascript", content=content)]


def test_detects_hardcoded_secret():
    findings = scan_files(_python_file('API_KEY = "sk-test-AAAABBBBCCCCDDDD1234567890"\n'))
    assert any(f["rule_id"] == "rules.generic-hardcoded-secret" for f in findings)


def test_detects_sql_injection_via_variable():
    code = (
        "def get_user(cursor, username):\n"
        "    query = f\"SELECT * FROM users WHERE username = '{username}'\"\n"
        "    cursor.execute(query)\n"
    )
    findings = scan_files(_python_file(code))
    assert any(f["rule_id"] == "rules.python-sql-injection-string-build" for f in findings)


def test_detects_shell_injection():
    findings = scan_files(_python_file("import os\nos.system('rm -rf ' + target)\n"))
    assert any(f["rule_id"] == "rules.python-shell-injection" for f in findings)


def test_detects_weak_hash():
    findings = scan_files(_python_file("import hashlib\nhashlib.md5(pw.encode()).hexdigest()\n"))
    assert any(f["rule_id"] == "rules.python-weak-hash-for-security" for f in findings)


def test_clean_python_file_has_no_findings():
    findings = scan_files(_python_file("def add(a, b):\n    return a + b\n"))
    assert findings == []


def test_detects_js_command_injection():
    code = (
        "const { exec } = require('child_process');\n"
        "exec('generate-report ' + userInput, (e, out) => console.log(out));\n"
    )
    findings = scan_files(_js_file(code))
    assert any(f["rule_id"] == "rules.js-child-process-exec" for f in findings)


def test_detects_js_sql_injection_via_variable():
    code = (
        "function getUser(db, id) {\n"
        "    const query = \"SELECT * FROM users WHERE id = \" + id;\n"
        "    db.query(query, (e, res) => console.log(res));\n"
        "}\n"
    )
    findings = scan_files(_js_file(code))
    assert any(f["rule_id"] == "rules.js-sql-injection-concat" for f in findings)
