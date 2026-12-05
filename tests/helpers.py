from __future__ import annotations

from pathlib import Path

from hippo_detector.engine import Options, analyze, tag_item
from hippo_detector.evidence import Corpus, Tickets, load_corpus
from hippo_detector.models import Item, Report, Tag
from hippo_detector.rules import load_ruleset

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def item(title: str = "Thing", description: str = "", **kw: object) -> Item:
    return Item(id=str(kw.pop("id", "RM-1")), title=title, row=2, description=description,
                **kw)  # type: ignore[arg-type]


def tag(title: str = "Thing", description: str = "", corpus: Corpus | None = None,
        tickets: Tickets | None = None, competitors: list[str] | None = None,
        **kw: object) -> Tag:
    opts = Options(rules=load_ruleset(None, competitors))
    return tag_item(item(title, description, **kw), opts, corpus, tickets)


def report(items: list[Item], **kw: object) -> Report:
    return analyze(items, Options(), path="roadmap.csv", title="Roadmap", **kw)  # type: ignore[arg-type]


def write_corpus(tmp: Path, files: dict[str, str]) -> Corpus:
    for name, text in files.items():
        p = tmp / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return load_corpus(tmp)
