# Contributing to hippo-detector

Thanks for helping make roadmaps easier to explain. Contributions of every size are welcome:
a wording cue your company uses ("came out of the QBR"), a column alias for your roadmap tool,
an evidence file type, or a bug report with a one-row repro.

## Dev setup

```bash
git clone https://github.com/yashkkapilesh/hippo-detector && cd hippo-detector
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
hippo-detector --demo
```

Runtime code must stay **standard library only** (Python 3.10+). `pytest` and `ruff` are
dev-only.

## Run the checks

```bash
ruff check .
python -m pytest -q
# if your change affects output, regenerate the committed examples:
cd examples
hippo-detector roadmap-2027-h1.csv -e research -t tickets.csv \
  --competitors "Jobber,ServiceTitan,Housecall Pro" --out-dir output -q
```

If the HTML or card changes, refresh `docs/report.png` (1280x800 at device scale factor 2)
with Playwright or any browser. To record a terminal demo GIF, run `vhs docs/demo.tape`
([vhs](https://github.com/charmbracelet/vhs)).

The bundled demo (`src/hippo_detector/demo/`) is a copy of `examples/roadmap-2027-h1.csv`,
`examples/tickets.csv` and `examples/research/`; a test fails if they drift.

## Project layout

| Module | What it does |
|---|---|
| `roadmap.py` | CSV/JSON roadmap exports to items; **column aliases** live here |
| `rules.py` | **Every signal as data**: wording, source column, tags, URL hints (start here) |
| `evidence.py` | Evidence folder passages, file classification, ticket export |
| `engine.py` | Signals to scores to an origin, confidence and reasons; the summary |
| `redact.py` | People masking ("a named person") and `--redact` |
| `llm.py` | Optional BYOK LLM pass |
| `report/` | Text, Markdown, JSON, CSV, HTML, SVG card; `common.py` has the finding and text fitting |

## How to add a rule

Rules are plain data in `src/hippo_detector/rules.py`:

```python
Rule.make("qbr-ask", EXEC, 2.5, r"\bcame out of the qbr\b", "came from an exec forum")
```

- `TEXT_RULES` match the item title, description and notes.
- `SOURCE_RULES` match the requester/source column. Their reasons must name a role or a
  category, never echo the raw value.
- `TAG_RULES` match the tags/labels column.
- `URL_HINTS` classify evidence links by the tool's domain.
- Column aliases are in `roadmap.ALIASES`; evidence file naming is in `evidence.KIND_PATTERNS`.

Weights: 3 for an explicit statement of origin, 2 for a strong cue, 1 to 1.5 for a
supporting cue. Every rule PR needs a test with at least two rows that should match and one
that should not (see `tests/test_engine.py`). Keep regexes linear (no nested quantifiers) and
use roles, never real names, in tests and examples.

### Rule packs without code

Teams can ship their own rules as JSON and load them with `--rules`
(see [examples/rules-example.json](examples/rules-example.json)):

```json
{
  "rules": [
    {"id": "qbr-ask", "origin": "exec", "weight": 2.5, "regex": "\\bcame out of the qbr\\b",
     "description": "came from an exec forum", "scope": "text"}
  ],
  "competitors": ["Jobber", "ServiceTitan"]
}
```

`origin` is one of `exec`, `customer`, `data`, `competitor`, `techdebt`; `scope` is `text`,
`source` or `tags`; weights are clamped to 0 to 5.

## Pull requests

- Small, focused PRs; show the before/after tag for a sample row.
- Update `CHANGELOG.md` under "Unreleased".
- By contributing you agree your work is released under the MIT License and that you follow
  the [Code of Conduct](CODE_OF_CONDUCT.md).
