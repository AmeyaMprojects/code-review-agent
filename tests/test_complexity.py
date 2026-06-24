from review_agent.state import FileChange
from review_agent.tools.complexity import analyze_files


def test_flags_function_above_threshold():
    code = """
def f(a, b, c, d, e, f, g, h):
    if a:
        if b:
            if c:
                if d:
                    if e:
                        if f:
                            if g:
                                if h:
                                    return 1
    return 0
"""
    files = [FileChange(filename="x.py", language="python", content=code)]
    findings = analyze_files(files, threshold=5)
    assert len(findings) == 1
    assert findings[0]["rule_id"] == "cyclomatic-complexity"


def test_simple_function_not_flagged():
    code = "def add(a, b):\n    return a + b\n"
    files = [FileChange(filename="x.py", language="python", content=code)]
    findings = analyze_files(files, threshold=10)
    assert findings == []


def test_generic_language_skipped_gracefully():
    files = [FileChange(filename="x.txt", language="generic", content="hello world")]
    findings = analyze_files(files, threshold=10)
    assert findings == []
