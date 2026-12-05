import json

import pytest

from hippo_detector.roadmap import (
    load_roadmap,
    map_columns,
    parse_csv_text,
    parse_effort,
    parse_json_text,
    roadmap_title,
)


def test_column_aliases_are_case_and_punctuation_insensitive():
    cols = map_columns(["Issue Key", "Feature Name", "Requested By", "Story Points", "Quarter"])
    assert cols == {"id": "Issue Key", "title": "Feature Name", "source": "Requested By",
                    "effort": "Story Points", "timeframe": "Quarter"}


def test_csv_with_bom_and_semicolons():
    items = parse_csv_text("﻿key;summary;votes\nA-1;Offline mode;12\nA-2;Dark mode;\n")
    assert [i.id for i in items] == ["A-1", "A-2"]
    assert items[0].customers == 12 and items[1].customers is None
    assert items[0].row == 2


def test_rows_without_title_are_skipped_and_ids_generated():
    items = parse_csv_text("title,notes\nOne,x\n,orphan\nTwo,y\n")
    assert [i.title for i in items] == ["One", "Two"]
    assert items[0].id == "#1"


def test_duplicate_ids_get_suffixes():
    items = parse_csv_text("id,title\nX-1,A\nX-1,B\n")
    assert [i.id for i in items] == ["X-1", "X-1-2"]


def test_missing_title_column_is_an_error():
    with pytest.raises(ValueError, match="title column"):
        parse_csv_text("id,owner\n1,someone\n")


@pytest.mark.parametrize(("raw", "value"), [("M", 3.0), ("xl", 8.0), ("5", 5.0),
                                            ("2.5 weeks", 2.5), ("", None), ("huge", None)])
def test_effort_parsing(raw, value):
    assert parse_effort(raw) == value


def test_json_roadmap_with_items_key():
    data = {"items": [{"id": "F-1", "name": "Export", "labels": ["parity", "q3"]}]}
    items = parse_json_text(json.dumps(data))
    assert items[0].title == "Export" and items[0].tags == "parity; q3"


def test_oversized_file_is_refused(tmp_path, monkeypatch):
    import hippo_detector.roadmap as rm

    p = tmp_path / "big.csv"
    p.write_text("title\n" + "x\n" * 100, encoding="utf-8")
    monkeypatch.setattr(rm, "MAX_BYTES", 50)
    with pytest.raises(ValueError, match="larger"):
        load_roadmap(p)


def test_roadmap_title_from_file_name():
    assert roadmap_title("roadmap-2027-h1.csv") == "Roadmap 2027 H1"
    assert roadmap_title("q3_plan.json") == "Q3 Plan"
