from __future__ import annotations

import re

SOURCE = re.compile(r"\bsource\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)")


def extract(sql: str) -> tuple[str, ...]:
    return tuple(sorted({f"{package}.{table}" for package, table in SOURCE.findall(sql)}))
