"""Renderers. ``render(report, fmt)`` returns a string for every output format."""

from __future__ import annotations

from ..badge import badge_markdown
from ..models import Report
from .card import render_svg
from .csvout import render_csv
from .html import render_html
from .jsonout import render_json
from .markdown import render_markdown
from .text import render_text

FORMATS = ("text", "md", "json", "csv", "html", "svg", "badge")


def render(report: Report, fmt: str, color: bool = False) -> str:
    if fmt == "text":
        return render_text(report, color=color)
    if fmt == "md":
        return render_markdown(report)
    if fmt == "json":
        return render_json(report)
    if fmt == "csv":
        return render_csv(report)
    if fmt == "html":
        return render_html(report)
    if fmt == "svg":
        return render_svg(report)
    if fmt == "badge":
        return badge_markdown(report.summary.shares["exec"]) + "\n"
    raise ValueError(f"unknown format: {fmt}")


__all__ = ["FORMATS", "render"]
