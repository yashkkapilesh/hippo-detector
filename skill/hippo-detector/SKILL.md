---
name: hippo-detector
description: Roadmap provenance. Tags every item on a roadmap export by where it came from (customer evidence, product data, exec request / HiPPO, competitor parity, tech debt, unknown) with a confidence and the reason, flags exec requests with no evidence behind them, and prints a "Roadmap DNA: N% HiPPO" badge. Use when asked who or what is driving the roadmap, how much of the roadmap is HiPPO or stakeholder-driven, whether roadmap items are evidence-backed, to audit roadmap provenance, to find items with no traceable origin, or to prepare a roadmap review.
---

# hippo-detector: roadmap provenance

The tags and the percentages come from a deterministic CLI. Do not invent origins or a score
yourself: run the tool, then add commentary on top.

## 1. Run the CLI (deterministic, local, no API key)

```bash
# install once (stdlib only)
pip install hippo-detector            # or: pipx install hippo-detector

# tag a roadmap export (CSV or JSON from Productboard, Aha!, Jira, Linear, Notion, a sheet)
hippo-detector path/to/roadmap.csv -f json -o /tmp/hippo.json
# better: give it the evidence folder and the ticket export
hippo-detector path/to/roadmap.csv -e path/to/research -t path/to/tickets.csv -f json -o /tmp/hippo.json
hippo-detector path/to/roadmap.csv -e path/to/research --out-dir hippo-report   # HTML, MD, CSV, SVG card, badge
```

- Evidence files count for an item when they mention its ID (for example `RM-07`); quotes in
  interview notes count most.
- No evidence folder? Run without `-e`; tags then rest on the roadmap's own fields, so say so.
- Want to see it work first? `hippo-detector --demo`.
- Exit code 1 only happens with `--fail-over`, `--max-unbacked` or `--max-unknown` (gates).

## 2. Read the JSON

`summary.hippo_share` (percent of items from exec requests), `summary.hippo_effort_share`,
`summary.unbacked_exec_requests`, `summary.dna` (one letter per item: H C D P T U), and per
item `origin`, `confidence`, `backed`, `unbacked_exec` and `signals[].reason` (why).

## 3. Write the commentary (your value-add)

Lead with the badge line: `Roadmap DNA: N% HiPPO (X of Y items, Z% of effort)`. Then:

1. **Exec requests with nothing behind them**: list them with the reason the tool gave. For
   each, suggest the cheapest evidence that would settle it (three customer calls, a funnel
   query, the lost-deal list) or suggest labelling it a strategic bet with a success metric
   and a review date.
2. **No traceable origin**: ask who can supply a source, or whether the item can be cut.
3. **Parity without customer pull**: ask for the deals it would have won.
4. **Balance**: compare the effort share by origin with what the team says its strategy is.

Rules: talk about roles and sources, never name or blame people. "HiPPO" describes where an
item came from, not whether it is a bad idea: an exec request backed by evidence is fine.
Never change the CLI's tags; if you disagree with one, say so and explain why.

## Fallback if the CLI is not installed and cannot be installed

Do the same by hand and say clearly that the result is a manual estimate:
1. For each roadmap row, look for: an exec role in the requester column or text ("the CEO
   asked", "per the CMO", "leadership offsite"); customer evidence (votes, tickets,
   interviews, quotes, "customers keep asking"); product data (funnel, retention,
   experiment); competitor parity ("parity", "X already has it"); tech debt (migration,
   end of life, incidents).
2. Pick the strongest origin; if nothing is explicit, the origin is Unknown. Ties are never
   exec requests.
3. HiPPO share = exec-request items / all items. Print `ID | item | origin | why`.
