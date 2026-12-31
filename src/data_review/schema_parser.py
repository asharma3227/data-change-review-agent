from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import Column, ModelProperties
from .sql_parser import dependencies
from .yaml_subset import load


def parse_schema(path: Path) -> dict[str, tuple[Column, ...]]:
    """Parse the model columns of a dbt property file without a runtime YAML dependency."""
    return parse_schema_text(path.read_text(encoding="utf-8"))


def parse_schema_text(text: str) -> dict[str, tuple[Column, ...]]:
    return {name: properties.columns for name, properties in parse_properties_text(text).items()}


def parse_properties(path: Path) -> dict[str, ModelProperties]:
    return parse_properties_text(path.read_text(encoding="utf-8"))


def parse_properties_text(text: str) -> dict[str, ModelProperties]:
    """Return everything the review uses from the ``models:`` list of a property file."""
    document = load(text)
    if not isinstance(document, dict) or not isinstance(document.get("models"), list):
        return {}
    result: dict[str, ModelProperties] = {}
    for entry in document["models"]:
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            enforced = _contract_enforced(entry)
            result[entry["name"]] = ModelProperties(
                name=entry["name"],
                columns=tuple(_column(item, enforced) for item in _items(entry.get("columns")) if isinstance(item.get("name"), str)),
                tests=_tests(entry),
                contract_enforced=enforced,
            )
    return result


def _contract_enforced(entry: dict[str, Any]) -> bool:
    """``config: {contract: {enforced: true}}`` (or ``contract:`` directly on the model)."""
    config = entry.get("config")
    contract = config.get("contract") if isinstance(config, dict) else None
    if contract is None:
        contract = entry.get("contract")
    return isinstance(contract, dict) and contract.get("enforced") is True


def parse_exposures(path: Path) -> dict[str, list[str]]:
    return parse_exposures_text(path.read_text(encoding="utf-8"))


def parse_exposures_text(text: str) -> dict[str, list[str]]:
    """Map each model to the dbt exposures (dashboards, notebooks, apps) that ``depends_on`` it."""
    document = load(text)
    if not isinstance(document, dict) or not isinstance(document.get("exposures"), list):
        return {}
    result: dict[str, list[str]] = {}
    for entry in _items(document["exposures"]):
        if not isinstance(entry.get("name"), str):
            continue
        label = entry.get("label")
        display = label.strip() if isinstance(label, str) and label.strip() else entry["name"]
        depends_on = entry.get("depends_on")
        for reference in depends_on if isinstance(depends_on, list) else []:
            for model in dependencies(reference) if isinstance(reference, str) else ():
                result.setdefault(model, []).append(display)
    return {model: sorted(set(names)) for model, names in result.items()}


def _column(item: dict[str, Any], required: bool = False) -> Column:
    # Every column of an enforced contract is part of the model's public interface.
    return Column(name=item["name"], description=_text(item.get("description")), tests=_tests(item),
                  required=required, data_type=_text(item.get("data_type")))


def _tests(entry: dict[str, Any]) -> tuple[str, ...]:
    # dbt 1.8 renamed `tests:` to `data_tests:`; both spellings remain valid.
    return _test_names(entry.get("tests")) + _test_names(entry.get("data_tests"))


def _items(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value).strip() or None


def _test_names(value: Any) -> tuple[str, ...]:
    """Return test names declared as ``- unique`` or ``- accepted_values: {...}``."""
    if not isinstance(value, list):
        return ()
    names = []
    for test in value:
        if isinstance(test, str) and test.strip():
            names.append(test.strip())
        elif isinstance(test, dict) and test:
            names.append(str(next(iter(test))))
    return tuple(names)
