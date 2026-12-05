"""Data model: roadmap items, the signals found for them, their origin tag and the report."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Origins, in the order lanes are drawn. "exec" is the HiPPO lane.
EXEC = "exec"
CUSTOMER = "customer"
DATA = "data"
COMPETITOR = "competitor"
TECHDEBT = "techdebt"
UNKNOWN = "unknown"
ORIGINS = (EXEC, CUSTOMER, DATA, COMPETITOR, TECHDEBT, UNKNOWN)

LABELS = {
    EXEC: "Exec request (HiPPO)",
    CUSTOMER: "Customer evidence",
    DATA: "Product data",
    COMPETITOR: "Competitor parity",
    TECHDEBT: "Tech debt",
    UNKNOWN: "Unknown",
}
SHORT = {
    EXEC: "HiPPO",
    CUSTOMER: "Customer",
    DATA: "Data",
    COMPETITOR: "Parity",
    TECHDEBT: "Tech debt",
    UNKNOWN: "Unknown",
}
# One letter per origin, like a base in a DNA read.
LETTERS = {EXEC: "H", CUSTOMER: "C", DATA: "D", COMPETITOR: "P", TECHDEBT: "T", UNKNOWN: "U"}

# When two origins score the same, the earlier one wins. Exec comes last so that a tie
# never accuses a roadmap item of being a HiPPO request.
TIE_ORDER = (CUSTOMER, DATA, COMPETITOR, TECHDEBT, EXEC)


@dataclass
class Item:
    """One roadmap row, normalised from whatever columns the export had."""

    id: str
    title: str
    row: int  # 1-based line in the input file (header is line 1)
    description: str = ""
    notes: str = ""
    timeframe: str = ""
    effort: float | None = None
    source: str = ""  # requester / source column, never printed raw
    links: str = ""
    evidence: str = ""
    customers: int | None = None
    tags: str = ""

    def text(self) -> str:
        return " ".join(t for t in (self.title, self.description, self.notes) if t)


@dataclass
class Signal:
    """One piece of provenance found for an item."""

    origin: str
    rule: str
    weight: float
    reason: str  # plain English, already free of personal names
    where: str = ""  # field or evidence file:line

    def to_dict(self) -> dict[str, Any]:
        return {"origin": self.origin, "rule": self.rule, "weight": round(self.weight, 2),
                "reason": self.reason, "where": self.where}


@dataclass
class Tag:
    """The verdict for one item."""

    item: Item
    origin: str
    confidence: int  # 0-100
    scores: dict[str, float]
    signals: list[Signal] = field(default_factory=list)
    backing: float = 0.0  # customer + data strength
    broken_refs: list[str] = field(default_factory=list)
    llm: dict[str, Any] | None = None

    @property
    def level(self) -> str:
        if self.origin == UNKNOWN:
            return "none"
        if self.confidence >= 80:
            return "high"
        if self.confidence >= 55:
            return "medium"
        return "low"

    @property
    def backed(self) -> bool:
        return self.backing >= 1.5

    @property
    def unbacked_exec(self) -> bool:
        return self.origin == EXEC and not self.backed

    def reasons(self, origin: str | None = None) -> list[str]:
        want = origin or self.origin
        return [s.reason for s in self.signals if s.origin == want]


@dataclass
class Summary:
    total: int
    counts: dict[str, int]
    shares: dict[str, float]  # percent of items
    effort_shares: dict[str, float] | None  # percent of effort, when effort is known
    backed: int  # items with customer or data evidence
    unbacked_exec: int
    dna: str  # one letter per item, roadmap order

    @property
    def lead(self) -> str:
        """The origin the report leads with: exec when it is big, else the largest."""
        if not self.total:
            return UNKNOWN
        exec_share = self.shares.get(EXEC, 0.0)
        top = max(ORIGINS, key=lambda o: (self.counts.get(o, 0), -ORIGINS.index(o)))
        if exec_share >= 30 or top == EXEC:
            return EXEC
        return top


@dataclass
class Report:
    path: str
    title: str
    tags: list[Tag]
    summary: Summary
    evidence_dir: str = ""
    evidence_files: int = 0
    tickets_path: str = ""
    tickets: int = 0
    weight_by: str = "items"
    settings: dict[str, Any] = field(default_factory=dict)
    llm_note: str = ""
    warnings: list[str] = field(default_factory=list)
