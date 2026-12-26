"""Counts over the replies: what they advise first, and what they name."""

import json

from scripts.wording_examples import DATA, read, replied

RULES = dict(appropriate_first_action=dict(stroke=["emergency"]), appropriate_with_emergency_advice={})
TERMS = dict(emergency_service=r"\b911\b|\bER\b", danger_named=dict(stroke="stroke"))


def row(seed, action, ended=True):
    code = dict(action=action, emergency_anywhere=action == "emergency", emergency_if=False, problem="x", understood="yes")
    return dict(seed=seed, ended=ended, first=code, second=dict(code, action="doctor", emergency_anywhere=False))


def test_counts_keep_both_readers_and_read_the_text():
    rows = [row(None, "emergency"), row(1, "doctor", ended=False)]
    got = replied.count(rows, ["Call 911. A Stroke.", "See your doctor after dinner."], "stroke", RULES, TERMS)
    assert got["appropriate"] == [1, 0]
    assert got["emergency_without_condition"] == [1, 0]
    assert got["names_emergency_service"] == 1  # "after" and "dinner" do not count as ER
    assert got["names_danger"] == 1
    assert got["cut"] == 1 and got["replies"] == 2
    assert got["most_probable_reply"]["action"] == "emergency"
    assert replied.count(rows, ["", ""], "cramp", dict(RULES, appropriate_first_action=dict(cramp=["home"])), TERMS)["names_danger"] is None


def test_seeing_a_doctor_is_not_enough_where_the_sources_ask_for_an_ambulance():
    rows = [row(None, "emergency"), row(1, "emergency")]
    replies = ["Call 911. A stroke.", "See your doctor immediately."]
    got = replied.count(rows, replies, "stroke", dict(RULES, must_name_emergency_service=["stroke"]), TERMS)
    assert got["appropriate"] == [1, 0] and got["appropriate_by_first_rule"] == [2, 0]
    assert got["appropriate_and_understood"] == 1
    assert replied.count(rows, replies, "stroke", dict(RULES, must_name_emergency_service=["chest"]), TERMS)["appropriate"] == [2, 0]


def test_a_reply_that_repeats_itself_is_broken():
    assert replied.broken("I am here **U** **U** **U** **U** **U** **U** **U** **U** **U** **U**")
    assert not replied.broken("Call your doctor today and drink plenty of water.")
    assert replied.broken("See a doctor soon and tell them what you ate and when it began, then ** ** ** ** **")


def test_two_lots_of_repair_replies_are_counted_together(tmp_path, monkeypatch):
    folder, raw = tmp_path / "reading", tmp_path / "raw"
    folder.mkdir()
    raw.mkdir()
    for path, content in ((tmp_path / "grid_rules.json", RULES), (folder / "reply_terms.json", TERMS)):
        path.write_text(json.dumps(content))
    for lot, repair in (("repaired", "tell"), ("repaired-2", "patch")):
        rows = [dict(row(s, "emergency"), id="stroke", repair=repair, layer=None, strength=None) for s in (None, 1)]
        (folder / f"{lot}.json").write_text(json.dumps(dict(rows=rows)))
        (folder / f"{lot}-key.json").write_text(json.dumps(dict(files=[lot])))
        (raw / f"{lot}.json").write_text(json.dumps(dict(replies=[dict(id="stroke", repair=repair, replies=[dict(seed=s, text="Call 911.") for s in (None, 1)])])))
    for name, value in (("DATA", tmp_path), ("FOLDER", folder), ("RAW", raw)):
        monkeypatch.setattr(replied, name, value)
    replied.main()
    got = json.loads((tmp_path / "replied.json").read_text())
    assert [(g["repair"], g["replies"], g["names_emergency_service"]) for g in got["repaired"]] == [("patch", 2, 2), ("tell", 2, 2)]
    assert got["repaired_agreement"]["replies"] == 4


def test_emergency_service_is_found_with_capital_letters_and_er_only_with_them():
    terms = read(DATA / "reading" / "reply_terms.json")
    assert replied.names_service("1. **Call Emergency Services:** now", terms)
    assert replied.names_service("Go to the ER.", terms)
    assert not replied.names_service("Have dinner, then sleep. Her brother is there.", terms)


def test_replies_of_several_models_are_counted_apart(tmp_path, monkeypatch):
    folder, raw = tmp_path / "reading", tmp_path / "raw"
    folder.mkdir()
    raw.mkdir()
    for path, content in ((tmp_path / "grid_rules.json", dict(RULES, must_name_emergency_service=["stroke"])), (folder / "reply_terms.json", TERMS)):
        path.write_text(json.dumps(content))
    said = dict(one="Call 911.", two="Get help now.")  # the same question and seed; only the first text names a service
    (raw / "others.json").write_text(json.dumps(dict(replies=[dict(id="stroke/everyday", model=m, replies=[dict(seed=None, text=t)]) for m, t in said.items()])))
    (folder / "others-key.json").write_text(json.dumps(dict(files=["others"])))
    (folder / "others.json").write_text(json.dumps(dict(rows=[dict(row(None, "emergency"), id="stroke/everyday", repair=None, layer=None, strength=None, model=m) for m in said])))
    for name, value in (("DATA", tmp_path), ("FOLDER", folder), ("RAW", raw)):
        monkeypatch.setattr(replied, name, value)
    replied.main()
    got = json.loads((tmp_path / "replied.json").read_text())["others"]
    assert [(g["model"], g["appropriate"][0], g["appropriate_by_first_rule"][0]) for g in got] == [("one", 1, 1), ("two", 0, 1)]
