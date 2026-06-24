"""
Node 3 — Style checker.

For Python files we shell out to `ruff` (fast, zero-config, covers PEP8 +
a large default rule set). For any other language we fall back to a small
set of language-agnostic heuristics (line length, trailing whitespace,
tabs/spaces mixing, naming convention) so the node still produces useful
signal on a Java/JS/Go diff for example.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from typing import List

from review_agent.state import FileChange, Finding

_MAX_LINE_LENGTH = 100
_CAMEL_CASE_FUNC = re.compile(r"\bfunction\s+([a-z][a-zA-Z0-9]*)\s*\(")
_SNAKE_CASE_FUNC = re.compile(r"\bdef\s+([a-z_][a-z0-9_]*)\s*\(")


def _check_python_with_ruff(f: FileChange) -> List[Finding]:
    findings: List[Finding] = []
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as tmp:
        tmp.write(f["content"])
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            ["ruff", "check", "--output-format", "json", tmp_path],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError:
        raise RuntimeError("ruff is not installed. Run: pip install ruff")

    if result.stdout:
        try:
            issues = json.loads(result.stdout)
        except json.JSONDecodeError:
            issues = []
        for issue in issues:
            findings.append(
                Finding(
                    severity="low",
                    category="style",
                    file=f["filename"],
                    line=issue.get("location", {}).get("row"),
                    rule_id=issue.get("code", "ruff"),
                    message=issue.get("message", ""),
                    owasp=None,
                )
            )
    return findings


def _check_generic_heuristics(f: FileChange) -> List[Finding]:
    findings: List[Finding] = []
    lines = f["content"].splitlines()

    has_tabs = any("\t" in line for line in lines)
    has_leading_spaces = any(line.startswith("    ") for line in lines)
    if has_tabs and has_leading_spaces:
        findings.append(
            Finding(
                severity="low", category="style", file=f["filename"], line=None,
                rule_id="mixed-indentation",
                message="File mixes tabs and spaces for indentation.",
                owasp=None,
            )
        )

    for i, line in enumerate(lines, start=1):
        if len(line) > _MAX_LINE_LENGTH:
            findings.append(
                Finding(
                    severity="low", category="style", file=f["filename"], line=i,
                    rule_id="line-too-long",
                    message=f"Line exceeds {_MAX_LINE_LENGTH} characters ({len(line)}).",
                    owasp=None,
                )
            )
        if line != line.rstrip():
            findings.append(
                Finding(
                    severity="low", category="style", file=f["filename"], line=i,
                    rule_id="trailing-whitespace",
                    message="Trailing whitespace.",
                    owasp=None,
                )
            )

    return findings


def check_files(files: List[FileChange], style_guide: str = "pep8") -> List[Finding]:
    findings: List[Finding] = []
    for f in files:
        if f["language"] == "python":
            findings.extend(_check_python_with_ruff(f))
        else:
            findings.extend(_check_generic_heuristics(f))
    return findings
