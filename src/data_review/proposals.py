from __future__ import annotations

from dataclasses import dataclass

from .models import ReviewResult


@dataclass(frozen=True)
class Proposal:
    path: str
    content: str
    reason: str


def generate(result: ReviewResult) -> list[Proposal]:
    proposals: list[Proposal] = []
    for finding in result.findings:
        if finding.rule_id == "DCR-013":
            proposals.append(Proposal(
                path=f"migrations/{finding.model}.md",
                reason=finding.title,
                content=f"# {finding.model} migration\n\n## Change\n{finding.evidence}\n\n## Consumers\n- Identify downstream owners.\n\n## Rollback\n- Restore the removed column or revert this release.\n",
            ))
    return proposals


def render_markdown(result: ReviewResult) -> str:
    proposals = generate(result)
    if not proposals:
        return "# Safe remediation proposals\n\nNo patch proposals were generated.\n"
    parts = ["# Safe remediation proposals", "", "These are suggestions only; no files were changed."]
    for proposal in proposals:
        parts.extend(["", f"## `{proposal.path}`", proposal.reason, "", "```markdown", proposal.content.rstrip(), "```"])
    return "\n".join(parts) + "\n"
