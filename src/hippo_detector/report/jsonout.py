"""JSON output: everything, stable key order."""

from __future__ import annotations

import json
from typing import Any

from .. import __version__
from ..models import LABELS, LETTERS, ORIGINS, Report
from .common import finding, item_title


def to_dict(report: Report) -> dict[str, Any]:
    s = report.summary
    return {
        "tool": "hippo-detector",
        "version": __version__,
        "roadmap": report.path,
        "finding": finding(report),
        "summary": {
            "items": s.total,
            "hippo_share": round(s.shares["exec"], 1),
            "hippo_effort_share": round(s.effort_shares["exec"], 1) if s.effort_shares else None,
            "backed_items": s.backed,
            "unbacked_exec_requests": s.unbacked_exec,
            "dna": s.dna,
            "origins": [{"origin": o, "label": LABELS[o], "letter": LETTERS[o],
                         "items": s.counts[o], "share": round(s.shares[o], 1),
                         "effort_share": round(s.effort_shares[o], 1) if s.effort_shares
                         else None} for o in ORIGINS],
        },
        "checked_against": {"evidence_dir": report.evidence_dir or None,
                            "evidence_files": report.evidence_files,
                            "tickets": report.tickets_path or None,
                            "ticket_rows": report.tickets},
        "items": [{
            "id": t.item.id, "row": t.item.row, "title": item_title(t),
            "timeframe": t.item.timeframe or None, "effort": t.item.effort,
            "origin": t.origin, "label": LABELS[t.origin], "confidence": t.confidence,
            "level": t.level, "backed": t.backed, "unbacked_exec": t.unbacked_exec,
            "scores": t.scores, "signals": [sig.to_dict() for sig in t.signals],
            "broken_refs": t.broken_refs, "llm": t.llm,
        } for t in report.tags],
        "warnings": report.warnings,
        "llm_note": report.llm_note or None,
    }


def render_json(report: Report) -> str:
    return json.dumps(to_dict(report), indent=2, ensure_ascii=False) + "\n"
