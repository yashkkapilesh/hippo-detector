"""SVG share card (1200x630): the finding on magenta, the roadmap gel on a light slab.

Self-contained: the bundled sans is embedded as a data URI (the mono only for the lane
letters), there are no external images, and every string is escaped and fitted.
"""

from __future__ import annotations

from html import escape

from ..models import LETTERS, ORIGINS, SHORT, UNKNOWN, Report
from .common import (
    COLORS,
    INK,
    INK_2,
    MAGENTA,
    MONO,
    SANS,
    band_thickness,
    band_width,
    chars_for,
    finding,
    finding_tail,
    fit_headline,
    font_face_css,
    gel_order,
    hero,
    pct,
    plural,
    text_width,
    timeframe_marks,
    truncate,
)

W, H, M = 1200, 630, 64
LEFT_W = 584
SLAB_X, SLAB_Y, SLAB_W, SLAB_H = 680, -8, 456, 538
PAD = 24
LADDER_W = 60
GAP = 8
TRACK_TOP, TRACK_BOTTOM = 140, 390


def _e(text: object) -> str:
    return escape(str(text), quote=True)


def _t(x: float, y: float, text: str, size: int, weight: int = 400, fill: str = INK,
       anchor: str = "start", family: str = "", spacing: str = "") -> str:
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    f = f" font-family='{family}'" if family else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}"{w}{a}{f}{ls} '
            f'fill="{fill}">{_e(text)}</text>')


def _gel(report: Report) -> str:
    s = report.summary
    n = max(1, s.total)
    x0 = SLAB_X + PAD
    inner = SLAB_W - 2 * PAD
    lane_w = (inner - LADDER_W - 6 * GAP) / 6
    out = [f'<rect x="{SLAB_X}" y="{SLAB_Y}" width="{SLAB_W}" height="{SLAB_H}" rx="6" '
           'fill="#FFFFFF"/>']
    order = gel_order(report)
    marks = timeframe_marks(order)
    out.append(_t(x0, 48, "Roadmap gel", 20, 700))
    if marks:
        out.append(_t(x0 + inner, 48, "by timeframe", 18, fill=INK_2, anchor="end"))
    track_h = TRACK_BOTTOM - TRACK_TOP
    row = track_h / n
    # Guides across all lanes where the timeframe changes, labels in the ladder lane.
    for i, label in marks:
        y = TRACK_TOP + i * row
        if i > 0:
            out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + inner}" y2="{y:.1f}" '
                       'stroke="#D4D4D4" stroke-width="1" stroke-dasharray="4 4"/>')
        out.append(_t(x0, y + 20, truncate(label or "No date", chars_for(LADDER_W, 17, 600)), 17,
                      600, fill=INK_2))
    for k, o in enumerate(ORIGINS):
        lx = x0 + LADDER_W + GAP + k * (lane_w + GAP)
        cx = lx + lane_w / 2
        out.append(_t(cx, 94, LETTERS[o], 24, 700, COLORS[o] if o != UNKNOWN else INK_2,
                      "middle", MONO))
        out.append(_t(cx, 118, str(s.counts[o]), 18, 400, INK_2, "middle"))
        out.append(f'<rect x="{lx + lane_w * 0.16:.1f}" y="127" width="{lane_w * 0.68:.1f}" '
                   'height="6" rx="1.5" fill="#2B2B2B"/>')
        out.append(f'<line x1="{cx:.1f}" y1="{TRACK_TOP}" x2="{cx:.1f}" y2="{TRACK_BOTTOM}" '
                   'stroke="#ECECEC" stroke-width="1"/>')
        for i, t in enumerate(order):
            if t.origin != o:
                continue
            h = min(band_thickness(t, report, 4, 10), max(2.0, row * 0.8))
            w = lane_w * band_width(t)
            y = TRACK_TOP + (i + 0.5) * row - h / 2
            fill = COLORS[o]
            extra = ' fill-opacity="0.55"' if t.level == "low" else ""
            if o == UNKNOWN:
                extra = ' fill="url(#hatch)" stroke="#A3A3A3" stroke-width="1"'
                fill = ""
            fill_attr = f' fill="{fill}"' if fill else ""
            out.append(f'<rect x="{cx - w / 2:.1f}" y="{y:.1f}" width="{w:.1f}" '
                       f'height="{h:.1f}" rx="1.5"{fill_attr}{extra}/>')
    # Roadmap DNA: the read (one cell per item) and the sum.
    out.append(f'<line x1="{x0}" y1="408" x2="{x0 + inner}" y2="408" stroke="#E4E4E4"/>')
    out.append(_t(x0, 438, "Roadmap DNA", 20, 700))
    out.append(_t(x0 + inner, 438, "sum by effort" if s.effort_shares else "sum by items", 18,
                  fill=INK_2, anchor="end"))
    weights = [t.item.effort or 1 for t in order] or [1]
    total_w = sum(weights)
    gap = 1.5 if n <= 80 else 0
    x = float(x0)
    usable = inner - gap * (n - 1)
    for t, wt in zip(order, weights, strict=False):
        cw = usable * wt / total_w
        fill = COLORS[t.origin] if t.origin != UNKNOWN else "#D9D9D9"
        out.append(f'<rect x="{x:.1f}" y="452" width="{max(cw, 0.5):.1f}" height="14" '
                   f'fill="{fill}"/>')
        x += cw + gap
    share = s.effort_shares or s.shares
    x = float(x0)
    present = [o for o in ORIGINS if share[o] > 0]
    usable = inner - 2 * (len(present) - 1)
    for o in present:
        cw = usable * share[o] / 100
        fill = COLORS[o] if o != UNKNOWN else "url(#hatch)"
        out.append(f'<rect x="{x:.1f}" y="472" width="{cw:.1f}" height="34" fill="{fill}"/>')
        label = f"{LETTERS[o]} {pct(share[o])}%"
        if text_width(label, 17, 700) + 12 <= cw:
            ink = "#FFFFFF" if o != UNKNOWN else INK
            out.append(_t(x + 8, 495, label, 17, 700, ink))
        elif text_width(LETTERS[o], 17, 700) + 8 <= cw:
            ink = "#FFFFFF" if o != UNKNOWN else INK
            out.append(_t(x + cw / 2, 495, LETTERS[o], 17, 700, ink, "middle"))
        x += cw + 2
    return "".join(out)


def _figure(x: float, value: str, label: str) -> str:
    return (f'<text x="{x}" y="478" font-size="44" font-weight="800" fill="#FFFFFF" '
            f'letter-spacing="-0.5">{_e(value)}</text>'
            f'<text x="{x}" y="506" font-size="20" fill="#FFFFFF">{_e(label)}</text>')


def render_svg(report: Report) -> str:
    s = report.summary
    big = hero(report)
    tail = finding_tail(report)
    size, lines = fit_headline(tail, LEFT_W, (56, 52, 48), 2)
    meta = truncate(f"{report.title or report.path}, {plural(s.total, 'item', 'items')}",
                    chars_for(LEFT_W, 26, 700))
    head_y = 336
    headline = "".join(
        f'<text x="{M}" y="{head_y + i * (size + 4)}" font-size="{size}" font-weight="800" '
        f'fill="#FFFFFF" letter-spacing="-1">{_e(line)}</text>' for i, line in enumerate(lines))
    figs = [(str(s.unbacked_exec), "exec asks, no evidence")]
    if not s.counts["exec"]:
        figs = [(str(s.total), "items, none from execs")]
        figs.append((f"{pct(100 * s.backed / s.total) if s.total else 0}%", "backed by evidence"))
    elif s.effort_shares:
        figs.append((f"{pct(s.effort_shares['exec'])}%", "of effort"))
    else:
        figs.append((f"{pct(100 * s.backed / s.total) if s.total else 0}%", "backed by evidence"))
    figs.append((str(s.counts[UNKNOWN]), "no known origin"))
    figures, rules, x = [], [], float(M)
    for i, (v, lab) in enumerate(figs):
        if i:
            rules.append(f'<line x1="{x - 24:.0f}" y1="440" x2="{x - 24:.0f}" y2="512" '
                         'stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="1.5"/>')
        figures.append(_figure(x, v, lab))
        x += max(text_width(v, 44, 900) * 1.3, text_width(lab, 20, 400)) + 48
    label = f"{finding(report)}: {report.title or report.path}"
    lanes = ", ".join(f"{SHORT[o]} {s.counts[o]}" for o in ORIGINS)
    gel = _gel(report) if s.total else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{_e(label)}">
<title>{_e(label)}</title>
<desc>{_e(lanes)}. Roadmap DNA {_e(s.dna[:200])}</desc>
<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#FFFFFF"/><rect width="2.5" height="6" fill="#A3A3A3"/></pattern></defs>
<style>{font_face_css(mono=True)}</style>
<rect width="{W}" height="{H}" fill="{MAGENTA}"/>
<g font-family='{SANS}'>
<text x="{M}" y="100" font-size="26" font-weight="700" fill="#FFFFFF">{_e(meta)}</text>
<text x="{M}" y="266" font-size="150" font-weight="900" fill="#FFFFFF" letter-spacing="-5">{_e(big)}</text>
{headline}
{''.join(rules)}
{''.join(figures)}
<text x="{M}" y="{H - M + 8}" font-size="20" fill="#FFFFFF"><tspan font-weight="700">hippo-detector</tspan><tspan dx="16">Part of the PM tools family</tspan><tspan dx="16">github.com/yashkkapilesh/hippo-detector</tspan></text>
{gel}
</g>
</svg>
"""
