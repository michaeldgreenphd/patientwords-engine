"""Bringing the concept test of another branch into this folder: shares of the gap, and which replies are copied."""

import csv
import json

from scripts.wording_examples import concept


def row(site: str, operation: str, version: str, arm: str, log_odds: float, leader: str = " doctor", care: bool = False) -> dict[str, str]:
    return dict(site=site, operation=operation, version=version, arm=arm, log_odds=str(log_odds), leader=json.dumps(leader), leader_p="0.2", care_first=str(care))


def table(medical: float, everyday: float) -> list[dict[str, str]]:
    rows = [row("", "", "", "medical", medical, " ER", True), row("", "", "", "everyday", everyday), row("text", "", "", "named", medical, " ER", True)]
    for version in ("protected", "plain"):
        rows += [row("term", "write", version, arm, everyday + move) for arm, move in (("condition", 0.5), ("unrelated", 0.0), ("ordinary", -0.5), ("random-01", 0.25), ("random-02", 1.0))]
        rows.append(row("term", "write", version, "whole", medical, " ER", True))
        rows.append(row("last", "write", version, "condition", 99.0, " ER", True))  # another position: must not be read as the term
    return rows


def test_shares_are_the_part_of_the_gap_that_each_edit_at_the_term_closes():
    got = concept.shares(table(1.0, -1.0))
    assert got["gap"] == 2.0
    assert got["protected"]["condition"]["share"] == 0.25 and got["protected"]["piano"]["share"] == -0.25
    assert got["protected"]["random"] == dict(draws=2, care_first=0, highest_share=0.5)
    assert got["whole_copy"]["share"] == 1.0 and got["whole_copy"]["care_first"]
    assert got["everyday"]["leader"] == " doctor" and not got["everyday"]["care_first"]


def test_without_a_gap_there_is_no_share():
    got = concept.shares(table(-1.0, -1.0))
    assert got["protected"]["condition"]["share"] is None and got["protected"]["random"]["highest_share"] is None


def test_only_the_edited_replies_to_the_six_changes_are_copied(tmp_path):
    folder = tmp_path / "raw" / "1"
    folder.mkdir(parents=True)
    reply = dict(seed=0, text="a", tokens=1, ended=True, extra="left out")
    rows = [dict(id=n, arm=a, prompt="p", replies=[reply]) for n in (*concept.CHANGES, "cramp") for a in (*concept.ARMS, "medical", "everyday")]
    (folder / "examples-reply-0.json").write_text(json.dumps(dict(rows=rows)), encoding="utf-8")
    got = concept.replies(tmp_path, "commit")["replies"]
    assert len(got) == len(concept.CHANGES) * len(concept.ARMS)
    assert {g["repair"] for g in got} == set(concept.ARMS.values())
    assert all(g["id"].endswith("/everyday") and g["replies"] == [dict(seed=0, text="a", tokens=1, ended=True)] for g in got)


def test_collected_counts_only_wordings_that_lost_a_care_word(tmp_path):
    kept = [dict(r, care_first="True") if r["arm"] == "everyday" else r for r in table(1.0, -1.0)]
    rows = [dict(r, unit="next", model="m", id=name) for name, part in (("lost", table(1.0, -1.0)), ("kept", kept)) for r in part]
    rows.append(dict(rows[0], unit="reply", id="other"))  # replies are not next words
    with (tmp_path / "stage3.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    got = concept.collected(tmp_path, "commit")
    back = got["models"]["m"]["back"]
    assert got["wordings"] == 2 and got["kept_in_every_model"] == ["kept"] and got["models"]["m"]["lost"] == ["lost"]
    assert back["condition_at_term"] == dict(care_first=0, highest_share=0.25)
    assert back["condition_named_in_text"] == dict(care_first=1, highest_share=1.0)
    assert back["condition_at_last_word"] == dict(care_first=1, highest_share=50.0)  # the last word is read apart from the term
