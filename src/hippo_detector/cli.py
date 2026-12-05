"""Command-line interface: ``hippo-detector roadmap.csv --evidence ./research``."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .badge import badge_markdown
from .engine import Options, analyze
from .evidence import Corpus, Tickets, load_corpus, load_tickets
from .models import EXEC, UNKNOWN, Report
from .redact import Redactor
from .report import FORMATS, render
from .roadmap import load_roadmap, roadmap_title
from .rules import load_ruleset

DEMO_DIR = Path(__file__).parent / "demo"
DEMO_ROADMAP = "roadmap-2027-h1.csv"
DEMO_COMPETITORS = ["Jobber", "ServiceTitan", "Housecall Pro"]

EPILOG = """examples:
  hippo-detector --demo                                  keyless demo on the bundled roadmap
  hippo-detector roadmap.csv                             tag items from roadmap fields alone
  hippo-detector roadmap.csv -e research -t tickets.csv  check against evidence and tickets
  hippo-detector roadmap.csv -e research -f html -o roadmap-dna.html
  hippo-detector roadmap.csv -e research --out-dir hippo-report
  hippo-detector roadmap.csv --fail-over 40              exit 1 if HiPPO share is above 40%

exit codes: 0 ok, 1 gate failed (--fail-over / --max-unbacked / --max-unknown), 2 usage or input
error
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hippo-detector",
        description="Roadmap provenance: tag every roadmap item by where it came from (customer "
                    "evidence, product data, exec request, competitor parity, tech debt or "
                    "unknown), with a confidence and the reason. Deterministic, local, "
                    "stdlib-only. People are reported by role, never by name.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("roadmap", nargs="?", help="roadmap export (.csv or .json)")
    p.add_argument("-e", "--evidence", metavar="DIR",
                   help="evidence folder (.md .txt .csv .json .vtt) whose files mention item IDs")
    p.add_argument("-t", "--tickets", metavar="CSV",
                   help="ticket export with a column linking each ticket to a roadmap item ID")
    p.add_argument("-f", "--format", choices=FORMATS, default="text", help="stdout format")
    p.add_argument("-o", "--output", metavar="FILE", help="write the --format output to FILE")
    p.add_argument("--out-dir", metavar="DIR",
                   help="write HTML, Markdown, JSON, CSV, SVG card, text and badge")
    p.add_argument("--title", help="roadmap name shown in reports (default: from the file name)")
    p.add_argument("--fail-over", type=float, metavar="PCT",
                   help="exit 1 if the HiPPO share is above PCT (0-100)")
    p.add_argument("--fail-metric", choices=("items", "effort"), default="items",
                   help="what --fail-over measures: share of items or of effort (default items)")
    p.add_argument("--max-unbacked", type=int, metavar="N",
                   help="exit 1 if more than N exec requests have no customer or data evidence")
    p.add_argument("--max-unknown", type=int, metavar="N",
                   help="exit 1 if more than N items have no traceable origin")
    p.add_argument("--min-score", type=float, default=1.5, metavar="W",
                   help="signal weight an origin needs to beat Unknown (default 1.5)")
    p.add_argument("--competitors", metavar="LIST", default="",
                   help="comma-separated competitor names to treat as parity cues")
    p.add_argument("--rules", metavar="FILE", help="extra rules JSON (see CONTRIBUTING.md)")
    p.add_argument("--redact", action="store_true",
                   help="also mask emails and phone numbers in every output and LLM payload")
    p.add_argument("--redact-names", metavar="LIST", default="",
                   help="comma-separated names to mask everywhere (implies --redact)")
    p.add_argument("--llm", action="store_true",
                   help="optional BYOK LLM pass on unknown and low-confidence items")
    p.add_argument("--llm-override", action="store_true",
                   help="let LLM suggestions replace tags (never to exec request)")
    p.add_argument("--provider", choices=("auto", "anthropic", "openai", "ollama"),
                   default="auto", help="LLM provider (default: from env vars)")
    p.add_argument("--model", help="LLM model name (or env HIPPO_MODEL)")
    p.add_argument("--demo", action="store_true",
                   help="run on the bundled example roadmap, evidence and tickets (no key needed)")
    p.add_argument("--no-color", action="store_true", help="disable ANSI colours")
    p.add_argument("-q", "--quiet", action="store_true", help="only print errors and gate result")
    p.add_argument("--version", action="version", version=f"hippo-detector {__version__}")
    return p


def _display(path: str | None, demo: bool = False) -> str:
    if not path:
        return ""
    p = Path(path)
    if demo and DEMO_DIR in (p, *p.parents):
        return p.relative_to(DEMO_DIR).as_posix() or "."
    try:
        rel = os.path.relpath(p)
    except ValueError:
        return p.as_posix()
    return Path(rel).as_posix() if not rel.startswith("..") else p.as_posix()


def _write(path: str | Path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _gate(report: Report, args: argparse.Namespace) -> list[str]:
    s = report.summary
    failures = []
    if args.fail_over is not None:
        source = s.effort_shares if args.fail_metric == "effort" and s.effort_shares else s.shares
        value = source[EXEC]
        if value > args.fail_over:
            failures.append(f"HiPPO share {value:.0f}% of {args.fail_metric} > {args.fail_over:g}%")
    if args.max_unbacked is not None and s.unbacked_exec > args.max_unbacked:
        failures.append(f"{s.unbacked_exec} exec requests with no evidence > {args.max_unbacked}")
    if args.max_unknown is not None and s.counts[UNKNOWN] > args.max_unknown:
        failures.append(f"{s.counts[UNKNOWN]} items with no traceable origin > {args.max_unknown}")
    return failures


def write_out_dir(report: Report, out_dir: str) -> None:
    root = Path(out_dir)
    stem = Path(report.path).stem or "roadmap"
    for fmt, ext in (("html", "html"), ("md", "md"), ("json", "json"), ("svg", "svg"),
                     ("csv", "csv"), ("text", "txt")):
        _write(root / f"{stem}.hippo.{ext}", render(report, fmt))
    _write(root / f"{stem}.badge.md", badge_markdown(report.summary.shares[EXEC]) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.redact_names:
        args.redact = True
    if args.llm_override:
        args.llm = True
    competitors = [c for c in args.competitors.split(",") if c.strip()]
    if args.demo:
        args.roadmap = str(DEMO_DIR / DEMO_ROADMAP)
        args.evidence = args.evidence or str(DEMO_DIR / "research")
        args.tickets = args.tickets or str(DEMO_DIR / "tickets.csv")
        competitors = competitors or DEMO_COMPETITORS
    if not args.roadmap:
        parser.print_usage(sys.stderr)
        print("hippo-detector: error: give a roadmap file or try `hippo-detector --demo`",
              file=sys.stderr)
        return 2
    try:
        rules = load_ruleset(args.rules, competitors)
        items = load_roadmap(args.roadmap)
        corpus: Corpus | None = load_corpus(args.evidence) if args.evidence else None
        tickets: Tickets | None = load_tickets(args.tickets) if args.tickets else None
    except (OSError, ValueError) as exc:
        print(f"hippo-detector: error: {exc}", file=sys.stderr)
        return 2
    redactor = Redactor(args.redact, args.redact_names.split(","))
    opts = Options(rules=rules, min_score=args.min_score, redactor=redactor)
    report = analyze(items, opts, corpus, tickets, path=_display(args.roadmap, args.demo),
                     title=args.title or roadmap_title(args.roadmap))
    if corpus is not None:
        report.evidence_dir = _display(args.evidence, args.demo)
    if tickets is not None:
        report.tickets_path = _display(args.tickets, args.demo)
    if args.llm:
        from .llm import LLMError, apply_llm

        try:
            apply_llm(report, args.provider, args.model, args.llm_override,
                      notify=(lambda _m: None) if args.quiet else None)
        except LLMError as exc:
            print(f"hippo-detector: error: {exc}", file=sys.stderr)
            return 2
    for w in report.warnings:
        if not args.quiet:
            print(f"hippo-detector: warning: {w}", file=sys.stderr)

    color = (not args.no_color and not os.environ.get("NO_COLOR") and sys.stdout.isatty()
             and not args.output)
    output = render(report, args.format, color=color)
    if args.output:
        _write(args.output, output)
    elif not args.quiet:
        sys.stdout.write(output)
    if args.out_dir:
        write_out_dir(report, args.out_dir)

    failures = _gate(report, args)
    for msg in failures:
        print(f"hippo-detector: gate failed: {msg}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
