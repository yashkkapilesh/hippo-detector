"""Shared by every renderer: colours, fonts, the finding, text fitting and gel geometry.

Everything here is pure and deterministic.
"""

from __future__ import annotations

import base64
import re
from functools import lru_cache
from importlib import resources

from ..engine import display_text
from ..models import (
    COMPETITOR,
    CUSTOMER,
    DATA,
    EXEC,
    ORIGINS,
    SHORT,
    TECHDEBT,
    UNKNOWN,
    Report,
    Tag,
)

MAGENTA = "#C026D3"  # signature field
MAGENTA_DEEP = "#86198F"  # dark-mode field
INK = "#111111"
INK_2 = "#555555"
RULE = "#E4E4E4"

# Band colours on the white gel.
COLORS = {
    EXEC: MAGENTA,
    CUSTOMER: "#1F9D55",
    DATA: "#2563EB",
    COMPETITOR: "#EA580C",
    TECHDEBT: "#475569",
    UNKNOWN: "#A3A3A3",
}
# Text versions that pass WCAG AA on white (light) and on #121212 (dark).
TEXT_LIGHT = {
    EXEC: "#A21CAF", CUSTOMER: "#157A41", DATA: "#1D4ED8", COMPETITOR: "#C2410C",
    TECHDEBT: "#475569", UNKNOWN: "#555555",
}
TEXT_DARK = {
    EXEC: "#F0ABFC", CUSTOMER: "#5CC287", DATA: "#93B4FA", COMPETITOR: "#FB923C",
    TECHDEBT: "#AAB4C3", UNKNOWN: "#B8B8B8",
}

SANS = ('"Schibsted Grotesk", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, '
        'sans-serif')
MONO = '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

# Average advance widths in em, used to fit text without a layout engine.
SANS_EM = {400: 0.50, 500: 0.52, 600: 0.54, 700: 0.55, 800: 0.56, 900: 0.58}
MONO_EM = 0.6

PHRASES = {
    EXEC: "came from exec requests",
    CUSTOMER: "came from customer evidence",
    DATA: "came from product data",
    COMPETITOR: "is competitor catch-up",
    TECHDEBT: "is tech debt",
    UNKNOWN: "has no traceable origin",
}


def pct(value: float) -> int:
    return round(value)


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# --------------------------------------------------------------------------- words


def finding(report: Report) -> str:
    """The main finding, used as the title of every surface."""
    s = report.summary
    if not s.total:
        return "No roadmap items to check"
    lead = s.lead
    share = pct(s.shares[lead])
    if lead == EXEC and s.counts[EXEC] == 0:
        return "None of this roadmap came from exec requests"
    if share == 100:
        return f"All of this roadmap {PHRASES[lead]}"
    return f"{share}% of this roadmap {PHRASES[lead]}"


def hero(report: Report) -> str:
    s = report.summary
    return f"{pct(s.shares[s.lead])}%" if s.total else "0"


def finding_tail(report: Report) -> str:
    """The finding without its leading number, for layouts that set the number large."""
    text = finding(report)
    num = hero(report)
    if text.startswith(num + " "):
        return text[len(num) + 1:]
    return text


def context(report: Report) -> str:
    """One or two plain sentences under the finding."""
    s = report.summary
    if not s.total:
        return "The roadmap file has no rows with a title."
    n_exec = s.counts[EXEC]
    parts = []
    if n_exec:
        verb = "traces" if n_exec == 1 else "trace"
        first = f"{n_exec} of {s.total} items {verb} back to an exec request"
        if s.unbacked_exec == n_exec:
            first += (", and none of them has customer or data evidence behind it" if n_exec > 1
                      else ", with no customer or data evidence behind it")
        elif s.unbacked_exec:
            first += (f"; {s.unbacked_exec} of them {'has' if s.unbacked_exec == 1 else 'have'} "
                      "no customer or data evidence behind "
                      f"{'it' if s.unbacked_exec == 1 else 'them'}")
        parts.append(first + ".")
    else:
        parts.append(f"No item in {s.total} traces back to an exec request; "
                     f"{s.backed} {'is' if s.backed == 1 else 'are'} backed by customer or "
                     "data evidence.")
    if s.effort_shares and n_exec:
        parts.append(f"Exec requests carry {pct(s.effort_shares[EXEC])}% of the estimated effort.")
    if s.counts[UNKNOWN]:
        parts.append(f"{plural(s.counts[UNKNOWN], 'item has', 'items have')} no traceable origin.")
    return " ".join(parts)


def figures(report: Report) -> list[tuple[str, str, str]]:
    """(value, unit, label) for the 3 to 4 key figures."""
    s = report.summary
    out = [(str(s.unbacked_exec), "", "exec asks with no customer or data evidence")]
    if s.effort_shares:
        out.append((str(pct(s.effort_shares[EXEC])), "%", "of effort goes to exec asks"))
    out.append((str(pct(100.0 * s.backed / s.total if s.total else 0)), "%",
                "of items have customer or data evidence"))
    out.append((str(s.counts[UNKNOWN]), "", "items with no traceable origin"))
    return out[:4]


def item_title(tag: Tag) -> str:
    return display_text(tag.item.title)


def sentence(text: str) -> str:
    """'an exec role asked' -> 'An exec role asked.'"""
    text = text.strip()
    if not text:
        return text
    text = text[:1].upper() + text[1:]
    return text if text[-1] in ".!?\u201d" else text + "."


def why(tag: Tag, limit: int = 2) -> list[str]:
    """The reasons for a tag, as sentences."""
    if tag.origin == UNKNOWN:
        return ["No signal: no source column, tags, evidence, tickets or telling words."]
    return [sentence(r) for r in tag.reasons()[:limit]]


def backing_note(tag: Tag) -> str:
    if tag.origin in (CUSTOMER, DATA):
        return ""
    if tag.backed:
        extra = [s.reason for s in tag.signals if s.origin in (CUSTOMER, DATA)]
        if not extra:
            return ""
        first = sentence(extra[0])
        return "Also backed: " + first[:1].lower() + first[1:]
    return ""


def groups(report: Report) -> dict[str, list[Tag]]:
    """Tags grouped by origin in lane order."""
    return {o: [t for t in report.tags if t.origin == o] for o in ORIGINS}


_TF_WORDS = (
    ("done", 0), ("shipped", 0), ("released", 0), ("in progress", 1), ("doing", 1),
    ("now", 1), ("current", 1), ("committed", 2), ("next", 3), ("planned", 3), ("soon", 3),
    ("later", 5), ("future", 5), ("someday", 6), ("backlog", 6), ("icebox", 7),
)


def timeframe_rank(label: str) -> tuple[int, int, str]:
    """Sort key for timeframes: Now < Next < Later, Q1 < Q2, 2026 < 2027, else as written."""
    low = label.strip().lower()
    if not low:
        return (9, 0, "")
    year = re.search(r"(20\d\d)", low)
    part = re.search(r"\b([qh])([1-4])\b", low)
    if year or part:
        y = int(year.group(1)) if year else 0
        p = (int(part.group(2)) * (3 if part.group(1) == "h" else 1)) if part else 0
        return (4, y * 100 + p, low)
    for word, rank in _TF_WORDS:
        if word in low:
            return (rank, 0, low)
    return (8, 0, low)


def gel_order(report: Report) -> list[Tag]:
    """Items in the order the gel draws them: by timeframe, then roadmap order."""
    if not any(t.item.timeframe for t in report.tags):
        return list(report.tags)
    first: dict[str, int] = {}
    for i, t in enumerate(report.tags):
        first.setdefault(t.item.timeframe.lower(), i)
    return sorted(report.tags, key=lambda t: (timeframe_rank(t.item.timeframe),
                                              first[t.item.timeframe.lower()]))


def timeframe_marks(tags: list[Tag]) -> list[tuple[int, str]]:
    """(row index, label) where the timeframe changes, for the gel's ladder lane."""
    out: list[tuple[int, str]] = []
    last = None
    for i, t in enumerate(tags):
        tf = t.item.timeframe or ""
        if tf.lower() != last:
            out.append((i, tf))
            last = tf.lower()
    if len(out) == 1 and not out[0][1]:
        return []
    return out


def band_thickness(tag: Tag, report: Report, lo: float, hi: float) -> float:
    """Band thickness from effort (like DNA quantity), between lo and hi."""
    efforts = [t.item.effort for t in report.tags if t.item.effort]
    if not efforts or not tag.item.effort:
        return (lo + hi) / 2 if efforts else lo + (hi - lo) * 0.4
    mx = max(efforts)
    mn = min(efforts)
    if mx == mn:
        return (lo + hi) / 2
    return lo + (hi - lo) * (tag.item.effort - mn) / (mx - mn)


def band_width(tag: Tag) -> float:
    """Band width as a fraction of the lane: confident tags print wide and sharp."""
    if tag.origin == UNKNOWN:
        return 0.62
    return 0.42 + 0.5 * tag.confidence / 100


def short(origin: str) -> str:
    return SHORT[origin]


# --------------------------------------------------------------------------- text fitting


def truncate(text: str, max_chars: int) -> str:
    """Collapse whitespace and cut to ``max_chars`` with an ellipsis."""
    text = " ".join(str(text).split())
    if max_chars <= 0:
        return ""
    if len(text) <= max_chars:
        return text
    if max_chars == 1:
        return "…"
    return text[: max_chars - 1].rstrip() + "…"


def chars_for(width: float, size: float, weight: int = 400, mono: bool = False) -> int:
    em = MONO_EM if mono else SANS_EM.get(weight, 0.55)
    return max(1, int(width // (size * em)))


def text_width(text: str, size: float, weight: int = 400, mono: bool = False) -> float:
    em = MONO_EM if mono else SANS_EM.get(weight, 0.55)
    return len(text) * size * em


def wrap(text: str, max_chars: int, max_lines: int) -> list[str]:
    """Greedy word wrap into at most ``max_lines`` lines; overflow ends in an ellipsis."""
    lines: list[str] = []
    cur = ""
    for word in str(text).split():
        cand = f"{cur} {word}" if cur else word
        if len(cand) <= max_chars:
            cur = cand
            continue
        if cur:
            lines.append(cur)
        cur = word if len(word) <= max_chars else truncate(word, max_chars)
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = [*lines[: max_lines - 1], truncate(" ".join(lines[max_lines - 1:]), max_chars)]
    return lines or [""]


def fit_headline(text: str, width: float, sizes: tuple[int, ...], max_lines: int,
                 weight: int = 800) -> tuple[int, list[str]]:
    """The largest size at which ``text`` fits ``max_lines`` lines of ``width`` px."""
    for size in sizes:
        lines = wrap(text, chars_for(width, size, weight), max_lines + 1)
        if len(lines) <= max_lines and not lines[-1].endswith("…"):
            return size, lines
    size = sizes[-1]
    return size, wrap(text, chars_for(width, size, weight), max_lines)


# --------------------------------------------------------------------------- fonts


@lru_cache(maxsize=4)
def _font_b64(name: str) -> str:
    data = resources.files("hippo_detector").joinpath("assets", "fonts", name).read_bytes()
    return base64.b64encode(data).decode("ascii")


def font_face_css(mono: bool = True) -> str:
    """``@font-face`` rules with the bundled OFL fonts embedded as data URIs."""
    css = ("@font-face{font-family:\"Schibsted Grotesk\";font-style:normal;"
           "font-weight:400 900;font-display:swap;src:url(data:font/woff2;base64,"
           f"{_font_b64('schibsted-grotesk.woff2')}) format(\"woff2\")}}")
    if mono:
        css += ("@font-face{font-family:\"JetBrains Mono\";font-style:normal;"
                "font-weight:400 700;font-display:swap;src:url(data:font/woff2;base64,"
                f"{_font_b64('jetbrains-mono.woff2')}) format(\"woff2\")}}")
    return css
