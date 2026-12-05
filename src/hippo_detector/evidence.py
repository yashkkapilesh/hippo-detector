"""Evidence folder and ticket export loading.

An evidence folder holds interview notes, call transcripts, survey exports, metric write-ups
and competitor teardowns (.md .txt .csv .json .vtt). Each file is split into passages with
line numbers. A passage counts for a roadmap item when it mentions the item's ID (for example
``RM-07``). Files are classified by name into customer, data or competitor evidence.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import COMPETITOR, CUSTOMER, DATA

EVIDENCE_EXTS = {".md", ".markdown", ".txt", ".csv", ".json", ".vtt", ".srt"}
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 50 * 1024 * 1024
MAX_FILES = 5000

KIND_PATTERNS = (
    (COMPETITOR, re.compile(r"compet|teardown|battle ?card|market|analyst|rfp|win[-_ ]?loss",
                            re.I)),
    (CUSTOMER, re.compile(r"interview|call|transcript|feedback|survey|nps|ticket|support|review|"
                          r"voc|quote|customer|research|insight|request|forum|community|churn",
                          re.I)),
    (DATA, re.compile(r"metric|analytics|experiment|funnel|dashboard|cohort|query|data|kpi|"
                      r"retention|usage|telemetry|ab[-_]?test", re.I)),
)
QUOTE = re.compile(r"^\s*>|[“\"][^”\"]{12,}[”\"]")


@dataclass
class Passage:
    file: str
    line: int
    text: str


@dataclass
class EvidenceFile:
    path: str  # relative to the evidence folder, posix
    kind: str  # customer | data | competitor
    passages: list[Passage] = field(default_factory=list)


@dataclass
class Corpus:
    root: str = ""
    files: list[EvidenceFile] = field(default_factory=list)

    def find(self, ref: str) -> EvidenceFile | None:
        """Resolve an evidence reference by relative path or bare file name."""
        ref = ref.strip().strip("./").lower()
        if not ref:
            return None
        for f in self.files:
            if f.path.lower() == ref:
                return f
        for f in self.files:
            if Path(f.path).name.lower() == Path(ref).name.lower():
                return f
        return None


def classify(name: str, ext: str) -> str:
    for kind, pattern in KIND_PATTERNS:
        if pattern.search(name):
            return kind
    return DATA if ext == ".csv" else CUSTOMER


def is_quote(text: str) -> bool:
    return bool(QUOTE.search(text))


def _passages_text(rel: str, text: str) -> list[Passage]:
    """Paragraphs (blank-line separated), keeping the first line number of each."""
    out: list[Passage] = []
    buf: list[str] = []
    start = 1
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip():
            if not buf:
                start = n
            buf.append(line.strip())
        elif buf:
            out.append(Passage(rel, start, " ".join(buf)))
            buf = []
    if buf:
        out.append(Passage(rel, start, " ".join(buf)))
    return out


def _passages_lines(rel: str, text: str) -> list[Passage]:
    return [Passage(rel, n, line.strip()) for n, line in enumerate(text.splitlines(), 1)
            if line.strip()]


def _flatten(obj: Any, depth: int = 0) -> str:
    if depth > 6:
        return ""
    if isinstance(obj, dict):
        return " ".join(_flatten(v, depth + 1) for v in list(obj.values())[:200])
    if isinstance(obj, list):
        return " ".join(_flatten(v, depth + 1) for v in obj[:200])
    return str(obj)[:2000] if obj is not None else ""


def _passages_json(rel: str, text: str) -> list[Passage]:
    try:
        data = json.loads(text)
    except ValueError:
        return _passages_lines(rel, text)
    records = data if isinstance(data, list) else [data]
    return [Passage(rel, i + 1, _flatten(r)) for i, r in enumerate(records[:MAX_FILES])]


def load_corpus(root: str | Path) -> Corpus:
    base = Path(root)
    if not base.is_dir():
        raise ValueError(f"evidence folder not found: {root}")
    corpus = Corpus(root=str(root))
    total = 0
    for path in sorted(base.rglob("*")):
        rel_parts = path.relative_to(base).parts
        if any(p.startswith(".") for p in rel_parts) or path.is_symlink() or not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext not in EVIDENCE_EXTS:
            continue
        size = path.stat().st_size
        if size > MAX_FILE or total + size > MAX_TOTAL or len(corpus.files) >= MAX_FILES:
            continue
        total += size
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
        rel = path.relative_to(base).as_posix()
        if ext in (".md", ".markdown", ".txt"):
            passages = _passages_text(rel, text)
        elif ext == ".json":
            passages = _passages_json(rel, text)
        else:
            passages = _passages_lines(rel, text)
        corpus.files.append(EvidenceFile(rel, classify(rel, ext), passages))
    return corpus


def id_pattern(item_id: str) -> re.Pattern[str] | None:
    """Word-bounded, case-insensitive match for an item ID; None for generated IDs."""
    if not item_id or item_id.startswith("#") or len(item_id) < 3:
        return None
    return re.compile(r"(?<![\w-])" + re.escape(item_id) + r"(?![\w-])", re.IGNORECASE)


@dataclass
class Tickets:
    path: str = ""
    by_item: dict[str, int] = field(default_factory=dict)  # lowercased item id -> count
    ids: set[str] = field(default_factory=set)  # lowercased ticket ids
    total: int = 0


TICKET_ITEM_COLS = ("roadmapid", "roadmapitem", "roadmap", "item", "itemid", "feature",
                    "featureid", "linkeditem", "linked", "link", "epic", "parent")
TICKET_ID_COLS = ("id", "key", "ticketid", "ticket", "number", "issuekey")


def load_tickets(path: str | Path) -> Tickets:
    p = Path(path)
    if p.stat().st_size > MAX_FILE * 5:
        raise ValueError(f"{p.name} is larger than 10 MiB")
    text = p.read_bytes().decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    keyed = {re.sub(r"[^a-z0-9]", "", (h or "").lower()): h for h in headers}
    item_col = next((keyed[k] for k in TICKET_ITEM_COLS if k in keyed), None)
    id_col = next((keyed[k] for k in TICKET_ID_COLS if k in keyed), None)
    if not item_col:
        raise ValueError(f"{p.name}: no column linking tickets to roadmap items (looked for "
                         "roadmap_id, item, feature, linked, epic)")
    out = Tickets(path=str(path))
    for n, row in enumerate(reader):
        if n >= 100_000:
            break
        out.total += 1
        if id_col and row.get(id_col):
            out.ids.add(row[id_col].strip().lower())
        for ref in re.split(r"[;,|\s]+", row.get(item_col) or ""):
            ref = ref.strip().lower()
            if ref:
                out.by_item[ref] = out.by_item.get(ref, 0) + 1
    return out
