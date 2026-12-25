from __future__ import annotations

import argparse
from pathlib import Path

from .baseline import load as load_baseline
from .config import load as load_config
from .git_diff import changed_model_names
from .report_json import render as json_report
from .report_html import render as html_report
from .report_markdown import render as markdown_report
from .service import inspect_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="data-review", description="Review local dbt/SQL changes before merge.")
    command = parser.add_subparsers(dest="command", required=True)
    scan = command.add_parser("scan", help="Review models changed from a base Git revision.")
    scan.add_argument("--base", default="main", help="Base revision (default: main).")
    scan.add_argument("--project", type=Path, default=Path.cwd(), help="Repository root (default: current directory).")
    scan.add_argument("--format", choices=("markdown", "json", "html"), default="markdown")
    scan.add_argument("--output", type=Path, help="Write report to this path.")
    scan.add_argument("--config", type=Path, help="Optional JSON configuration file.")
    scan.add_argument("--baseline", type=Path, help="Optional JSON accepted-finding baseline.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.project.resolve()
    changed = changed_model_names(root, args.base)
    result = inspect_project(root, changed, base=args.base, config=load_config(args.config), accepted=load_baseline(args.baseline))
    output = {"json": json_report, "html": html_report, "markdown": markdown_report}[args.format](result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
