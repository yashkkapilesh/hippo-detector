"""Markdown report (also used for PR comments and job summaries)."""

from __future__ import annotations

from ..badge import badge_markdown
from ..models import LABELS, LETTERS, ORIGINS, SHORT, UNKNOWN, Report
from .common import context, finding, item_title, pct, why


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|").replace("<", "&lt;")


def render_markdown(report: Report) -> str:
    s = report.summary
    out = [f"# {finding(report)}", "", context(report), "",
           badge_markdown(s.shares["exec"]), ""]
    if not s.total:
        return "\n".join(out) + "\n"
    out += [f"**Roadmap DNA:** `{s.dna}`", "",
            "Key: " + ", ".join(f"`{LETTERS[o]}` {SHORT[o]}" for o in ORIGINS), ""]
    effort = s.effort_shares
    out.append("| Origin | Items | Share |" + (" Effort |" if effort else ""))
    out.append("|---|---:|---:|" + ("---:|" if effort else ""))
    for o in ORIGINS:
        row = f"| {LABELS[o]} | {s.counts[o]} | {pct(s.shares[o])}% |"
        if effort:
            row += f" {pct(effort[o])}% |"
        out.append(row)
    out.append("")
    unbacked = [t for t in report.tags if t.unbacked_exec]
    if unbacked:
        out += ["## Exec requests with nothing behind them", "",
                "Find customer quotes, a ticket trail or a metric before committing; or call it "
                "a strategic bet and give it a success metric and a review date.", ""]
        out += [f"- `{_cell(t.item.id)}` {_cell(item_title(t))}: {_cell(why(t, 1)[0])}"
                for t in unbacked]
        out.append("")
    unknown = [t for t in report.tags if t.origin == UNKNOWN]
    if unknown:
        out += ["## No traceable origin", "",
                "Add a source, link the research or tickets behind it, or cut it.", ""]
        out += [f"- `{_cell(t.item.id)}` {_cell(item_title(t))}" for t in unknown]
        out.append("")
    out += ["## Every item", "", "| ID | Item | When | Origin | Confidence | Why |",
            "|---|---|---|---|---:|---|"]
    for t in report.tags:
        conf = "" if t.origin == UNKNOWN else str(t.confidence)
        out.append(f"| `{_cell(t.item.id)}` | {_cell(item_title(t))} | "
                   f"{_cell(t.item.timeframe)} | {SHORT[t.origin]} | {conf} | "
                   f"{_cell('; '.join(why(t)))} |")
    out += ["", "_Generated locally by hippo-detector with deterministic rules. People are "
            "reported by role, never by name._", ""]
    return "\n".join(out)
