# 🤖 LangGraph Code Review Agent

A multi-agent code review tool built with **LangGraph**. It takes a GitHub PR diff
(or a pasted snippet) and runs it through four specialized nodes — security,
complexity, style, and a final LLM summary writer — to produce a review comment
you can paste directly into a GitHub PR.

```
                    ┌─────────────────────┐
                    │   security_scanner    │  Semgrep + custom OWASP rules
              ┌────▶│      (Node 1)         │──────┐
              │     └─────────────────────┘      │
┌───────────┐ │     ┌─────────────────────┐      │     ┌────────────────┐
│parse_input│─┼────▶│ complexity_analyzer  │──────┼────▶│ summary_writer │──▶ END
└───────────┘ │     │      (Node 2)         │      │     │   (Node 4)     │
              │     └─────────────────────┘      │     └────────────────┘
              │     ┌─────────────────────┐      │
              └────▶│    style_checker      │──────┘
                    │      (Node 3)         │
                    └─────────────────────┘
```

The three analysis nodes run as **parallel branches** (LangGraph's fan-out), and
the summary writer only fires once all three have finished (fan-in) — the
canonical LangGraph pattern for independent sub-tasks that feed into one
synthesis step.

## Why not just ask an LLM to "review the code"?

Because that's not reproducible, it hallucinates line numbers, and it's
expensive to run on every PR. Instead:

| Node | What it actually runs | Why |
|---|---|---|
| **Security** | [Semgrep](https://semgrep.dev/) with a [custom rule set](rules/owasp_rules.yaml) mapped to OWASP Top 10 categories | Deterministic, auditable, works offline |
| **Complexity** | [`lizard`](https://github.com/terryyin/lizard) — multi-language cyclomatic complexity | Same metric every run, no model drift |
| **Style** | `ruff` for Python, language-agnostic heuristics otherwise | Fast, zero-config |
| **Summary** | Gemini 3.5 Flash (via `langchain-google-genai`), *constrained to the findings above* | The one place where natural-language synthesis genuinely helps — turning a table of findings into a prioritized, readable review comment |

The LLM is explicitly told not to invent issues — it only narrates findings
the deterministic tools already produced. If no `GEMINI_API_KEY` is set,
the agent still runs end-to-end and falls back to a clean Markdown template.

## API Keys

Put your real key in a local [.env](.env) file at the repo root:

```bash
GEMINI_API_KEY=your-real-key
```

The CLI now loads `.env` automatically from the current directory or the
repository root. The checked-in [.env.example](.env.example) file is only a
template and should not contain real secrets.

## Quickstart

```bash
git clone <this-repo>
cd code-review-agent
pip install -e .

# Works immediately, no API key needed (deterministic template summary):
review-agent --file examples/sample_snippet.py --no-llm

# With an LLM-written narrative summary:
export GEMINI_API_KEY=AIzaSy...
review-agent --file examples/sample_snippet.py

# Review a live GitHub PR directly:
review-agent --pr octocat/hello-world 42

# Review a local diff:
review-agent --diff examples/sample_pr.diff
```

### Sample output

Running on [`examples/sample_snippet.py`](examples/sample_snippet.py) (a
deliberately vulnerable file used in the test suite) produces:

> ❌ **Request changes** — high-severity issues found.
>
> | Severity | File | Line | Rule | Message |
> |---|---|---|---|---|
> | 🟠 high | `snippet.py` | 7 | `generic-hardcoded-secret` | Possible hardcoded credential. *(OWASP A07:2021)* |
> | 🟠 high | `snippet.py` | 12 | `python-sql-injection-string-build` | SQL query built via f-string before execution. *(OWASP A03:2021)* |
> | 🟠 high | `snippet.py` | 19 | `python-shell-injection` | `os.system()` with concatenated input. *(OWASP A03:2021)* |
> | 🟡 medium | `snippet.py` | 30 | `cyclomatic-complexity` | Function `classify_transaction` has CCN 12 (threshold 10). |

## Running it on every PR automatically

[`.github/workflows/review-pr.yml`](.github/workflows/review-pr.yml) runs the
agent on every PR and posts the result as a comment via
[`peter-evans/create-or-update-comment`](https://github.com/peter-evans/create-or-update-comment).
Add a `GEMINI_API_KEY` repo secret to get LLM-narrated summaries; without
it, the workflow still posts the deterministic template.

## Project structure

```
src/review_agent/
  state.py          # shared LangGraph state (TypedDict)
  diff_parser.py     # unified diff / snippet -> FileChange[]
  graph.py            # the actual LangGraph wiring (fan-out / fan-in)
  nodes.py            # the 4 node functions
  github_client.py    # fetches PR diffs from the GitHub API
  cli.py              # entrypoint
  tools/
    security.py       # Semgrep wrapper
    complexity.py      # lizard wrapper
    style.py           # ruff + generic heuristics
rules/owasp_rules.yaml # custom OWASP-mapped Semgrep rules
tests/                  # pytest suite (15 tests, runs in CI)
examples/               # sample vulnerable snippet + sample diff
```

## Known limitations

- Line numbers for the **diff** input path are relative to the extracted
  added-line block, not the original file — full-file context tracking is on
  the roadmap.
- Style checking beyond Python currently falls back to generic heuristics
  (line length, whitespace) rather than a real per-language linter — adding
  ESLint/Checkstyle adapters is a natural next step.
- Semgrep's pattern matching doesn't do full taint analysis; the custom rules
  catch the common "build query in a variable, then execute" shape but not
  arbitrarily deep data flow. (Semgrep's paid Pro engine adds real
  interprocedural taint tracking if you need it.)

## Running the tests

```bash
pip install -e . pytest
PYTHONPATH=src pytest tests/ -v
```

## License

MIT
