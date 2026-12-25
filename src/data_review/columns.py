from __future__ import annotations

import re

SELECT_BODY = re.compile(r"\bselect\s+(.*?)\s+from\b", re.IGNORECASE | re.DOTALL)
AS_ALIAS = re.compile(r"\s+as\s+([\w]+)$", re.IGNORECASE)


def selected_columns(sql: str) -> tuple[str, ...]:
    match = SELECT_BODY.search(sql)
    if not match or "*" in match.group(1):
        return ()
    values = []
    for raw in match.group(1).split(","):
        item = raw.strip().split("--", 1)[0].strip()
        alias = AS_ALIAS.search(item)
        values.append(alias.group(1) if alias else item.rsplit(".", 1)[-1])
    return tuple(value for value in values if value)
