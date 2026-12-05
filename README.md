# hippo-detector

hippo-detector tags every item on a roadmap by where it came from: customer evidence, product
data, an exec request (the HiPPO, highest paid person's opinion), competitor parity, tech debt
or unknown. It is for PMs and product ops who need to show, calmly and with reasons, how much
of a roadmap is evidence and how much is somebody's request.

[![CI](https://github.com/yashkkapilesh/hippo-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/yashkkapilesh/hippo-detector/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Roadmap DNA: 38% HiPPO](https://img.shields.io/badge/Roadmap%20DNA-38%25%20HiPPO-orange)](examples/output/roadmap-2027-h1.hippo.md)

![Share card: 38% of this roadmap came from exec requests, with the roadmap drawn as a gel of six origin lanes and a Roadmap DNA bar](examples/output/roadmap-2027-h1.hippo.svg)

![The HTML report: the finding, four key figures and the roadmap gel with one band per item](docs/report.png)

## What's New

- **v0.1.0 (2026-12-05)**: first release. CLI, origin tags with confidence and reasons,
  evidence folder and ticket export checks, Roadmap DNA, HTML report, SVG share card, badge,
  CI gates, Agent Skill and an optional BYOK LLM pass. See [CHANGELOG](CHANGELOG.md).

## Why

Everyone knows some roadmap items came from a board deck and some came from forty support
tickets. Nobody can show which, because the roadmap tool only stores a title and a quarter.
So the conversation stays vague and the loudest request wins.

hippo-detector reads the roadmap export you already have, looks for the signals that reveal an
item's origin (who requested it, how it is worded, which tickets and interview notes mention
it, how many customers voted) and tags each item with an origin, a confidence and the reason.
The result is one line people remember:

> **Roadmap DNA: 38% HiPPO.** 9 of 24 items trace back to an exec request; 8 of them have no
> customer or data evidence behind them.

It never names or shames anyone. Requesters are reported by role ("the source column names an
exec role (CEO)"), and a name used as a requester ("per Marcus") is printed as "per [a named
person]". An exec request backed by customer evidence is not a problem, and the report says so.

## Quickstart

```bash
pipx install hippo-detector         # or: pip install hippo-detector   (Python 3.10+, zero dependencies)
hippo-detector --demo               # keyless demo on the bundled roadmap, evidence and tickets
hippo-detector roadmap.csv -e ./research -t tickets.csv --out-dir hippo-report
open hippo-report/roadmap.hippo.html
```

From source:

```bash
git clone https://github.com/yashkkapilesh/hippo-detector && cd hippo-detector
pip install -e .
hippo-detector examples/roadmap-2027-h1.csv -e examples/research -t examples/tickets.csv
# or without installing:
PYTHONPATH=src python -m hippo_detector --demo
```

## Sample output

Real output of `hippo-detector --demo --no-color` (excerpt; full run in
[examples/output/](examples/output/roadmap-2027-h1.hippo.txt)):

```text
hippo-detector  roadmap-2027-h1.csv

38% of this roadmap came from exec requests
9 of 24 items trace back to an exec request; 8 of them have no customer or data
evidence behind them. Exec requests carry 47% of the estimated effort. 2 items
have no traceable origin.

Roadmap DNA  HCHTDHCPHT DHHCUTHCPH UTHC
             H HiPPO  C Customer  D Data  P Parity  T Tech debt  U Unknown

  Origin                 Items  Share  Effort
  Exec request (HiPPO)       9    38%     47%  ████████████
  Customer evidence          5    21%     18%  ███████
  Product data               2     8%      8%  ███
  Competitor parity          2     8%      9%  ███
  Tech debt                  4    17%     13%  ██████
  Unknown                    2     8%      5%  ███

  Backed by evidence      10 of 24 items have customer or data evidence
  Exec asks, no evidence  8
  Checked against         research (5 files); tickets.csv (18 tickets)

  ID      Origin     Conf  Item

  RM-01   HiPPO        97  AI dispatch copilot
                           - An exec role asked for it: “The CEO wants an AI
                             story for the Series B…”
                           - The source column names an exec role (CEO).
                           - No customer or data evidence behind it.

  RM-02   Customer     97  Offline mode for the technician app
                           - 6 support tickets link to RM-02.
                           - 23 customer requests or votes recorded.
  ...

  RM-12   HiPPO        70  Smart scheduling assistant
                           - Attributed to a named person, not to customers or
                             data: “Per [a named person], we need an assistant
                             that…”
                           - The source column names a person with no role or
                             evidence.
                           - No customer or data evidence behind it.
  ...

  RM-20   HiPPO        84  Voice notes to job summary
                           - An exec role asked for it: “The CEO asked for this
                             after a demo at a…”
                           - The source column names an exec role (CEO).
                           - Also backed: cites customer evidence:
                             interviews/hvac-pros.md.
```

The HTML report draws the roadmap as a gel: one lane per origin, one band per item, sorted by
timeframe, with band thickness for effort and band width for confidence. Each band links to its
row. Below it, the Roadmap DNA read (one letter per item) and its sum by effort. Then what to
look at first, grouped by next step, and every item with its reasons. It has no JavaScript and
follows your light or dark setting.

Every run can also write the share card at the top of this page
([SVG](examples/output/roadmap-2027-h1.hippo.svg), 1200x630, fonts embedded), a tagged CSV to
re-import into your roadmap tool, and a badge for the top of your roadmap doc:

```markdown
![Roadmap DNA: 38% HiPPO](https://img.shields.io/badge/Roadmap%20DNA-38%25%20HiPPO-orange)
```

## How it works

1. **Read the roadmap.** CSV or JSON from Productboard, Aha!, Jira, Linear, Notion or a
   spreadsheet. Columns are matched by alias, so `Feature Name`, `summary` and `title` all work:

   | Field | Accepted column names (case and punctuation ignored) |
   |---|---|
   | title | title, name, item, feature, summary, initiative, epic |
   | description, notes | description, details, problem, why, rationale; notes, comments |
   | timeframe | timeframe, quarter, horizon, release, phase, milestone, status |
   | effort | effort, size, points, estimate, t-shirt (XS to XXL) |
   | source | source, origin, requested by, requester, driver, stakeholder, sponsor |
   | links, evidence | links, tickets, issues, refs; evidence, research, insights |
   | customers, tags | customers, votes, requests, upvotes; tags, labels, type, category |

2. **Collect signals.** Every signal adds a weight to one origin:

   | Where | Signal | Origin | Weight |
   |---|---|---|---:|
   | Source column | an exec role (CEO, VP, founder, board) | Exec request | 3 |
   | Item text | "the CEO asked", "per the CMO", "leadership offsite", "board deck" | Exec request | 2.5 to 3 |
   | Item text | "per Marcus": a named person, printed as "a named person" | Exec request | 2 |
   | Evidence folder | customer quotes or notes that mention the item ID | Customer | 1 to 4 |
   | Ticket export | tickets linked to the item | Customer | 1.5 to 4 |
   | Votes column | customer requests or votes | Customer | 1.7 to 4 |
   | Item text | "customers keep asking", interviews, NPS, quotes, ticket IDs | Customer | 1.5 to 2 |
   | Source column | customers, support, research (3); sales (2) | Customer | 2 to 3 |
   | Evidence folder | metric write-ups and experiments that mention the item | Data | 1.5 to 3 |
   | Item text | funnel, retention, experiment, holdout, "31% drop-off" | Data | 1 to 2 |
   | Item text | parity, table stakes, "Jobber has this", `--competitors` names | Parity | 2 to 2.5 |
   | Item text | refactor, migration, end of life, incidents, p95 | Tech debt | 2 |
   | Tags, links | tag words, Dovetail/Zendesk/Amplitude/G2 URLs, evidence files | any | 1 to 2.5 |

   Negated cues ("no customer has asked yet") do not count. A source column like "VP Sales"
   is an exec request, not sales pull.

3. **Decide.** The strongest origin wins when it reaches 1.5 (`--min-score`); below that the
   item is Unknown. Ties never go to Exec request. Confidence (0 to 100) is
   `40% × (winning weight ÷ all weight) + 60% × min(1, winning weight ÷ 6)`, capped at 97:
   high from 80, medium from 55. An item is **backed** when customer and data signals add up
   to 1.5 or more, whatever its origin; an exec request that is not backed is flagged.

4. **Sum.** Roadmap DNA is one letter per item (H C D P T U) and the share of items and of
   effort per origin. Badge colours by HiPPO share: up to 15% brightgreen, 25% green, 35%
   yellow, 50% orange, above that red.

Same file, same tags, every time. No model is involved unless you ask for one.

## CLI

```text
hippo-detector ROADMAP [-e DIR] [-t CSV] [-f text|md|json|csv|html|svg|badge] [-o FILE]
               [--out-dir DIR] [--title NAME] [--fail-over PCT] [--fail-metric items|effort]
               [--max-unbacked N] [--max-unknown N] [--min-score W] [--competitors LIST]
               [--rules FILE] [--redact] [--redact-names LIST] [--llm] [--llm-override]
               [--provider auto|anthropic|openai|ollama] [--model NAME] [--demo]
```

- `--out-dir` writes `<name>.hippo.html/.md/.json/.csv/.svg/.txt` and `<name>.badge.md`.
- Exit codes: `0` ok, `1` gate failed (`--fail-over`, `--max-unbacked`, `--max-unknown`),
  `2` usage or input error.
- Evidence files (`.md .txt .csv .json .vtt .srt`) count for an item when they mention its ID.
  Files are classified by name: `interviews/`, `support`, `nps`, `feedback` are customer;
  `metrics`, `analytics`, `experiment`, `funnel` are data; `competitor`, `teardown`,
  `battlecard` are parity.
- The ticket export needs a column linking each ticket to a roadmap ID (`roadmap_id`, `item`,
  `feature`, `linked` or `epic`).

## Run it in CI

There is no hosted service. To check a roadmap-as-code repo on every pull request, install the
CLI in a workflow and gate on the HiPPO share or the number of untraceable items. Full example:
[examples/github-workflow.yml](examples/github-workflow.yml).

```yaml
- run: python -m pip install hippo-detector
- run: hippo-detector roadmap/roadmap.csv -e research --out-dir hippo-report -q --fail-over 50 --max-unknown 5
```

## Use it from your AI agent

The [Agent Skill](skill/hippo-detector/SKILL.md) tells the agent to run the deterministic CLI
and then write commentary: exec requests with nothing behind them and the cheapest evidence
that would settle each, untraceable items, parity without customer pull, effort balance.

| Harness | Install |
|---|---|
| Claude Code | `cp -r skill/hippo-detector ~/.claude/skills/` |
| Codex CLI | add `skill/hippo-detector/SKILL.md` to your `AGENTS.md` (or reference it from there) |
| Cursor | add `skill/hippo-detector/SKILL.md` as a project rule (`.cursor/rules/hippo-detector.md`) |
| Gemini CLI | reference `skill/hippo-detector/SKILL.md` from your `GEMINI.md` |

Then ask: *"How much of roadmap/2027-h1.csv is HiPPO-driven? Use ./research and tickets.csv."*

## Why not Productboard, Aha! or just asking a chatbot?

Productboard, Aha! and Jira Product Discovery can link insights to features, but only when
someone links them, and none of them tells you what share of the roadmap has no customer or
data behind it. Dovetail and Enterpret hold the evidence but never read the roadmap. A chatbot
will guess at origins differently on every run and may invent a source. hippo-detector is a
free, local, deterministic check over the exports you already have: the same file gives the
same tags, every tag shows its reasons, and nothing leaves your machine.

## Privacy

- Runs entirely on your machine. No login, no telemetry, no network calls by default.
- People are reported by role. The requester column is never printed; names used as
  requesters in item text are printed as "a named person".
- `--redact` masks emails and phone numbers everywhere; `--redact-names "Acme,Dana"` masks
  listed names in titles, descriptions, reasons and the LLM payload.
- The HTML report is self-contained, has no JavaScript and loads nothing remote.
- `--llm` is opt-in. It sends **only** the ID, title and description of unknown or
  low-confidence items (at most 25), with names masked. It never sends the requester column,
  notes, evidence files or tickets, and prints what it is about to send. Keys come from env
  vars and are never stored.

## Configuration

| Setting | How |
|---|---|
| Evidence folder | `--evidence ./research` (files mention item IDs; up to 2 MiB each) |
| Ticket export | `--tickets tickets.csv` (a column links tickets to roadmap IDs) |
| Competitors | `--competitors "Jobber,ServiceTitan"` or `competitors` in a rule pack |
| Unknown threshold | `--min-score 1.5` (raise it to tag fewer items) |
| Custom rules | `--rules team-rules.json` ([example](examples/rules-example.json), see [CONTRIBUTING](CONTRIBUTING.md#rule-packs-without-code)) |
| LLM provider | `ANTHROPIC_API_KEY` (default model `claude-sonnet-5-5`), or `OPENAI_API_KEY` + `OPENAI_BASE_URL` + `--model`, or `OLLAMA_HOST` + `--model`; override the model with `HIPPO_MODEL` |
| LLM authority | `--llm` = labelled suggestions only; `--llm-override` lets the model retag unknown and low-confidence items, never as an exec request |

## Roadmap

- Importers that read Productboard and Aha! insight links directly from their API exports
- Linear and Jira adapters behind flags (stdlib HTTPS, recorded fixtures in tests)
- Drift over time: compare two snapshots and show how the DNA moved
- Lexical matching of evidence to items without IDs, with a confidence floor
- A read-only web viewer that runs the same rules in the browser

## Contributing

Signals are plain regex data, so adding a wording cue or a column alias is a small PR. See
[CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md) and
[SECURITY.md](SECURITY.md). To record a terminal demo, run `vhs docs/demo.tape`
([vhs](https://github.com/charmbracelet/vhs)).

## Part of the PM tools family

Free, local-first, deterministic tools for product people:

- [momtest-lint](https://github.com/yashkkapilesh/momtest-lint)
- [contradiction-miner](https://github.com/yashkkapilesh/contradiction-miner)
- [pulse](https://github.com/yashkkapilesh/pulse)
- [churn-autopsy](https://github.com/yashkkapilesh/churn-autopsy)
- [interview-copilot](https://github.com/yashkkapilesh/interview-copilot)
- [prdroast](https://github.com/yashkkapilesh/prdroast)
- [reqlint](https://github.com/yashkkapilesh/reqlint)
- [spec-bridge](https://github.com/yashkkapilesh/spec-bridge)
- [receipts](https://github.com/yashkkapilesh/receipts)
- [edge-oracle](https://github.com/yashkkapilesh/edge-oracle)
- [spec-drift](https://github.com/yashkkapilesh/spec-drift)
- [trace-graph](https://github.com/yashkkapilesh/trace-graph)
- [rice-calibrate](https://github.com/yashkkapilesh/rice-calibrate)
- [hippo-detector](https://github.com/yashkkapilesh/hippo-detector): **this repo**
- [premortem](https://github.com/yashkkapilesh/premortem)
- [roadmap-timemachine](https://github.com/yashkkapilesh/roadmap-timemachine)
- [statusd](https://github.com/yashkkapilesh/statusd)
- [decision-ledger](https://github.com/yashkkapilesh/decision-ledger)
- [meeting-receipt](https://github.com/yashkkapilesh/meeting-receipt)
- [alignment-radar](https://github.com/yashkkapilesh/alignment-radar)
- [exec-lens](https://github.com/yashkkapilesh/exec-lens)
- [ab-sanity](https://github.com/yashkkapilesh/ab-sanity)
- [track-audit](https://github.com/yashkkapilesh/track-audit)
- [metric-tree](https://github.com/yashkkapilesh/metric-tree)
- [launch-gate](https://github.com/yashkkapilesh/launch-gate)
- [post-launch-review](https://github.com/yashkkapilesh/post-launch-review)
- [screen2process](https://github.com/yashkkapilesh/screen2process)
- [uat-runner](https://github.com/yashkkapilesh/uat-runner)
- [rules-archaeologist](https://github.com/yashkkapilesh/rules-archaeologist)
- [change-impact](https://github.com/yashkkapilesh/change-impact)
- [pm-wrapped](https://github.com/yashkkapilesh/pm-wrapped)
- [pm-bench](https://github.com/yashkkapilesh/pm-bench)
- [product-sense-daily](https://github.com/yashkkapilesh/product-sense-daily)
- [pm-interview-gym](https://github.com/yashkkapilesh/pm-interview-gym)
- [product-md](https://github.com/yashkkapilesh/product-md)

If hippo-detector helped you have a calmer roadmap conversation, a star helps other PMs find it.

## License

[MIT](LICENSE) © 2026 yashkkapilesh

The HTML report and share card embed two fonts under the SIL Open Font License 1.1:
Schibsted Grotesk and JetBrains Mono. Their licences ship next to the font files in
[src/hippo_detector/assets/fonts/](src/hippo_detector/assets/fonts/).
