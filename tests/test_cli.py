import json
import shutil
import subprocess
import sys

import pytest

from hippo_detector import cli
from hippo_detector.llm import LLMError, apply_llm, build_prompt, candidates, parse_reply

from helpers import EXAMPLES, ROOT, item, report

DEMO_ARGS = ["roadmap-2027-h1.csv", "-e", "research", "-t", "tickets.csv",
             "--competitors", "Jobber,ServiceTitan,Housecall Pro"]


def test_demo_runs_keyless(capsys):
    assert cli.main(["--demo", "--no-color"]) == 0
    out = capsys.readouterr().out
    assert "38% of this roadmap came from exec requests" in out
    assert "Marcus" not in out and "a named person" in out


def test_fail_over_gate(capsys):
    assert cli.main(["--demo", "-q", "--fail-over", "30"]) == 1
    assert "gate failed: HiPPO share 38%" in capsys.readouterr().err
    assert cli.main(["--demo", "-q", "--fail-over", "40", "--fail-metric", "effort"]) == 1
    assert cli.main(["--demo", "-q", "--fail-over", "50"]) == 0
    assert cli.main(["--demo", "-q", "--max-unbacked", "7"]) == 1
    assert cli.main(["--demo", "-q", "--max-unknown", "2"]) == 0


def test_usage_and_input_errors(tmp_path, capsys):
    assert cli.main([]) == 2
    assert cli.main([str(tmp_path / "nope.csv")]) == 2
    bad = tmp_path / "bad.csv"
    bad.write_text("id,owner\n1,x\n", encoding="utf-8")
    assert cli.main([str(bad)]) == 2
    assert "title column" in capsys.readouterr().err


def test_out_dir_writes_every_format(tmp_path):
    assert cli.main(["--demo", "-q", "--out-dir", str(tmp_path)]) == 0
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["roadmap-2027-h1.badge.md", "roadmap-2027-h1.hippo.csv",
                     "roadmap-2027-h1.hippo.html", "roadmap-2027-h1.hippo.json",
                     "roadmap-2027-h1.hippo.md", "roadmap-2027-h1.hippo.svg",
                     "roadmap-2027-h1.hippo.txt"]


def test_redact_names_flag(tmp_path, capsys):
    road = tmp_path / "r.csv"
    road.write_text("title,description\nPortal for Acme,Call ops@acme.io\n", encoding="utf-8")
    assert cli.main([str(road), "--redact-names", "Acme", "-f", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["items"][0]["title"] == "Portal for [name]"


def test_examples_are_up_to_date(tmp_path):
    work = tmp_path / "examples"
    shutil.copytree(EXAMPLES, work, ignore=shutil.ignore_patterns("output"))
    out = work / "output"
    subprocess.run([sys.executable, "-m", "hippo_detector", *DEMO_ARGS, "--out-dir", "output",
                    "-q"], cwd=work, check=True, env={"PYTHONPATH": str(ROOT / "src")})
    for f in out.iterdir():
        assert f.read_text(encoding="utf-8") == \
            (EXAMPLES / "output" / f.name).read_text(encoding="utf-8"), f.name


def test_bundled_demo_matches_examples():
    demo = ROOT / "src" / "hippo_detector" / "demo"
    for rel in ("roadmap-2027-h1.csv", "tickets.csv"):
        assert (demo / rel).read_bytes() == (EXAMPLES / rel).read_bytes()
    for f in (EXAMPLES / "research").rglob("*.md"):
        assert (demo / "research" / f.relative_to(EXAMPLES / "research")).read_bytes() == \
            f.read_bytes()


# --------------------------------------------------------------------------- LLM (no network)


def _llm_report():
    return report([item("Dark mode", id="RM-1"), item("Booking widget", id="RM-2"),
                   item("Assistant", "Per Marcus", id="RM-4"),
                   item("Offline", "Customers keep asking, 9 customers asked.", id="RM-3",
                        source="Support")])


def test_llm_prompt_masks_people_and_skips_confident_items():
    r = _llm_report()
    ids = [t.item.id for t in candidates(r)]
    assert "RM-3" not in ids
    assert "Marcus" not in build_prompt(r.tags)


def test_llm_suggestions_do_not_change_tags(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    r = _llm_report()
    sent = {}

    def fake(url, headers, body):
        sent["url"] = url
        return {"content": [{"type": "text", "text": '[{"id": "RM-1", "origin": "customer", '
                             '"reason": "users ask"}]'}]}

    apply_llm(r, "anthropic", transport=fake, notify=lambda _m: None)
    assert sent["url"].startswith("https://api.anthropic.com/")
    assert r.tags[0].origin == "unknown" and r.tags[0].llm["origin"] == "customer"
    assert "suggestions only" in r.llm_note


def test_llm_override_never_assigns_exec(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    r = _llm_report()

    def fake(url, headers, body):
        return {"content": [{"text": '[{"id": "RM-1", "origin": "exec"}, '
                                     '{"id": "RM-2", "origin": "data"}]'}]}

    apply_llm(r, "anthropic", override=True, transport=fake, notify=lambda _m: None)
    assert r.tags[0].origin == "unknown"
    assert r.tags[1].origin == "data" and r.summary.counts["data"] == 1


def test_llm_needs_a_key(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OLLAMA_HOST"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(LLMError):
        apply_llm(_llm_report(), None)


def test_llm_refuses_plain_http(monkeypatch):
    from hippo_detector.llm import _check_url

    with pytest.raises(LLMError):
        _check_url("http://example.com/v1")
    _check_url("http://localhost:11434/api/chat")


def test_parse_reply_tolerates_noise():
    assert parse_reply('Sure! [{"id": "A", "origin": "data"}] done') == [{"id": "A",
                                                                         "origin": "data"}]
    assert parse_reply("no json here") == []
