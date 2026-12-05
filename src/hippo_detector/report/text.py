"""Terminal output: the finding in bold, the Roadmap DNA read, a composition table, every item.

Fits 80 columns and uses colour only when asked: the headline number in the signature
magenta and each origin letter in its band colour. Respects NO_COLOR via the CLI.
"""

from __future__ import annotations

import textwrap

from ..models import EXEC, LABELS, LETTERS, ORIGINS, SHORT, UNKNOWN, Report
from .common import backing_note, context, finding, hero, item_title, pct, why

WIDTH = 80
ANSI = {"exec": "38;5;164", "customer": "32", "data": "34", "competitor": "38;5;208",
        "techdebt": "38;5;245", "unknown": "2"}
_ID_W = 8
_ORIGIN_W = 11
_CONF_W = 6
_INDENT = 2 + _ID_W + _ORIGIN_W + _CONF_W


def _wrap(text: str, width: int) -> list[str]:
    return textwrap.wrap(" ".join(text.split()), width, break_long_words=True,
                         break_on_hyphens=False) or [""]


def render_text(report: Report, color: bool = False) -> str:
    def sgr(code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if color else text

    s = report.summary
    title = finding(report)
    num = hero(report)
    if color and title.startswith(num + " "):
        head = sgr("1;" + ANSI[EXEC], num) + sgr("1", title[len(num):])
    else:
        head = sgr("1", title)
    path = report.path if len(report.path) <= WIDTH - 16 else "…" + report.path[-(WIDTH - 17):]
    lines = [f"hippo-detector  {path}", "", head]
    lines.extend(_wrap(context(report), WIDTH))
    if not s.total:
        return "\n".join(lines) + "\n"

    # The read: one letter per item in roadmap order, wrapped in groups of ten.
    lines.append("")
    label = "Roadmap DNA  "
    chunks = [s.dna[i:i + 10] for i in range(0, len(s.dna), 10)]
    per_line = max(1, (WIDTH - len(label)) // 11)
    for n in range(0, len(chunks), per_line):
        row = chunks[n:n + per_line]
        if color:
            row = ["".join(sgr("1;" + ANSI[o], ch) for ch in c
                           for o in ORIGINS if LETTERS[o] == ch) for c in row]
        lines.append((label if n == 0 else " " * len(label)) + " ".join(row))
    key = "  ".join(f"{LETTERS[o]} {SHORT[o]}" for o in ORIGINS)
    lines.append(" " * len(label) + key)

    # Composition, right-aligned like a lab readout.
    effort = s.effort_shares
    lines.append("")
    header = f"  {'Origin':<22}{'Items':>6}{'Share':>7}" + (f"{'Effort':>8}" if effort else "")
    lines.append(header)
    bar_w = WIDTH - len(header) - 2
    for o in ORIGINS:
        share = s.shares[o]
        row = f"  {LABELS[o]:<22}{s.counts[o]:>6}{pct(share):>6}%"
        if effort:
            row += f"{pct(effort[o]):>7}%"
        bar = "\u2588" * round(bar_w * share / 100)
        row += "  " + (sgr(ANSI[o], bar) if bar else "")
        lines.append(row.rstrip())
    lines.append("")
    lines.append(f"  {'Backed by evidence':<24}{s.backed} of {s.total} items have customer or "
                 "data evidence")
    lines.append(f"  {'Exec asks, no evidence':<24}{s.unbacked_exec}")
    sources = []
    if report.evidence_dir:
        sources.append(f"{report.evidence_dir} ({report.evidence_files} files)")
    if report.tickets_path:
        sources.append(f"{report.tickets_path} ({report.tickets} tickets)")
    checked = "; ".join(sources) if sources else "roadmap fields only (add --evidence DIR)"
    wrapped = _wrap(checked, WIDTH - 26)
    lines.append(f"  {'Checked against':<24}{wrapped[0]}")
    lines.extend(" " * 26 + rest for rest in wrapped[1:])

    lines.extend(["", f"  {'ID':<{_ID_W}}{'Origin':<{_ORIGIN_W}}{'Conf':>4}  Item"])
    text_w = WIDTH - _INDENT
    for t in report.tags:
        lines.append("")
        body = _wrap(item_title(t), text_w)
        origin = sgr(ANSI[t.origin], f"{SHORT[t.origin]:<{_ORIGIN_W}}")
        conf = f"{t.confidence:>4}" if t.origin != UNKNOWN else f"{'-':>4}"
        ident = t.item.id if len(t.item.id) < _ID_W else t.item.id[:_ID_W - 2] + "…"
        lines.append(f"  {ident:<{_ID_W}}{origin}{conf}  {body[0]}")
        lines.extend(" " * _INDENT + rest for rest in body[1:])
        details = list(why(t))
        if t.unbacked_exec:
            details.append("No customer or data evidence behind it.")
        note = backing_note(t)
        if note:
            details.append(note)
        details.extend(f"Evidence reference not found: {r}." for r in t.broken_refs)
        if t.llm:
            details.append(f"Model suggests {t.llm.get('origin', '?')}: {t.llm.get('reason', '')}")
        for d in details:
            wrapped = _wrap(d, text_w - 2)
            lines.append(" " * _INDENT + "- " + wrapped[0])
            lines.extend(" " * (_INDENT + 2) + rest for rest in wrapped[1:])
    if report.llm_note:
        lines.append("")
        lines.extend(_wrap(report.llm_note, WIDTH))
    return "\n".join(lines) + "\n"
