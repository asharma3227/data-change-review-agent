from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import append as append_audit
from .baseline import load as load_baseline
from .config import load as load_config
from .explain import render as explain_review
from .git_diff import changed_model_names, merge_base, renamed_models, repo_prefix
from .policy import exceeds
from .proposals import render_markdown as proposal_report
from .report_sarif import render as sarif_report
from .report_json import render as json_report
from .report_html import render as html_report
from .report_markdown import render as markdown_report
from .report_text import render as text_report
from .service import inspect_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="data-review", description="Review local dbt/SQL changes before merge.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    command = parser.add_subparsers(dest="command", required=True)
    scan = command.add_parser("scan", help="Review models changed from a base Git revision.")
    _review_options(scan)
    scan.add_argument("--format", choices=("markdown", "json", "html", "sarif", "text"), default="markdown")
    scan.add_argument("--output", type=Path, help="Write report to this path.")
    scan.add_argument("--audit-log", type=Path, help="Append a compact JSONL audit record.")
    scan.add_argument("--fail-on", choices=("warning", "high", "critical"), help="Return exit code 2 at this severity.")
    explain = command.add_parser("explain", help="Explain a review using local deterministic evidence.")
    _review_options(explain)
    propose = command.add_parser("propose", help="Generate safe, non-applied remediation proposals.")
    _review_options(propose)
    return parser


def _review_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--base", default="main", help="Base revision (default: main).")
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="dbt project directory; may be a subdirectory of the Git repository (default: current directory).")
    parser.add_argument("--config", type=Path, help="Optional JSON configuration file.")
    parser.add_argument("--baseline", type=Path, help="Optional JSON accepted-finding baseline.")
    parser.add_argument("--manifest", type=Path,
                        help="dbt target/manifest.json for exact lineage; falls back to parsing ref() when the file is missing.")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (RuntimeError, ValueError, OSError) as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 1


def _run(args: argparse.Namespace) -> int:
    root = args.project.resolve()
    if not root.is_dir():
        raise ValueError(f"project directory not found: {root}")
    base = merge_base(root, args.base)
    changed = changed_model_names(root, base)
    config = load_config(args.config)
    manifest = args.manifest
    if manifest is not None and not manifest.is_file():
        print(f"data-review: warning: manifest {manifest} not found; parsing ref() from SQL for lineage", file=sys.stderr)
        manifest = None
    result = inspect_project(root, changed, base=base, config=config, accepted=load_baseline(args.baseline),
                             renamed=renamed_models(root, base), manifest=manifest)
    if args.command == "explain":
        print(explain_review(result))
        return 0
    if args.command == "propose":
        print(proposal_report(result, config.migration_notes_dir), end="")
        return 0
    renderers = {"json": json_report, "html": html_report, "markdown": markdown_report, "text": text_report,
                 "sarif": lambda review: sarif_report(review, repo_prefix(root))}
    output = renderers[args.format](result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    if args.audit_log:
        append_audit(args.audit_log, result)
    return 2 if exceeds(result.findings, args.fail_on) else 0


if __name__ == "__main__":
    raise SystemExit(main())
