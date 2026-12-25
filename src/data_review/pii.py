from __future__ import annotations

import re

PATTERN = re.compile(r"(?:email|e_mail|phone|mobile|address|ip_address|date_of_birth|dob|ssn)", re.IGNORECASE)


def detect(column_names: list[str]) -> list[str]:
    return sorted(name for name in column_names if PATTERN.search(name))
