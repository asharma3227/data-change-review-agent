from __future__ import annotations

import json
import re

from . import __version__
from .models import ReviewResult, Severity
from .registry import RULES, Rule

LEVELS = {Severity.INFO: "note", Severity.WARNING: "warning", Severity.HIGH: "error", Severity.CRITICAL: "error"}


def render(result: ReviewResult, path_prefix: str = "") -> str:
    """Render findings as SARIF 2.1.0.

    ``path_prefix`` is the project's directory inside the repository, so
    locations are repository-relative as code scanning expects.
    """
    index = {rule_id: position for position, rule_id in enumerate(RULES)}
    results = []
    for finding in result.findings:
        item = {
            "ruleId": finding.rule_id,
            "level": LEVELS[Severity(finding.severity)],
            "message": {"text": f"{finding.title} in {finding.model}: {finding.evidence} {finding.recommendation}"},
            "properties": {"model": finding.model, "severity": Severity(finding.severity).value},
        }
        if finding.rule_id in index:
            item["ruleIndex"] = index[finding.rule_id]
        if finding.path:
            item["locations"] = [{"physicalLocation": {
                "artifactLocation": {"uri": path_prefix + finding.path},
                "region": {"startLine": 1},
            }}]
        results.append(item)
    driver = {
        "name": "Data Change Review Agent",
        "version": __version__,
        "informationUri": "https://github.com/asharma3227/data-change-review-agent",
        "rules": [_rule(rule) for rule in RULES.values()],
    }
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": driver}, "results": results}]}, indent=2) + "\n"


def _rule(rule: Rule) -> dict:
    return {
        "id": rule.id,
        "name": re.sub(r"[^A-Za-z0-9]", "", rule.title.title()),
        "shortDescription": {"text": rule.title},
        "fullDescription": {"text": rule.description},
        "help": {"text": rule.description, "markdown": f"{rule.description}\n\n[Rule reference]({rule.help_uri})"},
        "helpUri": rule.help_uri,
        "defaultConfiguration": {"level": LEVELS[rule.severity]},
        "properties": {"severity": rule.severity.value},
    }
