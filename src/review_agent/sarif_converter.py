"""
Convert review findings to SARIF format.

SARIF (Static Analysis Results Format) is a standardized JSON schema for
reporting static analysis results. This enables integration with GitHub's
code scanning dashboard.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from review_agent.state import Finding


SEVERITY_TO_LEVEL = {
    "critical": "error",
    "high": "error",
    "medium": "warning",
    "low": "note",
    "info": "note",
}


def findings_to_sarif(findings: List[Finding], tool_version: str = "0.1.0") -> str:
    """
    Convert a list of Finding objects to SARIF JSON format.

    Args:
        findings: List of Finding dictionaries from the analysis nodes
        tool_version: Version of the code review agent

    Returns:
        SARIF JSON as a string
    """
    results = []
    for finding in findings:
        result = _finding_to_sarif_result(finding)
        results.append(result)

    sarif_output: Dict[str, Any] = {
        "version": "2.1.0",
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "code-review-agent",
                        "version": tool_version,
                        "informationUri": "https://github.com/yourusername/code-review-agent",
                        "rules": _build_rules(findings),
                    }
                },
                "results": results,
            }
        ],
    }

    return json.dumps(sarif_output, indent=2)


def _finding_to_sarif_result(finding: Finding) -> Dict[str, Any]:
    """Convert a single Finding to a SARIF result object."""
    level = SEVERITY_TO_LEVEL.get(finding.get("severity", "info"), "note")
    
    message_text = finding["message"]
    if finding.get("owasp"):
        message_text += f" (OWASP: {finding['owasp']})"

    result: Dict[str, Any] = {
        "ruleId": finding["rule_id"],
        "level": level,
        "message": {
            "text": message_text,
        },
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": finding["file"],
                    },
                }
            }
        ],
    }

    # Add line number if available
    if finding.get("line") is not None:
        result["locations"][0]["physicalLocation"]["region"] = {
            "startLine": finding["line"],
        }

    return result


def _build_rules(findings: List[Finding]) -> List[Dict[str, Any]]:
    """Build the rules array from findings (used for metadata)."""
    rules_map: Dict[str, Dict[str, Any]] = {}

    for finding in findings:
        rule_id = finding["rule_id"]
        if rule_id not in rules_map:
            level = SEVERITY_TO_LEVEL.get(finding.get("severity", "info"), "note")
            rules_map[rule_id] = {
                "id": rule_id,
                "shortDescription": {
                    "text": finding["message"],
                },
                "defaultConfiguration": {
                    "level": level,
                },
                "help": {
                    "text": f"Category: {finding.get('category', 'unknown')}",
                },
            }
            if finding.get("owasp"):
                rules_map[rule_id]["help"]["text"] += f" | OWASP: {finding['owasp']}"

    return list(rules_map.values())
