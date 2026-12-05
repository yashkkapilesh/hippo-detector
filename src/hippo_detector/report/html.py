"""Self-contained HTML report (no JavaScript, strict CSP).

Layout: a magenta field holding the finding, the key figures and the roadmap gel (one lane per
origin, one band per item, the Roadmap DNA read and its sum underneath). Then, on white, what
to look at first grouped by meaning, every item as a table, how origins are decided, the
badge snippet and the family footer.
"""

from __future__ import annotations

from html import escape

from .. import __version__
from ..badge import badge_markdown, badge_url
from ..models import (
    COMPETITOR,
    EXEC,
    LABELS,
    LETTERS,
    ORIGINS,
    SHORT,
    UNKNOWN,
    Report,
    Tag,
)
from .common import (
    COLORS,
    MAGENTA,
    MAGENTA_DEEP,
    MONO,
    SANS,
    TEXT_DARK,
    TEXT_LIGHT,
    backing_note,
    band_thickness,
    band_width,
    context,
    figures,
    finding,
    font_face_css,
    gel_order,
    item_title,
    pct,
    plural,
    timeframe_marks,
    why,
)
from .presentation import enhance_report

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"
REPO = "github.com/yashkkapilesh/hippo-detector"
MAX_READ_LETTERS = 60  # above this many items the read strip drops its letters

LIGHT = {
    "paper": "#FFFFFF", "ink": "#111111", "ink-2": "#555555", "rule": "#E4E4E4",
    "field": MAGENTA, "field-ink": "#FFFFFF", "field-rule": "rgba(255,255,255,.5)",
    "gel": "#FFFFFF", "gel-ink": "#111111", "gel-ink-2": "#555555", "gel-rule": "#E4E4E4",
    "well": "#2B2B2B", "ladder": "#B5B5B5", "panel": "#FAFAFA", "focus": "#111111",
    **{f"o-{o}": COLORS[o] for o in ORIGINS},
    **{f"t-{o}": TEXT_LIGHT[o] for o in ORIGINS},
}
DARK = {
    "paper": "#121212", "ink": "#F2F2F2", "ink-2": "#B8B8B8", "rule": "#2E2E2E",
    "field": MAGENTA_DEEP, "field-ink": "#FFFFFF", "field-rule": "rgba(255,255,255,.4)",
    "gel": "#F5F2F5", "gel-ink": "#111111", "gel-ink-2": "#555555", "gel-rule": "#DDD6DD",
    "panel": "#1A1A1A", "focus": "#F2F2F2",
    **{f"t-{o}": TEXT_DARK[o] for o in ORIGINS},
}

GROUPS = (
    ("unbacked", "Exec requests with nothing behind them",
     "Before committing, find customer quotes, a ticket trail or a metric this should move. If "
     "it is a deliberate strategic bet, say so on the roadmap and give it a success metric and "
     "a review date."),
    ("unknown", "Items with no traceable origin",
     "Add a source, link the research or tickets behind it, or cut it. An item nobody can trace "
     "is hard to defend and easy to keep forever."),
    ("parity", "Competitor parity with no customer pull",
     "Ask sales for the deals this would have won and check lost-deal notes. Parity is a fine "
     "reason when buyers are asking for it."),
    ("broken", "Evidence references that point nowhere",
     "Fix the file name in the evidence column, or add the file to the evidence folder."),
)


def e(text: object) -> str:
    return escape(str(text), quote=True)


def _vars(tokens: dict[str, str]) -> str:
    return ";".join(f"--{k}:{v}" for k, v in tokens.items())


def _anchor(tag: Tag) -> str:
    """A safe fragment id for an item."""
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in tag.item.id)
    return f"i-{safe}-{tag.item.row}"


def _css() -> str:
    dark = _vars(DARK)
    lanes = "".join(f".o-{o}{{--o:var(--o-{o});--t:var(--t-{o});--gt:{TEXT_LIGHT[o]}}}"
                    for o in ORIGINS)
    return font_face_css() + f"""
:root{{{_vars(LIGHT)};color-scheme:light}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{{dark};color-scheme:dark}}}}
:root[data-theme=dark]{{{dark};color-scheme:dark}}
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%;text-size-adjust:100%}}
body{{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.55 {SANS};
-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}}
a:focus-visible{{outline:2px solid var(--focus);outline-offset:2px;border-radius:2px}}
.mono,code{{font-family:{MONO};font-size:13px}}
.wrap{{width:min(1120px,100% - 2*max(5vw,16px));margin-inline:auto}}
.skip{{position:absolute;left:-9999px}}.skip:focus{{left:16px;top:16px;background:var(--paper);
color:var(--ink);padding:8px 12px;z-index:9}}
h1,h2,h3{{margin:0}}
h2{{font-size:24px;line-height:1.25;font-weight:700;letter-spacing:-.01em}}
h3{{font-size:16px;line-height:1.4;font-weight:700}}
p{{margin:0}}
.small{{font-size:13px;line-height:1.5;color:var(--ink-2)}}
{lanes}

/* The field: finding, figures and the gel on flat magenta. */
.field{{background:var(--field);color:var(--field-ink);padding:56px 0 72px}}
.meta{{font-size:13px;overflow-wrap:anywhere}}
.meta .mono{{font-size:13px}}
h1{{font-size:52px;line-height:1.05;letter-spacing:-.02em;font-weight:800;margin:12px 0 16px;
max-width:22ch;text-wrap:balance}}
.context{{max-width:64ch}}
.figures{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 32px;margin:32px 0 0}}
.figures div{{display:flex;flex-direction:column-reverse;justify-content:flex-end;
padding:16px 0 4px;border-top:1px solid var(--field-rule);min-width:0}}
.figures dd{{margin:0;font-size:52px;line-height:1;font-weight:800;letter-spacing:-.02em;
font-variant-numeric:tabular-nums}}
.figures dd small{{font-size:24px;font-weight:700;letter-spacing:0}}
.figures dt{{font-size:13px;margin-top:8px;max-width:24ch}}

/* The gel: a light slab with one lane per origin and one band per roadmap item. */
.gel{{margin:40px 0 0;background:var(--gel);color:var(--gel-ink);border-radius:6px;
padding:28px 32px 32px}}
.gel-cap{{display:flex;flex-wrap:wrap;gap:4px 24px;align-items:baseline;justify-content:space-between;
font-size:13px;color:var(--gel-ink-2)}}
.gel-cap b{{font-size:16px;color:var(--gel-ink);font-weight:700}}
.lanes{{display:grid;grid-template-columns:88px repeat(6,minmax(0,1fr));gap:0 12px;margin-top:20px}}
.lane{{min-width:0}}
.lh{{display:flex;align-items:baseline;gap:8px;height:44px;padding-bottom:8px;overflow:hidden;
border-bottom:1px solid var(--gel-rule)}}
.lh .l{{font:700 24px/1 {MONO};color:var(--gt,var(--gel-ink))}}
.lh .lab{{font-size:13px;font-weight:600;line-height:1.25;min-width:0}}
.lh .c{{margin-left:auto;font-size:13px;color:var(--gel-ink-2);font-variant-numeric:tabular-nums}}
.ladder .lh{{color:var(--gel-ink-2)}}
.well{{height:6px;margin:12px 18% 0;background:var(--well);border-radius:2px}}
.ladder .well{{background:none}}
.track{{position:relative;height:clamp(220px,calc(var(--n) * 14px),480px);margin-top:4px}}
.lane:not(.ladder) .track{{background:linear-gradient(var(--gel-rule),var(--gel-rule)) center/1px 100% no-repeat}}
.guide{{position:absolute;left:0;right:0;border-top:1px dashed var(--gel-rule)}}
.lane:not(:last-child) .guide{{right:-12px}}
.mark{{position:absolute;left:0;right:0;font-size:13px;line-height:1.2;color:var(--gel-ink-2);
padding-top:6px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}}
.mark b{{color:var(--gel-ink);font-weight:600}}
.band{{position:absolute;left:50%;transform:translate(-50%,-50%);background:var(--o);
border-radius:2px;min-height:3px}}
.band:hover{{outline:2px solid var(--gel-ink);outline-offset:1px}}
.band:focus-visible{{outline:2px solid #111;outline-offset:2px}}
.o-unknown .band{{background:repeating-linear-gradient(135deg,var(--o) 0 3px,transparent 3px 6px);
box-shadow:inset 0 0 0 1px var(--o)}}
.band.weak{{opacity:.55}}
.empty-lane{{position:absolute;top:24px;left:0;right:0;text-align:center;font-size:13px;
color:var(--gel-ink-2)}}

.dna{{margin-top:28px;padding-top:20px;border-top:1px solid var(--gel-rule)}}
.dna-row{{display:grid;grid-template-columns:88px minmax(0,1fr);gap:12px;align-items:center;
margin-top:12px}}
.dna-row>span{{font-size:13px;color:var(--gel-ink-2)}}
.read,.sum{{display:flex;list-style:none;margin:0;padding:0;gap:2px;min-width:0}}
.read li{{background:var(--o);color:#fff;font:700 13px/28px {MONO};text-align:center;min-width:0;
overflow:hidden;border-radius:2px}}
.read li.o-unknown{{background:#E2E2E2;color:#333}}
.read.tight li{{font-size:0;line-height:20px}}
.sum li{{background:var(--o);height:28px;min-width:0;border-radius:2px}}
.sum li.o-unknown{{background:repeating-linear-gradient(135deg,var(--o) 0 3px,#fff 3px 6px)}}
.key{{list-style:none;margin:20px 0 0;padding:0;display:grid;
grid-template-columns:repeat(6,minmax(0,1fr));gap:12px 12px}}
.key li{{font-size:13px;color:var(--gel-ink-2);border-top:3px solid var(--o);padding-top:8px;
min-width:0}}
.key b{{display:block;color:var(--gel-ink);font-size:16px;font-weight:700}}
.key .p{{display:block;font-size:24px;font-weight:800;color:var(--gel-ink);line-height:1.2;
font-variant-numeric:tabular-nums}}

/* Details on white. */
main section{{padding:64px 0 0}}
.lead{{max-width:70ch;margin-top:8px;color:var(--ink-2)}}
.group{{margin-top:32px}}
.group h3 span{{font-weight:400;color:var(--ink-2)}}
.group .fix{{max-width:70ch;margin-top:4px;color:var(--ink-2)}}
.group .fix b{{color:var(--ink);font-weight:600}}
.items{{list-style:none;margin:12px 0 0;padding:0}}
.items li{{display:grid;grid-template-columns:64px minmax(0,1fr);column-gap:16px;padding:14px 0;
border-top:1px solid var(--rule)}}
.items li:last-child{{border-bottom:1px solid var(--rule)}}
.items .ref{{padding-top:3px;overflow-wrap:anywhere}}
.items .t{{font-weight:600}}
.items .why{{margin-top:2px;color:var(--ink-2);font-size:13px;max-width:80ch}}
.ok{{margin-top:16px;max-width:70ch}}
@media (min-width:1000px){{
 .items.two{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:48px;
  border-bottom:1px solid var(--rule)}}
 .items.two li:last-child{{border-bottom:0}}
}}
.scroll{{overflow-x:auto;margin-top:24px}}
table{{border-collapse:collapse;width:100%;font-size:13px;line-height:1.45}}
th,td{{text-align:left;padding:10px 16px 10px 0;border-bottom:1px solid var(--rule);vertical-align:top}}
th{{font-weight:600;color:var(--ink-2);border-bottom-color:var(--ink)}}
td.num,th.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
td.item{{font-size:16px;min-width:22ch}}
td.item small{{display:block;font-size:13px;color:var(--ink-2);margin-top:2px}}
td.mono{{white-space:nowrap}}
td.why{{min-width:28ch;color:var(--ink-2)}}
.tag{{font-weight:600;color:var(--t);white-space:nowrap}}
.tag i{{display:inline-block;width:10px;height:10px;margin-right:6px;background:var(--o);
border-radius:2px;vertical-align:-1px}}
tr:target td{{background:var(--panel)}}
.snippet{{display:block;margin-top:16px;padding:12px 16px;background:var(--panel);
border:1px solid var(--rule);overflow-x:auto;white-space:pre}}
.llm{{margin-top:24px;max-width:70ch}}
footer{{margin-top:96px;padding:24px 0 48px;border-top:1px solid var(--rule)}}
.lockup{{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;align-items:baseline}}
.lockup b{{font-weight:700}}
.lockup a{{color:var(--ink-2)}}
footer .small{{margin-top:8px;max-width:70ch}}

@media (max-width:1000px){{
 .lh{{flex-direction:column;align-items:center;gap:4px;text-align:center;height:84px}}
 .lh .c{{margin:0}}
 .ladder .lh{{align-items:flex-start}}
}}
@media (max-width:900px){{
 .figures{{grid-template-columns:repeat(2,minmax(0,1fr));max-width:560px}}
 .key{{grid-template-columns:repeat(3,minmax(0,1fr))}}
}}
@media (max-width:640px){{
 .field{{padding:40px 0 48px}}
 h1{{font-size:44px}}
 .figures{{gap:0 16px}}
 .figures dd{{font-size:44px}}
 .gel{{padding:20px 14px 20px;margin-top:40px}}
 .lanes{{grid-template-columns:44px repeat(6,minmax(0,1fr));gap:0 6px}}
 .lane:not(:last-child) .guide{{right:-6px}}
 .lh .lab{{display:none}}
 .lh{{height:64px}}
 .mark{{font-size:13px}}
 .dna-row{{grid-template-columns:minmax(0,1fr);gap:6px}}
 .read li{{font-size:0;line-height:20px}}
 .key{{grid-template-columns:repeat(2,minmax(0,1fr))}}
 .items li{{grid-template-columns:minmax(0,1fr)}}
 .all thead{{display:none}}
 .all tr{{display:grid;grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:
  "id origin conf" "item item item" "meta meta meta" "why why why";gap:4px 12px;padding:14px 0;
  border-bottom:1px solid var(--rule)}}
 .all td{{border:0;padding:0;min-width:0}}
 .all .id{{grid-area:id}}.all .origin{{grid-area:origin}}.all .conf{{grid-area:conf}}
 .all .item{{grid-area:item;min-width:0}}.all .why{{grid-area:why;min-width:0}}
 .all .when,.all .ev{{grid-row:3;color:var(--ink-2)}}
 .all .when{{grid-column:1}}.all .ev{{grid-column:2 / 4}}
 .all .when:empty{{display:none}}
 .all .ev::before{{content:"Evidence: "}}
 .all .conf:not(:empty)::after{{content:" confidence";color:var(--ink-2)}}
 .items .ref{{padding:0 0 4px}}
}}
@media print{{.field,.gel{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
"""


# --------------------------------------------------------------------------- field


def _figures(report: Report) -> str:
    items = []
    for value, unit, label in figures(report):
        unit_html = f"<small>{e(unit)}</small>" if unit else ""
        items.append(f"<div><dt>{e(label)}</dt><dd>{e(value)}{unit_html}</dd></div>")
    return '<dl class="figures">' + "".join(items) + "</dl>"


def _meta(report: Report) -> str:
    parts = [f'Provenance check of <span class="mono">{e(report.path)}</span>']
    checked = []
    if report.evidence_dir:
        checked.append(f'<span class="mono">{e(report.evidence_dir)}</span> '
                       f"({plural(report.evidence_files, 'file', 'files').replace(' ', '&nbsp;')})")
    if report.tickets_path:
        checked.append(f'<span class="mono">{e(report.tickets_path)}</span> '
                       f"({plural(report.tickets, 'ticket', 'tickets').replace(' ', '&nbsp;')})")
    if checked:
        parts.append(" against " + " and ".join(checked))
    else:
        parts.append(", roadmap fields only")
    return "".join(parts)


def _gel(report: Report) -> str:
    s = report.summary
    n = max(1, s.total)
    order = gel_order(report)
    marks = timeframe_marks(order)
    row_px = min(480, max(220, n * 14)) / n  # mirrors the .track height clamp in CSS
    guides = "".join(f'<i class="guide" style="top:{100 * i / n:.3f}%"></i>'
                     for i, _ in marks if i > 0)
    ladder_marks = "".join(
        f'<span class="mark" style="top:{100 * i / n:.3f}%"><b>{e(label or "No date")}</b></span>'
        for i, label in marks)
    lanes = [f'<div class="lane ladder" aria-hidden="true"><div class="lh"><span class="lab">'
             f'{"When" if marks else "Order"}</span></div><div class="well"></div>'
             f'<div class="track">{guides}{ladder_marks}</div></div>']
    for o in ORIGINS:
        bands = []
        for i, t in enumerate(order):
            if t.origin != o:
                continue
            h = min(band_thickness(t, report, 4, 12), max(2.0, row_px * 0.8))
            w = band_width(t) * 100
            weak = " weak" if t.origin != UNKNOWN and t.level == "low" else ""
            conf = "" if o == UNKNOWN else f", {t.confidence}% confidence"
            label = f"{t.item.id}: {item_title(t)} ({SHORT[o]}{conf})"
            bands.append(f'<a class="band{weak}" href="#{_anchor(t)}" '
                         f'style="top:{100 * (i + 0.5) / n:.3f}%;height:{h:.1f}px;width:{w:.0f}%" '
                         f'title="{e(label)}" aria-label="{e(label)}"></a>')
        empty = "" if bands else '<span class="empty-lane">none</span>'
        lanes.append(
            f'<div class="lane o-{o}"><div class="lh"><span class="l">{LETTERS[o]}</span>'
            f'<span class="lab">{e(SHORT[o])}</span><span class="c">{s.counts[o]}</span></div>'
            f'<div class="well"></div><div class="track">{guides}{"".join(bands)}{empty}</div>'
            "</div>")
    tight = " tight" if s.total > MAX_READ_LETTERS else ""
    read = "".join(
        f'<li class="o-{t.origin}" style="flex:{(t.item.effort or 1):g} 1 0" '
        f'title="{e(t.item.id)}: {e(item_title(t))}">{LETTERS[t.origin]}</li>'
        for t in order)
    weight = s.effort_shares or s.shares
    summed = "".join(f'<li class="o-{o}" style="flex:{weight[o]:.3f} 1 0" '
                     f'title="{e(LABELS[o])}: {pct(weight[o])}%"></li>'
                     for o in ORIGINS if weight[o] > 0)
    key = []
    for o in ORIGINS:
        eff = (f", {pct(s.effort_shares[o])}% of effort" if s.effort_shares else "")
        key.append(f'<li class="o-{o}"><b>{e(SHORT[o])}</b><span class="p">'
                   f'{pct(s.shares[o])}%</span>{plural(s.counts[o], "item", "items")}{eff}</li>')
    order_note = "by timeframe, then roadmap order" if marks else "in roadmap order"
    sum_label = "Sum by effort" if s.effort_shares else "Sum by items"
    thickness = "band thickness is effort, " if s.effort_shares else ""
    aria = (f"Roadmap gel: {', '.join(f'{SHORT[o]} {s.counts[o]}' for o in ORIGINS)}. "
            f"Roadmap DNA read {s.dna}.")
    return f"""<figure class="gel" aria-label="{e(aria)}" style="--n:{n}">
<figcaption class="gel-cap"><b>Roadmap gel</b><span>{plural(s.total, "item", "items")}, top to bottom
{order_note}. One lane per origin; {thickness}band width is confidence.</span></figcaption>
<div class="lanes">{"".join(lanes)}</div>
<div class="dna">
<div class="gel-cap"><b>Roadmap DNA</b><span>One letter per item in the same order, then the
sum.</span></div>
<div class="dna-row"><span>Read</span><ol class="read{tight}">{read}</ol></div>
<div class="dna-row"><span>{sum_label}</span><ol class="sum">{summed}</ol></div>
<ul class="key">{"".join(key)}</ul>
</div>
</figure>"""


# --------------------------------------------------------------------------- details


def _group_tags(report: Report, key: str) -> list[Tag]:
    if key == "unbacked":
        return [t for t in report.tags if t.unbacked_exec]
    if key == "unknown":
        return [t for t in report.tags if t.origin == UNKNOWN]
    if key == "parity":
        return [t for t in report.tags if t.origin == COMPETITOR and not t.backed]
    return [t for t in report.tags if t.broken_refs]


def _item_li(t: Tag, key: str) -> str:
    if key == "broken":
        detail = "Not found: " + ", ".join(f'<span class="mono">{e(r)}</span>'
                                           for r in t.broken_refs)
    else:
        detail = e(" ".join(why(t)))
    return (f'<li><a class="ref mono" href="#{_anchor(t)}">{e(t.item.id)}</a><div>'
            f'<p class="t">{e(item_title(t))}</p><p class="why">{detail}</p></div></li>')


def _look_first(report: Report) -> str:
    out = []
    for key, title, fix in GROUPS:
        tags = _group_tags(report, key)
        if not tags:
            continue
        cols = " two" if len(tags) >= 4 else ""
        out.append(f'<div class="group"><h3>{e(title)} <span>{len(tags)}</span></h3>'
                   f'<p class="fix"><b>Next step:</b> {e(fix)}</p><ol class="items{cols}">'
                   + "".join(_item_li(t, key) for t in tags) + "</ol></div>")
    backed = [t for t in report.tags if t.origin == EXEC and t.backed]
    if backed:
        out.append('<div class="group"><h3>Exec requests with evidence behind them '
                   f'<span>{len(backed)}</span></h3><p class="fix">An exec asked, and customers '
                   'or data agree. Nothing to fix; keep the evidence linked.</p><ol class="items">'
                   + "".join(
                       f'<li><a class="ref mono" href="#{_anchor(t)}">{e(t.item.id)}</a><div>'
                       f'<p class="t">{e(item_title(t))}</p><p class="why">'
                       f'{e(backing_note(t))}</p></div></li>' for t in backed) + "</ol></div>")
    if not out:
        return ('<p class="ok">Nothing to flag: every item has a traceable origin and no exec '
                'request is missing evidence.</p>')
    return "".join(out)


def _table(report: Report) -> str:
    rows = []
    for t in report.tags:
        conf = "" if t.origin == UNKNOWN else str(t.confidence)
        evidence = "yes" if t.backed else "no"
        note = backing_note(t)
        small = f"<small>{e(note)}</small>" if note else ""
        rows.append(
            f'<tr id="{_anchor(t)}" class="o-{t.origin}"><td class="mono id">{e(t.item.id)}</td>'
            f'<td class="item">{e(item_title(t))}{small}</td>'
            f'<td class="when">{e(t.item.timeframe)}</td>'
            f'<td class="origin"><span class="tag"><i></i>{e(SHORT[t.origin])}</span></td>'
            f'<td class="num conf">{conf}</td><td class="ev">{evidence}</td>'
            f'<td class="why">{e(" ".join(why(t, 3)))}</td></tr>')
    return ('<div class="scroll"><table class="all"><thead><tr><th>ID</th><th>Item</th><th>When</th>'
            '<th>Origin</th><th class="num">Confidence</th><th>Evidence</th><th>Why</th></tr>'
            "</thead><tbody>" + "".join(rows) + "</tbody></table></div>")


RUBRIC = (
    ("Source or requester column", "Names an exec role (CEO, VP, founder, board)", EXEC, "3"),
    ("Item text", "“The CEO asked”, “per the CMO”, “leadership offsite”",
     EXEC, "2.5 to 3"),
    ("Item text", "“Per Marcus”: a named person, reported as “a named person”",
     EXEC, "2"),
    ("Evidence folder", "Customer quotes or notes that mention the item ID", "customer",
     "1 to 4"),
    ("Ticket export", "Support tickets linked to the item", "customer", "1.5 to 4"),
    ("Votes column", "Customer requests or votes recorded", "customer", "1.7 to 4"),
    ("Item text", "“Customers keep asking”, interviews, NPS, quotes", "customer",
     "1.5 to 2"),
    ("Evidence folder", "Metric write-ups or experiments that mention the item", "data",
     "1.5 to 3"),
    ("Item text", "Funnel, retention, experiment, holdout, measured change", "data", "1 to 2"),
    ("Item text", "Parity, table stakes, “Jobber has this”", COMPETITOR, "2 to 2.5"),
    ("Item text", "Refactor, migration, end of life, incidents, p95", "techdebt", "2"),
)


def _rubric() -> str:
    rows = "".join(
        f'<tr class="o-{o}"><td>{e(where)}</td><td>{e(what)}</td><td><span class="tag"><i></i>'
        f'{e(SHORT[o])}</span></td><td class="num">{e(w)}</td></tr>' for where, what, o, w in RUBRIC)
    return ('<div class="scroll"><table><thead><tr><th>Where</th><th>Signal</th><th>Origin</th>'
            f'<th class="num">Weight</th></tr></thead><tbody>{rows}</tbody></table></div>')


@enhance_report
def render_html(report: Report) -> str:
    s = report.summary
    title = finding(report)
    llm = f'<p class="llm small">{e(report.llm_note)}</p>' if report.llm_note else ""
    body = ""
    if s.total:
        body = f"""<main class="wrap" id="details">
<section aria-labelledby="first">
<h2 id="first">What to look at first</h2>
<p class="lead">Grouped by what to do next. IDs link to the full row below. People are named by
role only.</p>
{_look_first(report)}
{llm}
</section>
<section aria-labelledby="all">
<h2 id="all">Every item</h2>
<p class="lead">In roadmap order. Confidence is how clearly one origin beats the others (0 to
100). Evidence is yes when customers or data back the item, whatever its origin.</p>
{_table(report)}
</section>
<section aria-labelledby="how">
<h2 id="how">How origins are decided</h2>
<p class="lead">Every signal adds its weight to one origin. The strongest origin wins when it
reaches 1.5; below that the item is Unknown. Ties never go to exec requests. Same file, same
tags, every time.</p>
{_rubric()}
</section>
<section aria-labelledby="badge">
<h2 id="badge">Badge</h2>
<p class="lead">Paste this at the top of the roadmap doc so reviewers see its make-up first.</p>
<code class="snippet">{e(badge_markdown(s.shares[EXEC]))}</code>
<p class="small" style="margin-top:8px;overflow-wrap:anywhere">Image URL:
<span class="mono">{e(badge_url(s.shares[EXEC]))}</span></p>
</section>
</main>"""
    gel = _gel(report) if s.total else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<title>{e(title)}: {e(report.title or report.path)}</title>
<style>{_css()}</style>
</head>
<body>
<a class="skip" href="#details">Skip to the details</a>
<div class="field">
<div class="wrap">
<header class="lede">
<div>
<p class="meta">{_meta(report)}</p>
<h1>{e(title)}</h1>
<p class="context">{e(context(report))}</p>
</div>
{_figures(report)}
</header>
{gel}
</div>
</div>
{body}
<footer class="wrap">
<p class="lockup"><b>hippo-detector</b><span>Part of the PM tools family</span>
<a href="https://{REPO}">{REPO}</a></p>
<p class="small">Generated locally by hippo-detector {e(__version__)} with deterministic rules:
same roadmap, same tags. This file has no JavaScript and loads nothing from the network.</p>
</footer>
</body>
</html>
"""
