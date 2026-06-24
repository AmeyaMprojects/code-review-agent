"""
Shared state definition for the code review graph.

LangGraph passes a single state dict between nodes. Each node reads the
keys it needs and returns a partial dict of updates. Because the security,
complexity, and style nodes write to *different* keys, they can run as
parallel branches (fan-out) without conflicting, and LangGraph automatically
waits for all three before running the join node (fan-in).
"""
from __future__ import annotations

from typing import List, Optional, TypedDict


class FileChange(TypedDict):
    filename: str
    language: str
    content: str  # the "after" content for this file (full file or hunk)


class Finding(TypedDict):
    severity: str  # "critical" | "high" | "medium" | "low" | "info"
    category: str  # e.g. "security", "complexity", "style"
    file: str
    line: Optional[int]
    rule_id: str
    message: str
    owasp: Optional[str]  # only populated for security findings


class ReviewState(TypedDict, total=False):
    # ---- input ----
    raw_input: str
    input_type: str  # "diff" | "snippet"
    filename_hint: str

    # ---- config ----
    complexity_threshold: int
    style_guide: str
    use_llm: bool
    model: str

    # ---- derived ----
    files: List[FileChange]

    # ---- node outputs ----
    security_findings: List[Finding]
    complexity_findings: List[Finding]
    style_findings: List[Finding]

    # ---- final output ----
    review_comment: str
