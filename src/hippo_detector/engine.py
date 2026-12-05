"""Tag every roadmap item with its origin, deterministically.

For each item we collect signals (from its text, source column, tags, links, the evidence
folder and the ticket export), add their weights per origin, and pick the strongest origin.
Below ``MIN_SCORE`` the origin is Unknown. Same input, same tags, every time.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from statistics import median

from .evidence import Corpus, Tickets, classify, id_pattern, is_quote
from .models import (
    COMPETITOR,
    CUSTOMER,
    DATA,
    EXEC,
    LETTERS,
    ORIGINS,
    TIE_ORDER,
    UNKNOWN,
    Item,
    Report,
    Signal,
    Summary,
    Tag,
)
from .redact import NAMED, Redactor, find_people, mask_people
from .rules import (
    EXEC_ROLE_RE,
    NOT_PEOPLE,
    PER_PERSON_RE,
    PERSON_ASKED_RE,
    URL_HINTS,
    Rule,
    RuleSet,
)

MIN_SCORE = 1.5
SNIPPET = 72
KIND_NAMES = {CUSTOMER: "customer", DATA: "data", COMPETITOR: "competitor"}
URL_RE = re.compile(r"https?://[^\s;,|]+", re.IGNORECASE)
TICKET_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,9}-\d{1,7}\b")


@dataclass
class Options:
    rules: RuleSet = field(default_factory=RuleSet)
    min_score: float = MIN_SCORE
    redactor: Redactor = field(default_factory=Redactor)


def snippet(text: str, m: re.Match[str], width: int = SNIPPET) -> str:
    """A short excerpt around a match, with people masked."""
    start, end = m.start(), m.end()
    pad = max(0, (width - (end - start)) // 2)
    a, b = max(0, start - pad), min(len(text), end + pad)
    # snap to word boundaries
    if a > 0:
        sp = text.find(" ", a)
        a = sp + 1 if 0 <= sp < start else a
    if b < len(text):
        sp = text.rfind(" ", end, b)
        b = sp if sp > end else b
    out = text[a:b].strip()
    if b < len(text):
        out = out.rstrip(".,;:") + "…"
    if a > 0:
        out = "…" + out
    return mask_people(out)


def _role(text: str) -> str:
    m = EXEC_ROLE_RE.search(text) or re.search(r"\b(board|head of \w+|director|gm)\b", text,
                                                re.IGNORECASE)
    if not m:
        return ""
    word = m.group(1)
    return word.upper() if len(word) <= 3 else word.lower()


NEGATION = re.compile(r"\b(?:no|not|never|nobody|none|zero|without|hasn't|haven't|didn't)\b",
                      re.IGNORECASE)
NOT_RIVALS = NOT_PEOPLE | {"it", "this", "that", "he", "she", "everyone", "nobody", "one"}


def _fields(item: Item) -> list[str]:
    return [t for t in (item.title, item.description, item.notes) if t]


def _negated(text: str, m: re.Match[str]) -> bool:
    """'No customer has asked yet' is not customer evidence."""
    return bool(NEGATION.search(text[max(0, m.start() - 16):m.end()]))


def _rule_matches(rule: Rule, fields: list[str]) -> list[tuple[str, re.Match[str]]]:
    out = []
    for text in fields:
        for m in rule.pattern.finditer(text):
            if rule.id == "rival-has-it" and m.group(1).lower() in NOT_RIVALS:
                continue
            if rule.origin in (CUSTOMER, DATA) and _negated(text, m):
                continue
            out.append((text, m))
    return out


def _text_signals(item: Item, rules: RuleSet) -> list[Signal]:
    fields = _fields(item)
    out: list[Signal] = []
    for rule in rules.text:
        matches = _rule_matches(rule, fields)
        if not matches:
            continue
        weight = rule.weight
        if rule.id in ("customer-quote", "ticket-ref") and len(matches) > 1:
            weight += 0.5 * min(len(matches) - 1, 3)
        text, m = matches[0]
        out.append(Signal(rule.origin, rule.id, weight,
                          f"{rule.description}: \u201c{snippet(text, m)}\u201d", "text"))
    # Named people as requesters: reported as "a named person", never by name.
    named = [(text, m) for rx in (PER_PERSON_RE, PERSON_ASKED_RE) for text in fields
             for m in rx.finditer(text) if find_people(m.group(0))]
    if named:
        text, m = named[0]
        rid = "per-person" if m.re is PER_PERSON_RE else "person-asked"
        out.append(Signal(EXEC, rid, 2.0, "attributed to a named person, not to customers or "
                          f"data: \u201c{snippet(text, m)}\u201d", "text"))
    for name in rules.competitors:
        rx = re.compile(r"\b" + re.escape(name) + r"\b")
        hit = next(((text, m) for text in fields if (m := rx.search(text))), None)
        if hit:
            text, m = hit
            out.append(Signal(COMPETITOR, "named-competitor", 2.0,
                              f"mentions a competitor by name: “{snippet(text, m)}”",
                              "text"))
            break
    return out


def _field_signals(value: str, rules: list[Rule], fieldname: str) -> list[Signal]:
    out: list[Signal] = []
    for rule in rules:
        m = rule.pattern.search(value)
        if not m:
            continue
        if fieldname == "source":
            # Never echo the raw requester value: report the role or category only.
            role = _role(value) if rule.origin == EXEC else m.group(0).lower()
            reason = (f"{rule.description} ({role})" if role and role not in rule.description
                      else rule.description)
        else:
            word = m.group(0).lower()
            reason = (rule.description if word.replace("-", " ") in rule.description
                      else f"{rule.description} ({word})")
        out.append(Signal(rule.origin, rule.id, rule.weight, reason, fieldname))
    return out


def _source_signals(item: Item, rules: RuleSet) -> list[Signal]:
    if not item.source:
        return []
    sigs = _field_signals(item.source, rules.source, "source")
    if any(s.origin == EXEC for s in sigs):
        # "VP Sales" is an exec request, not sales pull: the role is the requester.
        sigs = [s for s in sigs if s.origin == EXEC]
    if not sigs and re.fullmatch(r"(?:[A-Z][a-z]+\.?\s?){1,3}", item.source.strip()):
        sigs.append(Signal(EXEC, "source-person", 1.0,
                           "the source column names a person with no role or evidence", "source"))
    return sigs


def _link_signals(item: Item, tickets: Tickets | None) -> list[Signal]:
    out: list[Signal] = []
    text = f"{item.links} {item.evidence}"
    for url in URL_RE.findall(text):
        for origin, rx in URL_HINTS:
            if rx.search(url):
                host = re.sub(r"^https?://(www\.)?", "", url, flags=re.I).split("/")[0][:40]
                out.append(Signal(origin, f"url-{origin}", 1.5,
                                  f"links {KIND_NAMES.get(origin, origin)} evidence on {host} "
                                  "(external, not checked)", "links"))
                break
    if tickets and item.links:
        linked = [t for t in TICKET_RE.findall(item.links) if t.lower() in tickets.ids]
        if linked:
            n = len(linked)
            out.append(Signal(CUSTOMER, "linked-tickets", min(4.0, 1.5 + 0.5 * (n - 1)),
                              f"{n} linked ticket{'s' if n != 1 else ''} found in the ticket "
                              f"export ({', '.join(linked[:3])})", "links"))
    return out


def _evidence_refs(item: Item, corpus: Corpus | None) -> tuple[list[Signal], list[str]]:
    out: list[Signal] = []
    broken: list[str] = []
    refs = [r for r in re.split(r"[;,|\s]+", item.evidence) if r and not URL_RE.match(r)]
    found: dict[str, list[str]] = {}
    for ref in refs[:20]:
        if corpus is not None and corpus.files:
            f = corpus.find(ref)
            if f is None:
                broken.append(ref)
                continue
            found.setdefault(f.kind, []).append(f.path)
        else:
            ext = "." + ref.rsplit(".", 1)[-1].lower() if "." in ref else ""
            found.setdefault(classify(ref, ext), []).append(ref + "?")
    for kind, paths in found.items():
        checked = not any(p.endswith("?") for p in paths)
        names = ", ".join(p.rstrip("?") for p in paths[:3])
        weight = (2.0 + 0.5 * min(len(paths) - 1, 2)) if checked else 1.0
        note = "" if checked else " (not checked: no evidence folder)"
        out.append(Signal(kind, f"evidence-{kind}", weight,
                          f"cites {KIND_NAMES[kind]} evidence: {names}{note}", "evidence"))
    return out, broken


def _corpus_signals(item: Item, corpus: Corpus | None) -> list[Signal]:
    rx = id_pattern(item.id)
    if corpus is None or rx is None:
        return []
    hits: dict[str, list[tuple[str, int, bool]]] = {}
    for f in corpus.files:
        for p in f.passages:
            if rx.search(p.text):
                hits.setdefault(f.kind, []).append((f.path, p.line, is_quote(p.text)))
    out: list[Signal] = []
    for kind, found in hits.items():
        n = len(found)
        quotes = sum(1 for _, _, q in found if q)
        where = ", ".join(f"{path}:{line}" for path, line, _ in found[:2])
        if kind == CUSTOMER:
            weight = min(4.0, 1.0 + 1.0 * quotes + 0.5 * (n - quotes))
            what = (f"{quotes} customer quote{'s' if quotes != 1 else ''}" if quotes else
                    f"{n} customer note{'s' if n != 1 else ''}")
            if quotes and n > quotes:
                what += f" and {n - quotes} more note{'s' if n - quotes != 1 else ''}"
        else:
            weight = min(3.0, 1.5 + 0.5 * (n - 1))
            what = f"{n} {KIND_NAMES[kind]} passage{'s' if n != 1 else ''}"
        verb = "mentions" if n == 1 else "mention"
        out.append(Signal(kind, f"corpus-{kind}", weight,
                          f"{what} {verb} {item.id} in the evidence folder", where))
    return out


def _ticket_signals(item: Item, tickets: Tickets | None) -> list[Signal]:
    if tickets is None:
        return []
    n = tickets.by_item.get(item.id.lower(), 0)
    if not n:
        return []
    return [Signal(CUSTOMER, "ticket-export", min(4.0, 1.5 + math.log2(n)),
                   f"{n} support ticket{'s' if n != 1 else ''} link to {item.id}", "tickets")]


def _count_signal(item: Item) -> list[Signal]:
    n = item.customers or 0
    if n <= 0:
        return []
    return [Signal(CUSTOMER, "customer-count", min(4.0, 1.0 + math.log2(1 + n) / 1.5),
                   f"{n} customer request{'s' if n != 1 else ''} or votes recorded", "customers")]


def tag_item(item: Item, opts: Options, corpus: Corpus | None = None,
             tickets: Tickets | None = None) -> Tag:
    rules = opts.rules
    signals = (_text_signals(item, rules) + _source_signals(item, rules)
               + _field_signals(item.tags, rules.tags, "tags") + _link_signals(item, tickets))
    refs, broken = _evidence_refs(item, corpus)
    signals += refs + _corpus_signals(item, corpus) + _ticket_signals(item, tickets)
    signals += _count_signal(item)
    # One signal per rule id (the first, strongest-by-order wins).
    seen: set[str] = set()
    unique: list[Signal] = []
    for s in signals:
        if s.rule not in seen:
            seen.add(s.rule)
            unique.append(s)
    for s in unique:
        s.reason = opts.redactor(s.reason)
    scores = {o: 0.0 for o in ORIGINS if o != UNKNOWN}
    for s in unique:
        scores[s.origin] = scores.get(s.origin, 0.0) + s.weight
    best = max(TIE_ORDER, key=lambda o: (round(scores[o], 6), -TIE_ORDER.index(o)))
    top = scores[best]
    total = sum(scores.values())
    if top < opts.min_score:
        origin, conf = UNKNOWN, 0
    else:
        origin = best
        share = top / total if total else 0.0
        strength = min(1.0, top / 6.0)
        conf = min(97, round(100 * (0.4 * share + 0.6 * strength)))
    unique.sort(key=lambda s: (s.origin != origin, -s.weight))
    return Tag(item=item, origin=origin, confidence=conf,
               scores={k: round(v, 2) for k, v in scores.items()}, signals=unique,
               backing=round(scores[CUSTOMER] + scores[DATA], 2), broken_refs=broken)


def summarize(tags: list[Tag]) -> Summary:
    total = len(tags)
    counts = {o: sum(1 for t in tags if t.origin == o) for o in ORIGINS}
    shares = {o: (100.0 * counts[o] / total if total else 0.0) for o in ORIGINS}
    efforts = [t.item.effort for t in tags if t.item.effort]
    effort_shares = None
    if total and len(efforts) >= max(1, total / 2):
        fill = median(efforts)
        weights = [t.item.effort or fill for t in tags]
        all_w = sum(weights)
        effort_shares = {o: 100.0 * sum(w for t, w in zip(tags, weights, strict=True)
                                        if t.origin == o) / all_w for o in ORIGINS}
    return Summary(
        total=total, counts=counts, shares=shares, effort_shares=effort_shares,
        backed=sum(1 for t in tags if t.backed),
        unbacked_exec=sum(1 for t in tags if t.unbacked_exec),
        dna="".join(LETTERS[t.origin] for t in tags),
    )


def analyze(items: list[Item], opts: Options | None = None, corpus: Corpus | None = None,
            tickets: Tickets | None = None, path: str = "", title: str = "") -> Report:
    opts = opts or Options()
    red = opts.redactor
    for it in items:
        it.title = red(it.title)
        it.description = red(it.description)
        it.notes = red(it.notes)
    tags = [tag_item(it, opts, corpus, tickets) for it in items]
    report = Report(path=path, title=title, tags=tags, summary=summarize(tags))
    if corpus is not None:
        report.evidence_dir = corpus.root
        report.evidence_files = len(corpus.files)
    if tickets is not None:
        report.tickets_path = tickets.path
        report.tickets = tickets.total
    for t in tags:
        for ref in t.broken_refs:
            report.warnings.append(f"{t.item.id}: evidence reference not found: {ref}")
    return report


def display_text(text: str) -> str:
    """Item text as printed in reports: people masked."""
    return mask_people(text)


__all__ = ["NAMED", "Options", "analyze", "display_text", "summarize", "tag_item"]
