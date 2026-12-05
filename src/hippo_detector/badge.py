"""shields.io badge helpers: "Roadmap DNA | 38% HiPPO"."""

from __future__ import annotations

from urllib.parse import quote


def color_for(hippo_share: float) -> str:
    """Lower HiPPO share is better."""
    if hippo_share <= 15:
        return "brightgreen"
    if hippo_share <= 25:
        return "green"
    if hippo_share <= 35:
        return "yellow"
    if hippo_share <= 50:
        return "orange"
    return "red"


def _esc(part: str) -> str:
    return quote(part.replace("-", "--").replace("_", "__"), safe="")


def badge_url(hippo_share: float) -> str:
    msg = f"{round(hippo_share)}% HiPPO"
    return (f"https://img.shields.io/badge/{_esc('Roadmap DNA')}-{_esc(msg)}-"
            f"{color_for(hippo_share)}")


def badge_markdown(hippo_share: float, link: str = "") -> str:
    img = f"![Roadmap DNA: {round(hippo_share)}% HiPPO]({badge_url(hippo_share)})"
    return f"[{img}]({link})" if link else img
