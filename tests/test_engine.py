import json

import pytest

from hippo_detector.engine import Options, snippet, tag_item
from hippo_detector.evidence import classify, load_tickets
from hippo_detector.models import COMPETITOR, CUSTOMER, DATA, EXEC, TECHDEBT, UNKNOWN
from hippo_detector.rules import load_ruleset

from helpers import item, report, tag, write_corpus


@pytest.mark.parametrize(("description", "origin"), [
    ("The CEO asked for this after the offsite.", EXEC),
    ("Per the CMO, refresh the look.", EXEC),
    ("Strategic bet from the leadership offsite.", EXEC),
    ("Customers keep asking for monthly billing.", CUSTOMER),
    ("Funnel data shows a 31% drop-off at checkout.", DATA),
    ("Jobber has this and it is table stakes.", COMPETITOR),
    ("Postgres 12 reaches end of life; migrate before November.", TECHDEBT),
])
def test_text_signals_pick_the_right_origin(description, origin):
    assert tag("Item", description).origin == origin


def test_no_signal_means_unknown_with_zero_confidence():
    t = tag("Dark mode")
    assert t.origin == UNKNOWN and t.confidence == 0 and t.level == "none"


def test_negated_customer_cue_is_not_evidence():
    t = tag("Crypto payments", "Founder idea. No customer has asked yet.", source="Founder")
    assert t.origin == EXEC and t.unbacked_exec
    assert not [s for s in t.signals if s.origin == CUSTOMER]


def test_ties_never_go_to_exec():
    from dataclasses import replace

    rs = load_ruleset()
    rs.tags[1] = replace(rs.tags[1], weight=3.0)  # tag-customer now ties source-exec
    t = tag_item(item("X", source="CEO", tags="customer"), Options(rules=rs))
    assert t.scores[EXEC] == t.scores[CUSTOMER] and t.origin == CUSTOMER


def test_source_column_reports_role_never_raw_value():
    t = tag("X", source="Dana Whitfield (VP Product)")
    assert t.origin == EXEC
    text = " ".join(s.reason for s in t.signals)
    assert "Dana" not in text and "(VP)" in text


def test_vp_sales_is_an_exec_request_not_sales_pull():
    t = tag("Dashboard", source="VP Sales")
    assert t.origin == EXEC and t.backing == 0


def test_named_person_is_masked_in_reasons():
    t = tag("Assistant", "Per Marcus, we need an assistant that just knows.", source="Marcus")
    assert t.origin == EXEC
    reasons = " ".join(s.reason for s in t.signals)
    assert "Marcus" not in reasons and "a named person" in reasons


def test_team_words_are_not_people():
    t = tag("Exports", "Customers asked for exports. Support wants it too.")
    assert t.origin == CUSTOMER
    assert not [s for s in t.signals if s.rule in ("per-person", "person-asked")]


def test_votes_column_scales_customer_weight():
    few = tag("X", customers=1).scores[CUSTOMER]
    many = tag("X", customers=40).scores[CUSTOMER]
    assert 1.5 < few < many <= 4.0


def test_named_competitor_from_list():
    t = tag("Inventory", "Like Acme does it", competitors=["Acme"])
    assert any(s.rule == "named-competitor" for s in t.signals)


def test_evidence_folder_quotes_back_an_exec_request(tmp_path):
    corpus = write_corpus(tmp_path, {
        "interviews/owner.md": '> "I would pay for voice notes tomorrow, honestly." (RM-1)\n',
        "metrics/usage.md": "RM-1 is unrelated to RM-10.\n",
    })
    t = tag("Voice notes", "The CEO asked for it.", corpus=corpus)
    assert t.origin == EXEC and t.backed and not t.unbacked_exec
    corpus_sig = next(s for s in t.signals if s.rule == "corpus-customer")
    assert "1 customer quote mentions RM-1" in corpus_sig.reason
    assert corpus_sig.where == "interviews/owner.md:1"


def test_item_id_matching_is_word_bounded(tmp_path):
    corpus = write_corpus(tmp_path, {"interviews/a.md": "We discussed RM-10 and RM-1x.\n"})
    assert not [s for s in tag("X", corpus=corpus).signals if s.rule.startswith("corpus")]


def test_evidence_column_found_broken_and_unchecked(tmp_path):
    corpus = write_corpus(tmp_path, {"metrics/funnel.md": "numbers\n"})
    t = tag("X", evidence="metrics/funnel.md; missing.md", corpus=corpus)
    assert t.origin == DATA and t.broken_refs == ["missing.md"]
    unchecked = tag("X", evidence="interviews/acme.md")
    sig = next(s for s in unchecked.signals if s.rule == "evidence-customer")
    assert "not checked" in sig.reason and sig.weight == 1.0


def test_file_classification_by_name():
    assert classify("interviews/acme.md", ".md") == CUSTOMER
    assert classify("metrics/retention.md", ".md") == DATA
    assert classify("competitor-teardown.md", ".md") == COMPETITOR
    assert classify("misc.csv", ".csv") == DATA


def test_ticket_export_counts_per_item(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("id,subject,roadmap_id\nZD-1,a,RM-1\nZD-2,b,RM-1\nZD-3,c,RM-9\n",
                 encoding="utf-8")
    tickets = load_tickets(p)
    t = tag("X", tickets=tickets, links="ZD-3")
    rules = {s.rule for s in t.signals}
    assert {"ticket-export", "linked-tickets"} <= rules and t.origin == CUSTOMER
    assert tickets.total == 3


def test_ticket_export_needs_link_column(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("id,subject\nZD-1,a\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no column linking"):
        load_tickets(p)


def test_external_evidence_urls_are_classified():
    t = tag("X", evidence="https://app.dovetail.com/projects/123")
    assert t.origin == CUSTOMER and "not checked" in t.signals[0].reason


def test_confidence_is_bounded_and_mixed_signals_lower_it():
    clear = tag("X", "The CEO asked for it.", source="CEO", tags="exec")
    mixed = tag("X", "The CEO asked for it. Customers keep asking too.")
    assert clear.confidence <= 97
    assert mixed.confidence < clear.confidence


def test_custom_rule_pack(tmp_path):
    p = tmp_path / "rules.json"
    p.write_text(json.dumps({"rules": [{"id": "okr", "origin": "exec", "weight": 3,
                                        "regex": "\\bOKR from\\b"}],
                             "competitors": ["Globex"]}), encoding="utf-8")
    rs = load_ruleset(p)
    t = tag_item(item("X", "OKR from the top"), Options(rules=rs))
    assert t.origin == EXEC and rs.competitors == ["Globex"]


@pytest.mark.parametrize("bad", [[{"regex": "x", "origin": "unknown"}],
                                 [{"origin": "exec"}], [{"regex": "x", "origin": "exec",
                                                          "weight": "lots"}]])
def test_invalid_rule_packs_are_rejected(tmp_path, bad):
    p = tmp_path / "rules.json"
    p.write_text(json.dumps({"rules": bad}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_ruleset(p)


def test_summary_shares_effort_and_dna():
    items = [item("A", "The CEO asked for it.", id="A", effort=8),
             item("B", "Customers keep asking.", id="B", effort=2),
             item("C", id="C")]
    r = report(items)
    s = r.summary
    assert s.dna == "HCU"
    assert s.counts[EXEC] == 1 and round(s.shares[EXEC]) == 33
    # C has no effort, so it gets the median (5): 8 / 15
    assert round(s.effort_shares[EXEC]) == 53
    assert s.unbacked_exec == 1 and s.backed == 1


def test_effort_shares_need_effort_on_half_the_items():
    r = report([item("A", id="A", effort=3), item("B", id="B"), item("C", id="C")])
    assert r.summary.effort_shares is None


def test_snippet_is_short_and_ellipsized():
    import re

    text = "word " * 40 + "the CEO asked for it " + "word " * 40
    m = re.search("CEO asked", text)
    out = snippet(text, m)
    assert out.startswith("…") and out.endswith("…") and len(out) < 90


def test_same_input_same_tags():
    a = report([item("A", "The CEO asked.", id="A"), item("B", "Funnel drop-off.", id="B")])
    b = report([item("A", "The CEO asked.", id="A"), item("B", "Funnel drop-off.", id="B")])
    assert [(t.origin, t.confidence) for t in a.tags] == [(t.origin, t.confidence)
                                                           for t in b.tags]
