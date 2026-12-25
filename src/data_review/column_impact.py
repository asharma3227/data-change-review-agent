from __future__ import annotations

from .models import Model


def downstream_consumers(models: dict[str, Model], downstream: list[str], columns: list[str]) -> dict[str, list[str]]:
    return {
        column: [name for name in downstream if column in models[name].selected_columns]
        for column in columns
    }
