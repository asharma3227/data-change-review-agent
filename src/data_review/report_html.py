from __future__ import annotations

from html import escape

from .models import ReviewResult
from .registry import RULES
from .scoring import level, score

STYLE = (
    "body{font-family:system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem}"
    "table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:.5rem;text-align:left;vertical-align:top}"
    ".critical{background:#fde2e1}.high{background:#fff0d9}.warning{background:#fffbe6}"
)


def render(result: ReviewResult) -> str:
    risk = score(result.findings, sum(map(len, result.impacted_models.values())))
    changed = _list(f"<code>{escape(name)}</code>" for name in result.changed_models) or "<p>None detected</p>"
    rows = "".join(
        f"<tr class='{escape(f.severity)}'><td>{escape(f.severity)}</td><td>{_rule_link(f.rule_id)}</td>"
        f"<td><code>{escape(f.model)}</code></td><td>{escape(f.title)}</td><td>{escape(f.evidence)}</td>"
        f"<td>{escape(f.recommendation)}</td></tr>"
        for f in result.findings
    ) or "<tr><td colspan='6'>No findings</td></tr>"
    downstream = _list(
        f"<code>{escape(name)}</code> → {', '.join(f'<code>{escape(item)}</code>' for item in impacted) or 'no local downstream models'}"
        for name, impacted in result.impacted_models.items()
    ) or "<p>No changed models</p>"
    dashboards = _list(
        f"<code>{escape(model)}</code>: {escape(', '.join(names) or 'no declared dashboards')}"
        for model, names in result.impacted_dashboards.items()
    ) or "<p>No dashboard metadata found</p>"
    columns = _list(
        f"<code>{escape(model)}.{escape(column)}</code>: {escape(', '.join(consumers) or 'no downstream consumers found')}"
        for model, items in result.impacted_columns.items() for column, consumers in items.items()
    ) or "<p>No removed columns detected</p>"
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>Data Change Review</title>
<style>{STYLE}</style>
</head><body><h1>Data Change Review</h1><p><strong>Risk:</strong> {level(risk)} ({risk}/100)</p>
<h2>Changed models</h2>{changed}
<h2>Findings</h2><table><tr><th>Severity</th><th>Rule</th><th>Model</th><th>Finding</th><th>Evidence</th><th>Recommendation</th></tr>{rows}</table>
<h2>Downstream impact</h2>{downstream}
<h2>Dashboard impact</h2>{dashboards}
<h2>Column impact</h2>{columns}
</body></html>
"""


def _list(items) -> str:
    entries = "".join(f"<li>{item}</li>" for item in items)
    return f"<ul>{entries}</ul>" if entries else ""


def _rule_link(rule_id: str) -> str:
    rule = RULES.get(rule_id)
    if rule is None:
        return escape(rule_id)
    return f"<a href='{escape(rule.help_uri)}'>{escape(rule_id)}</a>"
