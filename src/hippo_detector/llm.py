"""Optional bring-your-own-key LLM pass (``--llm``). Never runs by default.

What is sent: the ID, title and description of items whose origin is Unknown or low
confidence (at most 25), after names are masked and ``--redact`` is applied. The source /
requester column, notes, evidence files and tickets are never sent.

Deterministic tags stay authoritative. Model answers are stored as labelled suggestions unless
``--llm-override`` is passed, and even then a model can never tag an item as an exec request:
only an explicit signal in your data can do that.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

from .engine import summarize
from .models import EXEC, ORIGINS, UNKNOWN, Report, Tag
from .redact import mask_people

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
MAX_ITEMS = 25
TIMEOUT = 60
OVERRIDABLE = {o for o in ORIGINS if o not in (EXEC, UNKNOWN)}

Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]

SYSTEM = (
    "You classify product roadmap items by the most likely origin: customer (customer requests, "
    "research, support), data (product analytics, experiments), competitor (parity with a "
    "rival), techdebt (platform, maintenance, reliability), exec (an executive asked for it) or "
    "unknown. Judge only from the text given; when unsure answer unknown. Reply with ONLY a "
    'JSON array: [{"id": "RM-1", "origin": "...", "reason": "<= 20 words"}]'
)


class LLMError(RuntimeError):
    pass


def detect_provider(explicit: str | None = None) -> str | None:
    if explicit and explicit != "auto":
        return explicit
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("OLLAMA_HOST"):
        return "ollama"
    return None


def candidates(report: Report) -> list[Tag]:
    return [t for t in report.tags if t.origin == UNKNOWN or t.level == "low"][:MAX_ITEMS]


def build_prompt(tags: list[Tag]) -> str:
    items = [{"id": t.item.id, "title": mask_people(t.item.title)[:300],
              "description": mask_people(t.item.description)[:600]} for t in tags]
    return "Roadmap items:\n" + json.dumps(items, ensure_ascii=False, indent=1)


def _check_url(url: str) -> None:
    u = urlparse(url)
    local = u.hostname in ("localhost", "127.0.0.1", "::1")
    if u.scheme != "https" and not (u.scheme == "http" and local):
        raise LLMError(f"refusing non-HTTPS endpoint: {url} (http is allowed for localhost only)")


def _http_post(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    _check_url(url)
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST",  # noqa: S310 (scheme checked)
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310
            return json.loads(resp.read(5 * 1024 * 1024).decode("utf-8"))
    except Exception as exc:  # network, HTTP or JSON errors; never echo headers (keys)
        raise LLMError(f"LLM request failed: {type(exc).__name__}: {exc}") from None


def request(provider: str, model: str | None, prompt: str,
            transport: Transport | None = None) -> tuple[str, str]:
    """Send the prompt; return (reply text, model used)."""
    post = transport or _http_post
    env_model = os.environ.get("HIPPO_MODEL")
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        model = model or env_model or DEFAULT_ANTHROPIC_MODEL
        resp = post("https://api.anthropic.com/v1/messages",
                    {"x-api-key": key, "anthropic-version": "2023-06-01"},
                    {"model": model, "max_tokens": 2000, "system": SYSTEM,
                     "messages": [{"role": "user", "content": prompt}]})
        text = "".join(b.get("text", "") for b in resp.get("content", []) if isinstance(b, dict))
        return text, model
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise LLMError("OPENAI_API_KEY is not set")
        model = model or env_model or os.environ.get("OPENAI_MODEL")
        if not model:
            raise LLMError("set --model, HIPPO_MODEL or OPENAI_MODEL for the openai provider")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        resp = post(f"{base}/chat/completions", {"authorization": f"Bearer {key}"},
                    {"model": model, "temperature": 0,
                     "messages": [{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": prompt}]})
        return resp["choices"][0]["message"]["content"], model
    if provider == "ollama":
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        if "://" not in host:
            host = "http://" + host
        model = model or env_model or os.environ.get("OLLAMA_MODEL")
        if not model:
            raise LLMError("set --model, HIPPO_MODEL or OLLAMA_MODEL for the ollama provider")
        resp = post(f"{host}/api/chat", {},
                    {"model": model, "stream": False, "options": {"temperature": 0},
                     "messages": [{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": prompt}]})
        return resp["message"]["content"], model
    raise LLMError(f"unknown provider: {provider}")


def parse_reply(text: str) -> list[dict[str, Any]]:
    m = re.search(r"\[.*\]", text, re.DOTALL)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return []
    return [d for d in data if isinstance(d, dict) and "id" in d] if isinstance(data, list) else []


def apply_llm(report: Report, provider: str | None, model: str | None = None,
              override: bool = False, transport: Transport | None = None,
              notify: Callable[[str], None] | None = None) -> None:
    """Run the optional LLM pass and attach labelled suggestions to items."""
    provider = detect_provider(provider)
    if not provider:
        raise LLMError("--llm needs ANTHROPIC_API_KEY, OPENAI_API_KEY or OLLAMA_HOST")
    tags = candidates(report)
    if not tags:
        report.llm_note = "LLM pass: no unknown or low-confidence items, nothing sent."
        return
    say = notify or (lambda msg: print(msg, file=sys.stderr))
    say(f"hippo-detector: sending the ID, title and description of {len(tags)} unknown or "
        f"low-confidence items to {provider} (names masked; no source column, notes, evidence "
        "or tickets).")
    text, used = request(provider, model, build_prompt(tags), transport)
    by_id = {t.item.id: t for t in tags}
    applied = 0
    for answer in parse_reply(text):
        t = by_id.get(str(answer.get("id")))
        if t is None:
            continue
        origin = str(answer.get("origin", "")).strip().lower().replace(" ", "")
        if origin not in ORIGINS:
            continue
        do_apply = override and origin in OVERRIDABLE and origin != t.origin
        t.llm = {"provider": provider, "model": used, "origin": origin,
                 "reason": mask_people(str(answer.get("reason", "")))[:300], "applied": do_apply}
        if do_apply:
            t.origin = origin
            t.confidence = min(t.confidence or 50, 50)
            applied += 1
    report.summary = summarize(report.tags)
    mode = f"override applied to {applied}" if override else "suggestions only"
    report.llm_note = (f"LLM pass ({provider}, {used}): reviewed {len(tags)} unknown or "
                       f"low-confidence items; {mode}. Deterministic tags are authoritative "
                       "unless --llm-override, and a model can never tag an exec request.")
