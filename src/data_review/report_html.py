from __future__ import annotations

from html import escape

from .models import ReviewResult
from .scoring import level, score


def render(result: ReviewResult) -> str:
    risk = score(result.findings, sum(map(len, result.impacted_models.values())))
    rows = "".join(
        f"<tr><td>{escape(f.severity)}</td><td>{escape(f.rule_id)}</td><td>{escape(f.model)}</td><td>{escape(f.title)}</td></tr>"
        for f in result.findings
    ) or "<tr><td colspan='4'>No findings</td></tr>"
    dashboards = "".join(f"<li>{escape(model)}: {escape(', '.join(names) or 'no declared dashboards')}</li>" for model, names in result.impacted_dashboards.items()) or "<li>No dashboard metadata found</li>"
    columns = "".join(f"<li>{escape(model)}.{escape(column)}: {escape(', '.join(consumers) or 'no downstream consumers found')}</li>" for model, items in result.impacted_columns.items() for column, consumers in items.items()) or "<li>No changed columns detected</li>"
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>Data Change Review</title>
<style>body{{font-family:system-ui;max-width:900px;margin:2rem auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.5rem;text-align:left}}</style>
</head><body><h1>Data Change Review</h1><p><strong>Risk:</strong> {level(risk)} ({risk}/100)</p>
<h2>Findings</h2><table><tr><th>Severity</th><th>Rule</th><th>Model</th><th>Finding</th></tr>{rows}</table><h2>Dashboard impact</h2><ul>{dashboards}</ul><h2>Column impact</h2><ul>{columns}</ul></body></html>"""
