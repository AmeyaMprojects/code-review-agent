"""
CLI for the LangGraph code review agent.

Usage:
    review-agent --file path/to/snippet.py
    review-agent --diff path/to/changes.diff
    review-agent --pr owner/repo 123
    cat snippet.py | review-agent --stdin
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from review_agent.github_client import fetch_pr_diff
from review_agent.graph import get_app
from review_agent.sarif_converter import findings_to_sarif


def _load_env_file(path: Path) -> None:
    if not path.exists() or not path.is_file():
        return

    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _load_environment() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    _load_env_file(Path.cwd() / ".env")
    _load_env_file(repo_root / ".env")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LangGraph-based automated code review agent")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", help="Path to a code snippet file")
    source.add_argument("--diff", help="Path to a unified diff file")
    source.add_argument("--pr", nargs=2, metavar=("OWNER/REPO", "PR_NUMBER"),
                         help='e.g. --pr octocat/hello-world 42')
    source.add_argument("--stdin", action="store_true", help="Read snippet from stdin")

    parser.add_argument("--threshold", type=int, default=10,
                         help="Cyclomatic complexity threshold (default: 10)")
    parser.add_argument("--style-guide", default="pep8")
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--no-llm", action="store_true",
                         help="Skip the LLM and use the deterministic template summary")
    parser.add_argument("--format", choices=["text", "sarif"], default="text",
                         help="Output format: text (markdown comment) or sarif (JSON for GitHub code scanning)")
    parser.add_argument("--output", help="Write the review comment to this file instead of stdout")
    parser.add_argument("--github-token", help="GitHub token (or set GITHUB_TOKEN env var)")
    return parser


def main():
    _load_environment()
    args = build_parser().parse_args()

    if args.file:
        with open(args.file) as f:
            raw_input = f.read()
        filename_hint = os.path.basename(args.file)
    elif args.diff:
        with open(args.diff) as f:
            raw_input = f.read()
        filename_hint = "snippet.py"
    elif args.pr:
        repo, pr_number = args.pr
        raw_input = fetch_pr_diff(repo, int(pr_number), token=args.github_token)
        filename_hint = "snippet.py"
    else:
        raw_input = sys.stdin.read()
        filename_hint = args.stdin_filename if hasattr(args, "stdin_filename") else "snippet.py"

    app = get_app()
    result = app.invoke({
        "raw_input": raw_input,
        "filename_hint": filename_hint,
        "complexity_threshold": args.threshold,
        "style_guide": args.style_guide,
        "use_llm": not args.no_llm,
        "model": args.model,
    })

    if args.format == "sarif":
        # Collect all findings for SARIF output
        all_findings = (
            result.get("security_findings", [])
            + result.get("complexity_findings", [])
            + result.get("style_findings", [])
        )
        output_text = findings_to_sarif(all_findings)
    else:
        # Default text format (markdown review comment)
        output_text = result["review_comment"]

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_text)
        print(f"Review written to {args.output}")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(output_text)
        if not output_text.endswith("\n"):
            sys.stdout.write("\n")


if __name__ == "__main__":
    main()
