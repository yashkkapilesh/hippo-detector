# Changelog

## Unreleased

- Improve report navigation, keyboard focus, mobile controls, and print behavior while retaining the tool-specific visual system.

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-05

### Added
- `hippo-detector` CLI (Python 3.10+, standard library only): reads a roadmap export (CSV or
  JSON from Productboard, Aha!, Jira, Linear, Notion or a spreadsheet; column names are matched
  by alias) and tags every item by origin: customer evidence, product data, exec request
  (HiPPO), competitor parity, tech debt or unknown.
- Deterministic signals with weights: source/requester column (reported by role only), item
  wording ("the CEO asked", "per the CMO", "customers keep asking", "funnel drop-off",
  "parity", "end of life"), tags, ticket IDs and evidence URLs, an evidence folder whose files
  mention item IDs (customer quotes counted), a ticket export, and a votes column.
- Confidence (0 to 100) and plain-English reasons for every tag; exec requests with no
  customer or data evidence are flagged; ties never go to exec requests.
- Names are never printed: "per Marcus" is reported as "per [a named person]"; `--redact` and
  `--redact-names` mask emails, phone numbers and listed names everywhere.
- Roadmap DNA: one letter per item and the sum by items and by effort.
- Outputs: terminal, Markdown, JSON, CSV (formula-injection safe), self-contained HTML report
  (no JavaScript, strict CSP, light and dark), 1200x630 SVG share card and a shields.io badge;
  `--out-dir` writes them all.
- CI gates: `--fail-over`, `--fail-metric`, `--max-unbacked`, `--max-unknown`.
- JSON rule packs (`--rules`) and competitor lists (`--competitors`).
- Optional BYOK LLM pass (`--llm`, `--llm-override`) for unknown and low-confidence items via
  Anthropic, OpenAI-compatible or Ollama endpoints; it can never tag an exec request.
- Agent Skill (`skill/hippo-detector/SKILL.md`), keyless demo (`hippo-detector --demo`),
  example roadmap, evidence folder, ticket export and committed outputs.

[Unreleased]: https://github.com/yashkkapilesh/hippo-detector/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yashkkapilesh/hippo-detector/releases/tag/v0.1.0
