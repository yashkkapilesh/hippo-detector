from hippo_detector.engine import Options, analyze
from hippo_detector.redact import Redactor, find_people, mask_people

from helpers import item


def test_mask_people_keeps_roles_and_teams():
    assert mask_people("Per Marcus, ship it") == "Per [a named person], ship it"
    assert mask_people("Dana asked for exports") == "[a named person] asked for exports"
    assert mask_people("Customers asked and Sales wants it") == \
        "Customers asked and Sales wants it"
    assert mask_people("per the CEO") == "per the CEO"


def test_find_people():
    assert find_people("Per Priya Shah, and Leo wants it; Support asked") == ["Priya Shah", "Leo"]


def test_redactor_masks_email_phone_and_names():
    r = Redactor(True, ["Acme Corp"])
    out = r("Mail jo@example.com or +1 (415) 555-0100 about Acme Corp, version 1.2.3")
    assert "[email]" in out and "[phone]" in out and "[name]" in out and "1.2.3" in out


def test_redactor_off_by_default_but_names_list_still_applies():
    assert Redactor()("jo@example.com") == "jo@example.com"
    assert Redactor(False, ["Zed"])("Zed wants") == "[name] wants"


def test_redaction_applies_to_item_text():
    r = analyze([item("Call jo@example.com", "Per Marcus")],
                Options(redactor=Redactor(True)))
    assert r.tags[0].item.title == "Call [email]"
