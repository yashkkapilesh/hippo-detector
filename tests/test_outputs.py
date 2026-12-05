import csv
import io
import json
import re

from hippo_detector.badge import badge_url, color_for
from hippo_detector.report import render
from hippo_detector.report.common import (
    figures,
    finding,
    fit_headline,
    gel_order,
    timeframe_rank,
    truncate,
    wrap,
)

from helpers import item, report

XSS = '<script>alert(1)</script> "<img src=x onerror=alert(1)>"'


def sample():
    return report([
        item("AI copilot", "The CEO asked for it.", id="RM-1", timeframe="Later", effort=8),
        item("Offline mode", "Customers keep asking.", id="RM-2", timeframe="Now", effort=5),
        item("Dark mode", id="RM-3", timeframe="Next", effort=1),
        item("Parity", "Competitors already ship it, table stakes.", id="RM-4", timeframe="Now",
             effort=3),
    ])


def test_finding_variants():
    assert finding(sample()) == "25% of this roadmap came from exec requests"
    cust = report([item("A", "Customers keep asking.", id="A"),
                   item("B", "Customers asked.", id="B"), item("C", id="C")])
    assert finding(cust) == "67% of this roadmap came from customer evidence"
    assert finding(report([])) == "No roadmap items to check"
    allx = report([item("A", "The CEO asked.", id="A")])
    assert finding(allx) == "All of this roadmap came from exec requests"


def test_exec_leads_when_large_even_if_not_largest():
    r = report([item("A", "The CEO asked.", id="A"), item("B", "The CTO wants it.", id="B"),
                item("C", "Customers asked.", id="C"), item("D", "Customers asked.", id="D"),
                item("E", "Customers asked.", id="E")])
    assert finding(r).startswith("40% of this roadmap came from exec requests")


def test_figures_are_three_or_four():
    assert 3 <= len(figures(sample())) <= 4


def test_html_is_escaped_has_csp_and_no_script():
    html = render(report([item(XSS, XSS, id="RM-<b>")]), "html")
    assert "<script>alert" not in html and "<img src=x" not in html
    assert "RM-&lt;b&gt;" in html and "RM-<b>" not in html
    assert "default-src 'none'" in html and "font-src data:" in html
    assert "script-src" not in html
    assert "@font-face" in html and "Part of the PM tools family" in html


def test_html_supports_dark_mode_and_links_bands_to_rows():
    html = render(sample(), "html")
    assert "prefers-color-scheme:dark" in html and "data-theme=dark" in html
    ids = re.findall(r'<tr id="([^"]+)"', html)
    for anchor in ids:
        assert f'href="#{anchor}"' in html


def test_svg_card_is_full_size_escaped_and_self_contained():
    svg = render(report([item(XSS, id="X-1")], ), "svg")
    assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" '
                          'viewBox="0 0 1200 630"')
    assert "<script" not in svg and "<img" not in svg
    assert "href=" not in svg and "http://" not in svg.replace("http://www.w3.org/2000/svg", "")
    assert '<rect width="1200" height="630"' in svg


def test_svg_renders_empty_roadmap():
    svg = render(report([]), "svg")
    assert "No roadmap items" in svg or "roadmap" in svg


def test_text_fits_80_columns_and_has_no_ansi_by_default():
    long = item("A " * 80, "The CEO asked for " + "very " * 50 + "much.", id="RM-1")
    r = report([long, item("B", id="B", timeframe="Now")])
    r.path = "a/very/long/path/" * 10 + "roadmap.csv"
    out = render(r, "text")
    assert max(len(line) for line in out.splitlines()) <= 80
    assert "\033[" not in out


def test_text_colour_when_asked():
    out = render(sample(), "text", color=True)
    assert "\033[1;38;5;164m25%" in out


def test_markdown_and_json():
    r = sample()
    md = render(r, "md")
    assert md.startswith("# 25% of this roadmap") and "| Origin | Items |" in md
    data = json.loads(render(r, "json"))
    assert data["summary"]["items"] == 4 and data["summary"]["dna"] == "HCUP"
    assert data["items"][0]["origin"] == "exec" and data["items"][0]["unbacked_exec"]


def test_csv_neutralises_formula_injection():
    r = report([item("=HYPERLINK(\"http://x\")", id="+1")])
    rows = list(csv.reader(io.StringIO(render(r, "csv"))))
    assert rows[0][:5] == ["id", "title", "timeframe", "effort", "origin"]
    assert rows[1][0] == "'+1" and rows[1][1].startswith("'=")


def test_badge():
    assert badge_url(38) == "https://img.shields.io/badge/Roadmap%20DNA-38%25%20HiPPO-orange"
    assert color_for(10) == "brightgreen" and color_for(70) == "red"
    assert render(sample(), "badge").startswith("![Roadmap DNA: 25% HiPPO]")


def test_text_fitting_helpers():
    assert truncate("a  b   c", 10) == "a b c"
    assert truncate("abcdefghij", 5) == "abcd…"
    lines = wrap("one two three four five six seven", 9, 2)
    assert len(lines) == 2 and lines[-1].endswith("…")
    size, lines = fit_headline("of this roadmap came from exec requests", 584, (56, 52, 48), 2)
    assert size in (52, 48) and len(lines) == 2
    size, lines = fit_headline("x " * 200, 584, (56, 52, 48), 2)
    assert size == 48 and lines[-1].endswith("…")


def test_timeframe_ordering_for_the_gel():
    assert timeframe_rank("Now") < timeframe_rank("Next") < timeframe_rank("Later")
    assert timeframe_rank("Q1 2027") < timeframe_rank("Q3 2027") < timeframe_rank("Q1 2028")
    assert [t.item.id for t in gel_order(sample())] == ["RM-2", "RM-4", "RM-3", "RM-1"]


def test_gel_bands_never_overlap_on_long_roadmaps():
    items = [item(f"Item {i}", "Customers keep asking.", id=f"R-{i}", effort=1 + i % 13)
             for i in range(200)]
    html = render(report(items), "html")
    heights = [float(h) for h in re.findall(r'class="band[^"]*"[^>]*height:([\d.]+)px', html)]
    assert len(heights) == 200 and max(heights) <= 480 / 200 * 0.8 + 2


def test_card_without_exec_requests_leads_with_the_largest_origin():
    r = report([item("A", "Customers keep asking.", id="A"), item("B", id="B")])
    svg = render(r, "svg")
    assert "none from execs" in svg and "came from customer evidence" in svg
