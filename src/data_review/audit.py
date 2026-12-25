from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import ReviewResult
from .scoring import level, score


def append(path: Path, result: ReviewResult) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "risk_score": score(result.findings, sum(map(len, result.impacted_models.values()))),
              "risk_level": level(score(result.findings, sum(map(len, result.impacted_models.values()))),), "changed_models": result.changed_models,
              "finding_count": len(result.findings)}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
