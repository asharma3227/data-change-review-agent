from __future__ import annotations

from .models import Column


def removed(before: tuple[Column, ...], after: tuple[Column, ...]) -> list[str]:
    return sorted({column.name for column in before} - {column.name for column in after})


def added(before: tuple[Column, ...], after: tuple[Column, ...]) -> list[str]:
    return sorted({column.name for column in after} - {column.name for column in before})
