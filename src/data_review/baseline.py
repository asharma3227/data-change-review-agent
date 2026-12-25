from __future__ import annotations

import json
from pathlib import Path

from .models import Finding


def load(path: Path | None) -> set[tuple[str, str]]:
    if path is None or not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {(item["rule_id"], item["model"]) for item in data.get("accepted_findings", [])}


def filter_accepted(findings: list[Finding], accepted: set[tuple[str, str]]) -> list[Finding]:
    return [finding for finding in findings if (finding.rule_id, finding.model) not in accepted]
