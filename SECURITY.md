# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | Yes       |
| < 0.1   | No        |

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub private vulnerability reporting:
**Security → Report a vulnerability** on https://github.com/yashkkapilesh/hippo-detector.

- Acknowledgement within **3 business days**.
- Triage and severity assessment within **7 days**.
- Fix or mitigation for high/critical issues targeted within **30 days**, followed by a
  coordinated disclosure and a CHANGELOG entry crediting the reporter (if desired).

## Scope

In scope: the `hippo-detector` CLI and library (`src/hippo_detector`), the generated
HTML/SVG/CSV/JSON/Markdown reports and the Agent Skill instructions.

Out of scope: vulnerabilities in third-party LLM providers, or in roadmap, evidence and ticket
files that you choose to process.

## Threat model (local-first)

- **Inputs are untrusted.** Roadmap exports, evidence folders and ticket exports may come from
  anyone. hippo-detector never executes them: no `eval`/`exec`, no `pickle`, no shell, no YAML.
  Roadmaps are capped at 5 MiB and 5,000 rows, cells at 4,000 characters, evidence files at
  2 MiB each (50 MiB and 5,000 files per folder), ticket exports at 10 MiB. Symlinks and
  hidden folders in the evidence folder are skipped; JSON flattening is depth-limited.
- **Reports are XSS-safe.** Every roadmap-derived string is escaped in the HTML report and
  the SVG card. The HTML has no JavaScript and ships a strict Content-Security-Policy
  (`default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:`). The CSV
  output neutralises spreadsheet formula injection (`=`, `+`, `-`, `@`).
- **People.** Requester names are never printed. Capitalised names used as requesters
  ("per Marcus") are replaced by "a named person" in every output, the source column is
  reported by role only, and `--redact` / `--redact-names` mask emails, phone numbers and
  listed names everywhere, including the LLM payload.
- **No network by default.** The only network code is the optional `--llm` pass. It sends the
  ID, title and description of unknown or low-confidence items (at most 25), names masked;
  it requires HTTPS (plain HTTP only for `localhost`, e.g. Ollama) and has a 60-second
  timeout. API keys are read from environment variables and never written to disk, logs or
  reports.
- **Custom rules** (`--rules`) are regular expressions you supply; a pathological regex can
  be slow (ReDoS). Patterns are capped at 500 characters; only load rule files you trust.
