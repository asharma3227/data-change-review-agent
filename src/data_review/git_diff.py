from __future__ import annotations

import subprocess
from pathlib import Path


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout


def merge_base(root: Path, base: str) -> str:
    """Return the commit where HEAD diverged from ``base``.

    The changed-file list uses ``base...HEAD``, which compares against this
    commit; historical files must be read from the same commit, otherwise
    work merged into ``base`` after branching looks like a change on HEAD.
    """
    return _git(root, "merge-base", base, "HEAD").strip()


def changed_paths(root: Path, base: str) -> list[str]:
    output = _git(root, "diff", "--name-only", f"{base}...HEAD", "--", "models")
    return [line for line in output.splitlines() if line]


def changed_model_names(root: Path, base: str) -> list[str]:
    return sorted(Path(path).stem for path in changed_paths(root, base) if path.endswith(".sql"))


def file_at(root: Path, revision: str, path: str) -> str | None:
    """Return ``path`` (relative to ``root``) as it was at ``revision``, or None."""
    # "rev:./path" is resolved from the working directory, so projects that
    # live in a subdirectory of the repository read the right historical file.
    result = subprocess.run(
        ["git", "show", f"{revision}:./{path}"], cwd=root, capture_output=True, text=True, check=False,
    )
    return result.stdout if result.returncode == 0 else None
