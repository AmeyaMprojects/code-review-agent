"""
Turns raw input (a GitHub PR-style unified diff, or a pasted code snippet)
into a list of FileChange objects that the analysis nodes can work with.
"""
from __future__ import annotations

import os
from typing import List

from unidiff import PatchSet

from review_agent.state import FileChange

EXTENSION_LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c",
    ".cpp": "cpp",
    ".cs": "csharp",
}


def guess_language(filename: str) -> str:
    _, ext = os.path.splitext(filename)
    return EXTENSION_LANGUAGE_MAP.get(ext.lower(), "generic")


def looks_like_diff(raw_input: str) -> bool:
    stripped = raw_input.strip()
    return stripped.startswith("diff --git") or "\n@@ " in stripped or stripped.startswith("@@ ")


def parse_diff(raw_input: str) -> List[FileChange]:
    """Extract the *added* lines per file from a unified diff.

    We deliberately only analyze added/modified lines (not deleted ones) —
    that mirrors what a human reviewer actually looks at on a PR.
    """
    patch = PatchSet(raw_input)
    files: List[FileChange] = []
    for patched_file in patch:
        if patched_file.is_removed_file:
            continue
        filename = patched_file.path
        added_lines = []
        for hunk in patched_file:
            for line in hunk:
                if line.is_added:
                    added_lines.append(line.value.rstrip("\n"))
        content = "\n".join(added_lines)
        if not content.strip():
            continue
        files.append(
            FileChange(
                filename=filename,
                language=guess_language(filename),
                content=content,
            )
        )
    return files


def parse_snippet(raw_input: str, filename_hint: str = "snippet.py") -> List[FileChange]:
    return [
        FileChange(
            filename=filename_hint,
            language=guess_language(filename_hint),
            content=raw_input,
        )
    ]


def parse_input(raw_input: str, filename_hint: str = "snippet.py") -> "tuple[str, list[FileChange]]":
    if looks_like_diff(raw_input):
        return "diff", parse_diff(raw_input)
    return "snippet", parse_snippet(raw_input, filename_hint)
