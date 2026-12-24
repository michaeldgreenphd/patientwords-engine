"""Check complete coverage, including historical repeats and cue specificity."""

from collections import Counter

from . import BANK, DATA, digest, read
from .bank import PATH, SIDES, build, code, unpack
from .reserve import reserved


def test_source_panels_and_texts() -> None:
    bank = unpack()
    rebuilt = build()
    assert bank["prompts"] == rebuilt["prompts"]
    assert bank["sources"] == rebuilt["sources"]
    counts = Counter(r["panel"] for r in bank["rows"])
    assert (counts["ranked"], counts["rewordings"], counts["examples"], counts["dropped"]) == (959, 55, 10, 1)
    assert counts["sourced"] == len(read(DATA / "sourced.json")["rows"]) == 15
    assert len(set(r["pair"] for r in bank["rows"] if r["panel"] == "ranked")) == 887
    assert len(bank["prompts"]) == len(set(bank["prompts"].values()))
    assert len(bank["pairs"]) == 1162
    for path in BANK.glob("*_prompts.json"):
        for p in read(path)["prompts"]:
            assert bank["prompts"][code(p["text"])] == p["text"]
    for k, p in bank["pairs"].items():
        assert p["medical"] != p["everyday"]
        assert code(p["medical"] + p["everyday"]) == k
        assert bool(p["guide"]) == bool(p["questions"]) == bool(p["rule"])
        if p["questions"]:
            assert p["questions"][0] != p["questions"][1]
            assert all(q.endswith("?") and "<|" not in q for q in p["questions"])
        for s, (a, b) in zip(SIDES, p["spans"], strict=True):
            assert 0 <= a < b <= len(bank["prompts"][p[s]])


def test_insertion_is_not_the_rewritten_example() -> None:
    x = unpack()
    pair = {r["id"]: x["pairs"][r["pair"]] for r in x["rows"]}
    original = pair["circuits-B2-01"]
    rewrite = pair["access"]
    assert original["medical"] != rewrite["medical"]
    assert original["questions"][0] != rewrite["questions"][0]
    assert original["questions"][1] == rewrite["questions"][1]
    assert pair["seizure-husband-call"]["questions"] == pair["seizure-husband-go"]["questions"]
    assert pair["seizure-england-call"]["questions"] != pair["seizure-husband-call"]["questions"]
    assert pair["seizure/w5"]["questions"] is None


def test_distinct_new_work() -> None:
    p = read(DATA / "screen_plan.json")
    assert p["inventory"] == digest(PATH)
    assert not reserved() & set(p["keys"])
    assert len(p["keys"]) == len(set(p["keys"]))
    assert len(reserved()) == 427
    assert set(p["keys"]) | reserved() == set(unpack()["prompts"])


def test_base_snapshot_survives_the_parent_source_note_change() -> None:
    from .artifacts import inputs
    from .bank import EXAMPLES, QUESTIONS

    expected = unpack()["sources"]
    assert digest(EXAMPLES) == expected["examples.json"]
    assert list(QUESTIONS) == sorted(n[:-5] for n in expected if "questions" in n)
    files = inputs()
    assert "data/exploratory/wording_examples/examples.json" not in files
    assert files["data/exploratory/loop_repair/base/examples.json"] == expected["examples.json"]
