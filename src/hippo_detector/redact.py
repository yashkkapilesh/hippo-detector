"""People are reported by role, never by name.

``mask_people`` always runs on every snippet the tool prints: "per Marcus" becomes
"per [a named person]". ``--redact`` additionally masks emails, phone numbers and an explicit
list of names (``--redact-names``) in titles, descriptions and anything sent to an LLM.
"""

from __future__ import annotations

import re

from .rules import NOT_PEOPLE, PER_PERSON_RE, PERSON_ASKED_RE

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
NAMED = "[a named person]"


def _is_person(candidate: str) -> bool:
    return candidate.split()[0].lower() not in NOT_PEOPLE


def find_people(text: str) -> list[str]:
    """Capitalised names used as requesters ("per Marcus", "Dana asked")."""
    out = []
    for rx in (PER_PERSON_RE, PERSON_ASKED_RE):
        for m in rx.finditer(text):
            if _is_person(m.group(1)) and m.group(1) not in out:
                out.append(m.group(1))
    return out


def mask_people(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        name = m.group(1)
        return m.group(0).replace(name, NAMED) if _is_person(name) else m.group(0)

    text = PER_PERSON_RE.sub(repl, text)
    return PERSON_ASKED_RE.sub(repl, text)


class Redactor:
    def __init__(self, enabled: bool = False, names: list[str] | None = None) -> None:
        self.enabled = enabled
        self.names = [n.strip() for n in (names or []) if n.strip()]
        self._names_re = (
            re.compile(r"\b(?:" + "|".join(re.escape(n) for n in self.names) + r")\b",
                       re.IGNORECASE) if self.names else None
        )

    def __call__(self, text: str) -> str:
        if not text:
            return text
        if self._names_re:
            text = self._names_re.sub("[name]", text)
        if not self.enabled:
            return text
        text = EMAIL.sub("[email]", text)
        return PHONE.sub(lambda m: "[phone]" if sum(c.isdigit() for c in m.group(0)) >= 9
                         else m.group(0), text)
