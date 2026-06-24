"""
Fetches a unified diff for a PR directly from the GitHub API, so the CLI
can be pointed at a live PR instead of a pasted file.
"""
from __future__ import annotations

import os

import requests


def fetch_pr_diff(repo: str, pr_number: int, token: str | None = None) -> str:
    """
    repo: "owner/name", e.g. "octocat/hello-world"
    pr_number: PR number
    token: GitHub token (optional for public repos, but recommended to
           avoid rate limits; falls back to GITHUB_TOKEN env var)
    """
    token = token or os.environ.get("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    headers = {"Accept": "application/vnd.github.v3.diff"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.text
