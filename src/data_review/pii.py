from __future__ import annotations

import re

# Each term is matched against whole name tokens (split on separators and
# camelCase); its last part may begin a longer token, e.g. "phonenumber".
TERMS = ("email", "e_mail", "phone", "mobile", "address", "ip_address", "date_of_birth", "dob", "ssn")


def detect(column_names: list[str]) -> list[str]:
    return sorted(name for name in column_names if is_potential_pii(name))


def is_potential_pii(name: str) -> bool:
    tokens = _tokens(name)
    for term in TERMS:
        parts = term.split("_")
        for start in range(len(tokens) - len(parts) + 1):
            window = tokens[start:start + len(parts)]
            if window[:-1] == parts[:-1] and window[-1].startswith(parts[-1]):
                return True
    return False


def _tokens(name: str) -> list[str]:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    return [token for token in re.split(r"[^a-z0-9]+", spaced.lower()) if token]
