"""
Node 2 — Complexity analyzer.

Uses `lizard`, a multi-language cyclomatic-complexity analyzer (supports
Python, JS/TS, Java, C/C++, Go, and more from a single API), so this node
works regardless of which language the PR touches.
"""
from __future__ import annotations

from typing import List

import lizard

from review_agent.state import FileChange, Finding


def _severity_for_ccn(ccn: int, threshold: int) -> str:
    if ccn >= threshold * 2:
        return "high"
    if ccn >= threshold:
        return "medium"
    return "low"


def analyze_files(files: List[FileChange], threshold: int = 10) -> List[Finding]:
    findings: List[Finding] = []

    for f in files:
        if f["language"] == "generic":
            # lizard needs a recognizable extension to pick the right parser
            continue

        ext_map = {
            "python": ".py", "javascript": ".js", "typescript": ".ts",
            "java": ".java", "go": ".go", "ruby": ".rb", "php": ".php",
            "c": ".c", "cpp": ".cpp", "csharp": ".cs",
        }
        fake_name = "tmp" + ext_map.get(f["language"], ".py")

        analysis = lizard.analyze_file.analyze_source_code(fake_name, f["content"])

        for func in analysis.function_list:
            if func.cyclomatic_complexity > threshold:
                findings.append(
                    Finding(
                        severity=_severity_for_ccn(func.cyclomatic_complexity, threshold),
                        category="complexity",
                        file=f["filename"],
                        line=func.start_line,
                        rule_id="cyclomatic-complexity",
                        message=(
                            f"Function `{func.name}` has cyclomatic complexity "
                            f"{func.cyclomatic_complexity} (threshold: {threshold}). "
                            f"Consider splitting it into smaller functions."
                        ),
                        owasp=None,
                    )
                )

    return findings
