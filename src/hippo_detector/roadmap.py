"""Load a roadmap export (CSV or JSON) into :class:`Item` objects.

Column names vary between Productboard, Aha!, Jira, Linear, Notion and spreadsheets, so each
field accepts several aliases (case, spaces and punctuation are ignored). Unknown columns are
kept out of the analysis. Inputs are untrusted: sizes are capped and nothing is executed.
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

from .models import Item

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
MAX_CELL = 4000

ALIASES: dict[str, tuple[str, ...]] = {
    "id": ("id", "key", "itemid", "issuekey", "issueid", "ref", "number", "no", "identifier"),
    "title": ("title", "name", "item", "feature", "summary", "initiative", "epic", "featurename",
              "roadmapitem", "theme"),
    "description": ("description", "details", "body", "problem", "why", "rationale",
                    "problemstatement", "context"),
    "notes": ("notes", "comments", "comment", "pmnotes", "internalnotes"),
    "timeframe": ("timeframe", "quarter", "horizon", "when", "release", "phase", "milestone",
                  "target", "targetquarter", "column", "lane", "status", "bucket"),
    "effort": ("effort", "size", "points", "estimate", "storypoints", "tshirt", "tshirtsize",
               "cost", "weeks", "sprints"),
    "source": ("source", "origin", "requestedby", "requester", "requestsource", "driver",
               "reporter", "stakeholder", "askedby", "submittedby", "sponsor"),
    "links": ("links", "tickets", "linkedtickets", "issues", "refs", "references", "jira",
              "linkedissues", "relatedtickets"),
    "evidence": ("evidence", "research", "sources", "insights", "supportingevidence"),
    "customers": ("customers", "votes", "requests", "accounts", "customercount", "upvotes",
                  "requestcount", "insightscount", "numcustomers"),
    "tags": ("tags", "labels", "label", "type", "category", "categories", "kind"),
}
TSHIRT = {"xxs": 0.5, "xs": 1, "s": 2, "m": 3, "l": 5, "xl": 8, "xxl": 13}


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def map_columns(headers: list[str]) -> dict[str, str]:
    """Map our field names to the export's column names (first alias that exists wins)."""
    by_key = {_key(h): h for h in headers if h}
    out: dict[str, str] = {}
    used: set[str] = set()
    for fieldname, aliases in ALIASES.items():
        for alias in aliases:
            col = by_key.get(alias)
            if col and col not in used:
                out[fieldname] = col
                used.add(col)
                break
    return out


def parse_effort(value: str) -> float | None:
    v = value.strip().lower()
    if not v:
        return None
    if v in TSHIRT:
        return float(TSHIRT[v])
    m = re.match(r"^(\d+(?:\.\d+)?)", v)
    if m:
        n = float(m.group(1))
        return n if 0 < n < 10_000 else None
    return None


def parse_count(value: str) -> int | None:
    m = re.match(r"^\s*(\d{1,7})", value or "")
    return int(m.group(1)) if m else None


def _clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = "; ".join(str(v) for v in value)
    return " ".join(str(value).split())[:MAX_CELL]


def rows_to_items(rows: list[dict[str, Any]], headers: list[str]) -> list[Item]:
    cols = map_columns(headers)
    if "title" not in cols:
        raise ValueError("roadmap has no title column (looked for: title, name, item, feature, "
                         "summary, initiative, epic)")
    items: list[Item] = []
    seen: set[str] = set()
    for i, row in enumerate(rows[:MAX_ROWS]):
        def get(fieldname: str, row: dict[str, Any] = row) -> str:
            col = cols.get(fieldname)
            return _clean(row.get(col)) if col else ""

        title = get("title")
        if not title:
            continue
        ident = get("id") or f"#{i + 1}"
        base, k = ident, 2
        while ident in seen:
            ident = f"{base}-{k}"
            k += 1
        seen.add(ident)
        items.append(Item(
            id=ident[:40], title=title, row=i + 2, description=get("description"),
            notes=get("notes"), timeframe=get("timeframe")[:40], effort=parse_effort(get("effort")),
            source=get("source"), links=get("links"), evidence=get("evidence"),
            customers=parse_count(get("customers")), tags=get("tags"),
        ))
    return items


def _read_text(path: Path) -> str:
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"{path.name} is larger than {MAX_BYTES // (1024 * 1024)} MiB")
    return path.read_bytes().decode("utf-8-sig", errors="replace")


def parse_csv_text(text: str) -> list[Item]:
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        delim = dialect.delimiter
    except csv.Error:
        delim = ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    headers = [h.strip() if h else "" for h in (reader.fieldnames or [])]
    reader.fieldnames = headers
    rows = []
    for n, row in enumerate(reader):
        if n >= MAX_ROWS:
            break
        rows.append({k: v for k, v in row.items() if k})
    return rows_to_items(rows, headers)


def parse_json_text(text: str) -> list[Item]:
    data = json.loads(text)
    if isinstance(data, dict):
        for key in ("items", "features", "roadmap", "issues", "nodes", "data"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    if not isinstance(data, list):
        raise ValueError("JSON roadmap must be a list of objects or {\"items\": [...]}")
    rows = [r for r in data[:MAX_ROWS] if isinstance(r, dict)]
    headers: list[str] = []
    for r in rows:
        for k in r:
            if k not in headers:
                headers.append(str(k))
    return rows_to_items(rows, headers)


def load_roadmap(path: str | Path) -> list[Item]:
    p = Path(path)
    text = _read_text(p)
    if p.suffix.lower() == ".json":
        return parse_json_text(text)
    return parse_csv_text(text)


def roadmap_title(path: str | Path) -> str:
    """'roadmap-2027-h1.csv' -> 'Roadmap 2027 H1'."""
    stem = Path(path).stem
    words = re.split(r"[-_\s]+", stem)
    out = []
    for w in words:
        if not w:
            continue
        if re.fullmatch(r"[qh]\d", w, re.IGNORECASE):
            out.append(w.upper())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out) or "Roadmap"
