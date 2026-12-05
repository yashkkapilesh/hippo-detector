"""Every deterministic signal, as data.

A rule says: if this pattern appears in this part of a roadmap item, add ``weight`` to this
origin and explain it with this description. Add a rule here (with a test), or ship a JSON
rule pack and load it with ``--rules`` (see CONTRIBUTING.md).

Weights: 3 = an explicit statement of origin (a source column, "per the CEO"),
2 = a strong cue ("customers keep asking", "parity with"), 1 to 1.5 = a supporting cue.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import COMPETITOR, CUSTOMER, DATA, EXEC, ORIGINS, TECHDEBT

FLAGS = re.IGNORECASE

# Role words. People are always reported by role, never by name.
EXEC_ROLES = (r"ceo|cto|cpo|coo|cfo|cro|cmo|chief \w+ officer|founders?|co-?founders?|"
              r"(?:the|our) board|execs?|executives?|leadership|svp|evp|vps?|president|investors?")
EXEC_ROLE_RE = re.compile(rf"\b({EXEC_ROLES})\b", FLAGS)
ASK_VERBS = (r"asked|asks|wants?|wanted|requested|requests|insist\w*|mandat\w*|pushed|pushing|"
             r"promised|committed|decided|prioriti[sz]\w*|demanded|told us to|would like")

# Capitalised words that are not people (sentence starts, teams, segments).
NOT_PEOPLE = {
    "customers", "customer", "users", "user", "sales", "support", "admins", "admin", "teams",
    "team", "everyone", "marketing", "finance", "legal", "engineering", "design", "product",
    "ops", "operations", "enterprise", "smb", "dispatchers", "technicians", "partners",
    "leadership", "board", "the", "our", "we", "they", "it", "this", "that", "analytics",
    "data", "research", "security", "platform", "mobile", "web", "ios", "android", "competitors",
    "prospects", "accounts", "clients", "agencies", "managers", "owners", "investors", "it's",
    "january", "february", "march", "april", "may", "june", "july", "august", "september",
    "october", "november", "december", "q1", "q2", "q3", "q4", "now", "next", "later", "also",
    "ceo", "cto", "cpo", "coo", "cfo", "cro", "cmo", "vp", "svp", "evp", "founder", "founders",
}
PERSON = r"[A-Z][a-z]{2,15}(?:\s[A-Z][a-z]{2,15})?"
PER_PERSON_RE = re.compile(rf"\b(?i:per) ({PERSON})\b")
PERSON_ASKED_RE = re.compile(rf"\b({PERSON}) (?:{ASK_VERBS})\b")


@dataclass
class Rule:
    id: str
    origin: str
    weight: float
    pattern: re.Pattern[str]
    description: str
    scope: str = "text"  # text | source | tags | links

    @classmethod
    def make(cls, rid: str, origin: str, weight: float, regex: str, description: str,
             scope: str = "text", flags: int = FLAGS) -> Rule:
        return cls(rid, origin, weight, re.compile(regex, flags), description, scope)


TEXT_RULES: list[Rule] = [
    # Exec requests (HiPPO)
    Rule.make("exec-asked", EXEC, 3.0,
              rf"\b(?:{EXEC_ROLES})\b[^.;]{{0,40}}?\b(?:{ASK_VERBS})\b",
              "an exec role asked for it"),
    Rule.make("per-exec", EXEC, 3.0,
              rf"\b(?:per|from|by) (?:the |our |a )?(?:{EXEC_ROLES}|board)\b",
              "attributed to an exec role"),
    Rule.make("exec-forum", EXEC, 2.5,
              r"\b(?:board (?:meeting|deck|ask|request|review)|investor (?:update|ask|meeting)|"
              r"exec(?:utive)? (?:ask|request|review|offsite|sponsor\w*)|leadership "
              r"(?:ask|offsite|priority|request|review)|top-down|came from the top|pet project|"
              r"strategic bet|staff meeting|from the offsite|"
              r"(?:ceo|founder|cto|cpo)'?s? (?:pet|priority|idea|request|ask))\b",
              "came from an exec forum"),
    Rule.make("exec-vision", EXEC, 1.0, r"\b(?:big bet|moonshot|visionary|gut feel\w*|hunch)\b",
              "framed as a bet or hunch, not evidence"),
    # Customer evidence
    Rule.make("customers-asked", CUSTOMER, 2.0,
              r"\b(?:customers?|clients?|users?|admins?|accounts?|merchants?|technicians?|"
              r"dispatchers?|buyers?|prospects?|members?|agencies)\b[^.;]{0,30}?\b(?:asked|ask|"
              r"asking|requested|request|complain\w*|struggl\w*|churn\w*|told us|keep asking|"
              r"voted|need(?:ed)?|want(?:ed)?|hate|frustrat\w*|workaround\w*)\b",
              "customers asked or struggled"),
    Rule.make("customer-research", CUSTOMER, 1.5,
              r"\b(?:interviews?|interviewed|user research|usability (?:test\w*|stud\w+)|"
              r"surveys?|nps|verbatims?|support tickets?|churn (?:reasons?|interviews?|survey)|"
              r"win/loss|feature requests?|customer calls?|discovery calls?|voice of the customer|"
              r"customer advisory board|cab)\b",
              "cites customer research"),
    Rule.make("customer-quote", CUSTOMER, 1.5, r"[“\"][^”\"]{12,}[”\"]",
              "quotes a customer"),
    Rule.make("ticket-ref", CUSTOMER, 1.5, r"\b(?:ZD|SUP|CS|FR|REQ|FB|CX|HELP|TICKET)-\d+\b",
              "links a support or request ticket"),
    # Product data
    Rule.make("experiment", DATA, 2.0,
              r"\b(?:a/b test\w*|ab test\w*|experiment\w*|holdout|analytics|dashboards? shows?|"
              r"amplitude|mixpanel|looker|posthog|heap|the data shows|data shows|usage data|"
              r"event data|instrumented|cohort analysis|query)\b",
              "points to product data"),
    Rule.make("metric", DATA, 1.5,
              r"\b(?:drop[- ]?off|conversion|funnel|retention|activation|cohorts?|churn rate|"
              r"dau|mau|wau|arpu|arpa|nrr|grr|time to value|ttv|completion rate|bounce rate|"
              r"adoption rate|p50|median time)\b",
              "names a product metric"),
    Rule.make("number-delta", DATA, 1.0,
              r"\b\d+(?:\.\d+)?\s?%\s?(?:of (?:users|accounts|sessions|jobs|teams|visits)|"
              r"drop|decline|increase|lift|higher|lower|fewer|more)\b",
              "quotes a measured change"),
    # Competitor parity
    Rule.make("parity", COMPETITOR, 2.5,
              r"\b(?:parity|table stakes|catch up|catching up|keep up with|competitors?|"
              r"competitive|losing deals to|lost deals to|rfp checklist|checkbox feature|"
              r"g2 grid|gartner|analyst report|match(?:es|ing)? (?:what )?\w+(?:'s)? "
              r"(?:already )?(?:has|have|offers?|ships?|does))\b",
              "framed as competitor parity"),
    Rule.make("rival-has-it", COMPETITOR, 2.0,
              r"\b([A-Z][a-zA-Z]+) (?:already )?(?:has|have|shipped|launched|offers?) (?:this|"
              r"it|one)\b", "a named rival already has it", flags=0),
    # Tech debt
    Rule.make("tech-debt", TECHDEBT, 2.0,
              r"\b(?:tech(?:nical)? debt|refactor\w*|rewrite|re-?architect\w*|migrat\w*|"
              r"upgrade|deprecat\w*|end[- ]of[- ]life|eol|legacy|monolith|re-?platform\w*|flaky|"
              r"on-?call|incidents?|outages?|sev[- ]?[12]|scalab\w*|p95|p99|infra\w*|kubernetes|"
              r"postgres|database|cve|vulnerab\w*|security patch|ci pipeline|build times?|"
              r"test coverage|sunset\w*)\b",
              "describes tech debt or platform work"),
]

# Patterns for the requester/source column. Values here are never printed; only the role is.
SOURCE_RULES: list[Rule] = [
    Rule.make("source-exec", EXEC, 3.0, rf"\b(?:{EXEC_ROLES}|board|head of|director|gm)\b",
              "the source column names an exec role", "source"),
    Rule.make("source-customer", CUSTOMER, 3.0,
              r"\b(?:customers?|clients?|users?|support|cs|customer success|interviews?|research|"
              r"surveys?|nps|feedback|community|forum|feature requests?|portal|voc|cab)\b",
              "the source column says customers", "source"),
    Rule.make("source-sales", CUSTOMER, 2.0, r"\b(?:sales|account exec\w*|ae|deal|prospects?)\b",
              "the source column says sales (weaker customer pull)", "source"),
    Rule.make("source-data", DATA, 3.0,
              r"\b(?:data|analytics|experiment\w*|metrics?|insights team|growth|bi)\b",
              "the source column says data", "source"),
    Rule.make("source-competitor", COMPETITOR, 3.0,
              r"\b(?:competitors?|competitive|parity|market|analysts?|pmm)\b",
              "the source column says competitor parity", "source"),
    Rule.make("source-techdebt", TECHDEBT, 3.0,
              r"\b(?:eng\w*|tech debt|platform|infra\w*|security|sre|architecture|devops|qa)\b",
              "the source column says engineering", "source"),
]

TAG_RULES: list[Rule] = [
    Rule.make("tag-exec", EXEC, 2.5, r"\b(?:exec|hippo|leadership|ceo|board|strategic|"
              r"top-?down)\b", "tagged as an exec request", "tags"),
    Rule.make("tag-customer", CUSTOMER, 2.0, r"\b(?:customer[- ]?request\w*|customer|voc|"
              r"feedback|feature[- ]?request)\b", "tagged as a customer request", "tags"),
    Rule.make("tag-data", DATA, 2.0, r"\b(?:data[- ]?driven|experiment|growth|metric\w*)\b",
              "tagged as data driven", "tags"),
    Rule.make("tag-competitor", COMPETITOR, 2.0, r"\b(?:parity|competitive|competitor)\b",
              "tagged as parity", "tags"),
    Rule.make("tag-techdebt", TECHDEBT, 2.0, r"\b(?:tech[- ]?debt|infra\w*|platform|"
              r"maintenance|security|chore)\b", "tagged as tech debt", "tags"),
]

URL_HINTS: list[tuple[str, re.Pattern[str]]] = [
    (CUSTOMER, re.compile(r"dovetail|zendesk|intercom|productboard|canny|uservoice|gong|"
                          r"typeform|surveymonkey|freshdesk|helpscout|enjoyhq|condens", FLAGS)),
    (DATA, re.compile(r"amplitude|mixpanel|looker|posthog|heap|metabase|mode\.com|tableau|"
                      r"datadog|grafana|statsig|launchdarkly|optimizely", FLAGS)),
    (COMPETITOR, re.compile(r"g2\.com|capterra|gartner|crayon|klue", FLAGS)),
]


@dataclass
class RuleSet:
    text: list[Rule] = field(default_factory=lambda: list(TEXT_RULES))
    source: list[Rule] = field(default_factory=lambda: list(SOURCE_RULES))
    tags: list[Rule] = field(default_factory=lambda: list(TAG_RULES))
    competitors: list[str] = field(default_factory=list)


def load_ruleset(path: str | Path | None = None, competitors: list[str] | None = None) -> RuleSet:
    """The built-in rules plus an optional JSON rule pack.

    Pack format::

        {"rules": [{"id": "okr-ask", "origin": "exec", "weight": 2,
                    "regex": "\\\\bOKR from\\\\b", "description": "...", "scope": "text"}],
         "competitors": ["Acme", "Globex"]}
    """
    rs = RuleSet(competitors=[c.strip() for c in (competitors or []) if c.strip()])
    if not path:
        return rs
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("rules file must be a JSON object")
    for i, r in enumerate(data.get("rules", [])):
        if not isinstance(r, dict) or "regex" not in r:
            raise ValueError(f"rules[{i}] needs at least 'regex' and 'origin'")
        origin = str(r.get("origin", ""))
        if origin not in ORIGINS or origin == "unknown":
            raise ValueError(f"rules[{i}]: origin must be one of exec, customer, data, "
                             "competitor, techdebt")
        regex = str(r["regex"])
        if len(regex) > 500:
            raise ValueError(f"rules[{i}]: regex longer than 500 characters")
        try:
            weight = float(r.get("weight", 2))
        except (TypeError, ValueError):
            raise ValueError(f"rules[{i}]: weight must be a number") from None
        scope = str(r.get("scope", "text"))
        rule = Rule.make(str(r.get("id", f"custom-{i + 1}")), origin, max(0.0, min(weight, 5.0)),
                         regex, str(r.get("description", "matched a custom rule")), scope)
        {"text": rs.text, "source": rs.source, "tags": rs.tags}.get(scope, rs.text).append(rule)
    rs.competitors.extend(str(c).strip() for c in data.get("competitors", []) if str(c).strip())
    return rs
