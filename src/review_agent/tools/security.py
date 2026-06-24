"""
Node 1 — Security scanner.

Runs Semgrep against our custom OWASP-mapped rule set (rules/owasp_rules.yaml).
We use a local, offline rule file rather than Semgrep's online registry so
this works in CI / sandboxed environments with no extra network calls.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from typing import List

from review_agent.state import FileChange, Finding

_SEVERITY_MAP = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}

_FILENAME_FALLBACK_EXT = {
    "python": ".py",
    "javascript": ".js",
    "typescript": ".ts",
    "generic": ".txt",
}


def _rules_path() -> str:
    # this file:        <root>/src/review_agent/tools/security.py
    # walk up 4 levels: tools -> review_agent -> src -> <root>
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return os.path.join(here, "rules", "owasp_rules.yaml")


def scan_files(files: List[FileChange], rules_path: str | None = None) -> List[Finding]:
    rules_path = rules_path or _rules_path()
    findings: List[Finding] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        path_map = {}
        for i, f in enumerate(files):
            ext = _FILENAME_FALLBACK_EXT.get(f["language"], os.path.splitext(f["filename"])[1] or ".txt")
            safe_name = f"file_{i}{ext}"
            full_path = os.path.join(tmpdir, safe_name)
            with open(full_path, "w") as fh:
                fh.write(f["content"])
            path_map[full_path] = f["filename"]

        try:
            result = subprocess.run(
                [
                    "semgrep",
                    "--config", rules_path,
                    "--json",
                    "--quiet",
                    "--no-git-ignore",
                    tmpdir,
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except FileNotFoundError:
            raise RuntimeError(
                "semgrep is not installed. Run: pip install semgrep"
            )

        if result.stdout:
            try:
                data = json.loads(result.stdout)
            except json.JSONDecodeError:
                data = {"results": []}

            for r in data.get("results", []):
                full_path = r.get("path", "")
                original_name = path_map.get(full_path, os.path.basename(full_path))
                severity = _SEVERITY_MAP.get(r.get("extra", {}).get("severity", "INFO"), "low")
                metadata = r.get("extra", {}).get("metadata", {})
                findings.append(
                    Finding(
                        severity=severity,
                        category="security",
                        file=original_name,
                        line=r.get("start", {}).get("line"),
                        rule_id=r.get("check_id", "unknown-rule"),
                        message=r.get("extra", {}).get("message", "").strip(),
                        owasp=metadata.get("owasp"),
                    )
                )

    return findings
