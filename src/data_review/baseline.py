from __future__ import annotations

import json
from pathlib import Path

from .models import Finding


def load(path: Path | None) -> set[tuple[str, str]]:
    if path is None or not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {(item["rule_id"], item["model"]) for item in data.get("accepted_findings", [])}
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON in baseline {path}: {error}") from error
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"baseline {path}: each accepted finding needs 'rule_id' and 'model'") from error


def filter_accepted(findings: list[Finding], accepted: set[tuple[str, str]]) -> list[Finding]:
    return [finding for finding in findings if (finding.rule_id, finding.model) not in accepted]
