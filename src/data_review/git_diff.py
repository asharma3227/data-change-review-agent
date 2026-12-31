from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .discovery import SCHEMA_SUFFIXES, is_ignored, model_paths
from .models import ModelProperties
from .schema_parser import parse_properties_text


def _git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise RuntimeError("git is not installed or not on PATH") from error
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout


def repo_prefix(root: Path) -> str:
    """Path of ``root`` inside its Git repository, e.g. ``examples/shop/`` (empty at the top level)."""
    return _git(root, "rev-parse", "--show-prefix").strip()


def merge_base(root: Path, base: str) -> str:
    """Return the commit where HEAD diverged from ``base``.

    The changed-file list uses ``base...HEAD``, which compares against this
    commit; historical files must be read from the same commit, otherwise
    work merged into ``base`` after branching looks like a change on HEAD.
    """
    try:
        return _git(root, "merge-base", base, "HEAD").strip()
    except RuntimeError as error:
        raise RuntimeError(f"cannot compare with base revision {base!r}: {error}") from error


@dataclass(frozen=True)
class PathChange:
    status: str
    path: str
    old_path: str | None = None


def path_changes(root: Path, base: str) -> list[PathChange]:
    """Changes under the model paths with git's status letter (A, M, D, R, ...), relative to ``root``."""
    output = _git(root, "diff", "--name-status", "-z", "--find-renames", "--relative", f"{base}...HEAD", "--", *model_paths(root))
    fields = output.split("\0")
    changes: list[PathChange] = []
    index = 0
    while index < len(fields) and fields[index]:
        status = fields[index][0]
        if status in {"R", "C"}:
            changes.append(PathChange(status, fields[index + 2], fields[index + 1]))
            index += 3
        else:
            changes.append(PathChange(status, fields[index + 1]))
            index += 2
    return changes


def changed_paths(root: Path, base: str) -> list[str]:
    """Changed files under the model paths (including deleted and renamed-away paths), relative to ``root``."""
    return sorted({path for change in path_changes(root, base) for path in (change.path, change.old_path) if path})


def renamed_models(root: Path, base: str) -> dict[str, str]:
    """Map the old name of each renamed SQL model to its new name."""
    return {
        Path(change.old_path).stem: Path(change.path).stem
        for change in path_changes(root, base)
        if change.status == "R" and change.old_path and change.path.endswith(".sql")
        and Path(change.old_path).stem != Path(change.path).stem
    }


def changed_model_names(root: Path, base: str) -> list[str]:
    paths = changed_paths(root, base)
    names = {Path(path).stem for path in paths if path.endswith(".sql")}
    names |= _models_with_changed_properties(root, base, [path for path in paths if Path(path).suffix in SCHEMA_SUFFIXES])
    return sorted(names)


def _models_with_changed_properties(root: Path, base: str, paths: list[str]) -> set[str]:
    """Models whose columns or tests differ between ``base`` and the working tree.

    All changed property files are merged on each side first, so a model
    whose YAML merely moved from one changed file to another is not reported.
    """
    before: dict[str, ModelProperties] = {}
    after: dict[str, ModelProperties] = {}
    for path in paths:
        before.update(parse_properties_text(file_at(root, base, path) or ""))
        current = root / path
        if current.is_file():
            after.update(parse_properties_text(current.read_text(encoding="utf-8")))
    return {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}


def schema_files_at(root: Path, revision: str) -> list[str]:
    """Property files that existed under ``root`` at ``revision``, relative to ``root``."""
    output = _git(root, "ls-tree", "-r", "--name-only", revision, "--", ".")
    return [line for line in output.splitlines() if Path(line).suffix in SCHEMA_SUFFIXES and not is_ignored(Path(line))]


def file_at(root: Path, revision: str, path: str) -> str | None:
    """Return ``path`` (relative to ``root``) as it was at ``revision``, or None."""
    # "rev:./path" is resolved from the working directory, so projects that
    # live in a subdirectory of the repository read the right historical file.
    result = subprocess.run(
        ["git", "show", f"{revision}:./{path}"], cwd=root, capture_output=True, text=True, check=False,
    )
    return result.stdout if result.returncode == 0 else None
