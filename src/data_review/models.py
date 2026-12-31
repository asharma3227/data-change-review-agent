from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True)
class Column:
    name: str
    description: str | None = None
    tests: tuple[str, ...] = ()
    required: bool = False
    data_type: str | None = None


@dataclass(frozen=True)
class SelectItem:
    """One entry of a SELECT list: its output name (None when unknown) and expression."""
    name: str | None
    expression: str
    star: bool = False


@dataclass(frozen=True)
class ModelProperties:
    """What a schema YAML file declares about one model."""
    name: str
    columns: tuple[Column, ...] = ()
    tests: tuple[str, ...] = ()
    contract_enforced: bool = False


@dataclass(frozen=True)
class Model:
    name: str
    path: str
    dependencies: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    selected_columns: tuple[str, ...] = ()
    columns: tuple[Column, ...] = ()
    description: str | None = None
    materialized: str | None = None
    tests: tuple[str, ...] = ()
    select_items: tuple[SelectItem, ...] = ()
    identifiers: frozenset[str] = frozenset()
    contract_enforced: bool = False


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: Severity
    title: str
    model: str
    evidence: str
    recommendation: str
    path: str | None = None


@dataclass
class ReviewResult:
    findings: list[Finding] = field(default_factory=list)
    impacted_models: dict[str, list[str]] = field(default_factory=dict)
    impacted_dashboards: dict[str, list[str]] = field(default_factory=dict)
    impacted_columns: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    changed_models: list[str] = field(default_factory=list)
    lineage_edges: list[tuple[str, str]] = field(default_factory=list)
