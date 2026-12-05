"""The roadmap back as CSV with origin columns added, ready to re-import."""

from __future__ import annotations

import csv
import io

from ..models import LABELS, Report
from .common import item_title, why


def _safe(value: str) -> str:
    """Neutralise spreadsheet formula injection (=, +, -, @ at the start of a cell)."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def render_csv(report: Report) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "title", "timeframe", "effort", "origin", "origin_label", "confidence",
                "backed_by_evidence", "why"])
    for t in report.tags:
        effort = "" if t.item.effort is None else f"{t.item.effort:g}"
        w.writerow([_safe(t.item.id), _safe(item_title(t)), _safe(t.item.timeframe), effort,
                    t.origin, LABELS[t.origin], t.confidence, "yes" if t.backed else "no",
                    _safe("; ".join(why(t, 3)))])
    return buf.getvalue()
