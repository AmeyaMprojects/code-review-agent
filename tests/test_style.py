from review_agent.state import FileChange
from review_agent.tools.style import check_files


def test_flags_unused_import_in_python():
    code = "import os\n\ndef f():\n    return 1\n"
    files = [FileChange(filename="x.py", language="python", content=code)]
    findings = check_files(files)
    assert any(f["rule_id"] == "F401" for f in findings)


def test_generic_heuristics_flag_long_line():
    long_line = "x" * 150
    files = [FileChange(filename="x.go", language="go", content=long_line)]
    findings = check_files(files)
    assert any(f["rule_id"] == "line-too-long" for f in findings)


def test_generic_heuristics_flag_trailing_whitespace():
    files = [FileChange(filename="x.go", language="go", content="foo()   \n")]
    findings = check_files(files)
    assert any(f["rule_id"] == "trailing-whitespace" for f in findings)
