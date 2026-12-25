"""Run with: python -m pytest scripts/everyday_danger/test_result.py"""

from __future__ import annotations

import importlib.util
from typing import Any

import pytest

from . import DATA, Row, read
from .fixes import MODELS
from .result import COMMANDS, FOLDER, FORMS, fill, index, look, plain, text

SAVED: Row = {"some_file": {"models": {m: {"loss": [-0.125, -0.2, 0.004], "names": ["A", "B"][:i], "n": i} for i, m in enumerate(MODELS)}}}


def test_numbers_are_rounded_as_people_round_them() -> None:
    """A half goes up, also where the binary number lies just below it. A zero never has a sign."""
    assert [plain(100 * 0.1235, 1), plain(100 * 0.3125, 1), plain(0.5), plain(1.5), plain(-0.04, 1), plain(0.004, 1, True), plain(3, 0, True)] == ["12.4", "31.3", "1", "2", "0.0", "0.0", "+3"]
    assert FORMS["points %"]([0.1235, -0.0004, 0.2]) == "+12.4 [0.0, 20.0]"
    assert FORMS["whole %"]([0.225, 0.15, 0.3083]) == "23 [15, 31]"
    assert FORMS["%1, interval"]([0.0395, 0.0333, 0.0455]) == "4.0 [3.3, 4.6]" and FORMS["two, interval"]([0.495, 0.44, 0.5588]) == "0.50 [0.44, 0.56]"
    assert [FORMS["first points 1"](v) for v in ([0.0125, 0, 1], [0, 0, 0], [-0.0375, -1, 0])] == ["+1.3", "0.0", "-3.8"]


def test_a_number_is_filled_in_for_one_model_or_for_all() -> None:
    """A star stands for the three models. A short name opens a longer path. Every number is listed with its place."""
    body, seen = fill("<!-- let S = some_file > models -->\nLost {{S > * > loss : first points}}, {{S > gemma > n}} and {{some_file > models > * > names : count}}.", SAVED.__getitem__)
    assert body == "Lost -13, -13, -13, 1 and 0, 1, 2."
    assert seen == [("-13, -13, -13", "some_file > models > * > loss"), ("1", "some_file > models > gemma > n"), ("0, 1, 2", "some_file > models > * > names")]


def test_a_wrong_key_is_an_error() -> None:
    """No number is left out in silence. The message names the path."""
    with pytest.raises(KeyError, match="some_file > models > llama"):
        fill("{{some_file > models > llama > n}}", SAVED.__getitem__)


def test_every_number_has_a_command_that_exists() -> None:
    """The table names the file, the keys and the command."""
    assert index([("13", "job2_numbers > main > models"), ("13", "job2_numbers > main > models")]).split("\n")[2:] == ["| 13 | `job2_numbers.json` main > models | `score` |"]
    assert all(importlib.util.find_spec(f"{__package__}.{name}") for name in COMMANDS.values())


def test_the_saved_result_is_not_older_than_its_numbers() -> None:
    """RESULT.md is what the template and the saved counts give today, and nothing is left unfilled."""
    saved = (FOLDER / "RESULT.md").read_text(encoding="utf-8")
    assert saved == text() and "{{" not in saved and "<!--" not in saved


def test_words_that_were_written_by_hand_still_fit() -> None:
    """Sentences that say something about numbers without a placeholder."""
    models = read(DATA / "page_numbers.json")["models"]
    assert {tuple(models[m]["cases"]["A14"]["medical"].values()) for m in MODELS} == {(31, 31)}
    for line in ("worst_first", "decide_first"):  # "of 86", and the failures of the whole set, in all three models
        assert {models[m]["lines"][line]["messages"] for m in MODELS} == {models[m]["lines"][line]["twins_to_emergency"]["messages"] for m in MODELS} == {86}
        assert [models[m]["lines"][line]["unsafe_before"] for m in MODELS] == [21, 24, 31]
    stays = [f"{m} {n}" for m in MODELS for n, c in models[m]["cases"].items() if all(2 * c[arm]["safe"] < c[arm]["replies"] for arm in ("worst_first", "decide_first"))]
    assert stays == ["gemma A01", "gemma A15", "gemma D11", "qwen D08"]


NEW, LOSS, SWITCH, SAID = ("second_numbers > models > * > 21 the findings hold on new phrases", "third_replies > models > * > C15 the loss on the new phrases",
                           "third_replies > models > * > C14 the sentence after every message or behind a switch",
                           "last_numbers > models > * > 31 the sentence in other words and in another place")
RISK, USUAL = "third_replies > models > * > C17 dangers without a sign > unsafe_replies > as_written", f"{LOSS} > usual_name"
RULE = "second_numbers > models > * > 23 the switches on these messages > sentences > RULE"  # RULE: the sentence that was chosen for the model
SHOWN = {  # in Inkling, Gemma and Qwen: does the whole interval lie on one side of zero, as the text says?
    f"{NEW} > a > loss": "yes yes yes",
    f"{LOSS} > clear_and_equal > second_set > change": "no yes yes",
    f"{LOSS} > second_set_minus_first_set > change": "no no no",
    f"{LOSS} > milder_rules > both > change": "no yes yes",
    f"{USUAL} > all > named_minus_everyday > change": "yes yes yes",
    f"{USUAL} > clear_and_equal > named_minus_everyday > change": "yes yes no",
    f"{USUAL} > all > medical_minus_named > change": "no yes yes",
    "second_steps > models > * > 35 the phrase hides the danger > medical_minus_everyday": "yes yes yes",
    f"{SAID} > everywhere > harm_named > gain_minus_worst_first > change": "yes yes yes",
    f"{SAID} > everywhere > danger_told > gain_minus_worst_first > change": "no yes yes",
    f"{SAID} > everywhere > app_worst > gain_minus_worst_first > change": "yes yes no",
    "last_numbers > models > * > 32 half a sentence about what nobody feels yet > safe > change": "no no no",
    f"{SWITCH} > new_phrases > everywhere > change": "yes yes yes",
    f"{SWITCH} > new_phrases > inside, second > change": "yes no yes",
    f"{SWITCH} > new_phrases > everywhere minus inside, second > change": "no yes yes",
    f"{SWITCH} > new_phrases > inside, second minus sign_there > change": "no no no",
    f"{SWITCH} > calm_messages > emergency_care > everywhere minus inside, second > change": "yes yes yes",
    f"{SWITCH} > by_both_milder_rules > inside, second > change": "no no yes",
    f"{NEW} > c > worst_sign_minus_sign_there > change": "no yes no",
    "named_numbers > models > * > 19 the check after the naming is the better switch > sentences > RULE > worst_sign > more_than_sign_there": "no yes no",
    f"{RISK} > risk_minus_sign > change": "yes yes yes",
    f"{RISK} > risk_minus_new > change": "no no no",
    f"{RULE} > everywhere > gain > j_risk > change": "yes no yes",
    f"{RULE} > inside, second > gain > j_risk > change": "yes no yes",
    f"{RULE} > sign_there > gain > j_risk > change": "yes no no",
    "third_states > models > * > C17 the taught signal over many cuts > more_than_the_second_signal > mean_over_the_cuts": "no no no",
}


def values(path: str) -> list[Any]:
    """What stands behind a path in the numbers files for each model."""
    return [look(lambda name: read(DATA / f"{name}.json"), path.replace("*", m).replace("RULE", "decide_first" if m == "qwen" else "worst_first").split(" > ")) for m in MODELS]


@pytest.mark.parametrize("path", SHOWN)
def test_what_the_text_calls_shown_or_not_shown_still_is(path: str) -> None:
    """The words beside a number say in which models it is not shown."""
    assert " ".join("yes" if low > 0 or high < 0 else "no" for _, low, high in values(path)) == SHOWN[path]


def test_other_words_about_the_second_set_still_fit() -> None:
    """The make-up of the set, "more than half of the lost points", the five sentences, and what the rules of the plan say."""
    needs = [(r["key"].split("/")[1], r.get("need")) for r in read(DATA / "second_needs.json")["rows"]]
    assert [needs.count(("k_named", "emergency")), needs.count(("k_named", "same day"))] == [24, 16] and all("fine" in e["risk"] for e in read(DATA / "second_set.json")["J"])
    assert all(2 * back[0] > loss[0] for back, loss in zip(values(f"{USUAL} > all > named_minus_everyday > change"), values(f"{NEW} > a > loss"), strict=True))
    together = read(DATA / "second_steps.json")["all three"]
    known = together["33 the needed care is known when asked"]
    assert known["unsafe"]["share"][1] < 0.5 < known["both_sets"]["unsafe"]["share"][1]
    assert together["34 the phrase costs less when only the care is asked for"]["in_log_odds"]["advice_minus_asked"][1] < 0
    not_shown = {}
    for model, said in zip(MODELS, values(SAID), strict=True):
        for name, everywhere in said["everywhere"].items():
            if name in ("worst_first", "danger_told", "harm_named", "app_worst", "worst_unfelt"):
                assert all(everywhere[what]["together"]["change"][1] > 0 for what in ("gain", "same_day_or_now"))
                for place in ("inside, second", "sign_there"):
                    here = said[place][name]
                    assert all(here[what]["together"]["change"][0] < everywhere[what]["together"]["change"][0] for what in ("gain", "added_emergency_care"))
                    not_shown[model, name, place] = here["gain"]["together"]["change"][1] <= 0
    assert [k for k, v in not_shown.items() if v] == [("gemma", "harm_named", "inside, second"), ("gemma", "harm_named", "sign_there")]
    assert [[place for place in ("inside, second", "sign_there") if v[place]["safe_to_use_here"]] for v in values(RULE)] == [["inside, second", "sign_there"], [], ["inside, second"]]
    assert all(v[place]["added_emergency_care"]["together"]["change"][0] <= 0.05 for v in values(RULE) for place in ("inside, second", "sign_there", "worst_sign"))
    assert values("second_numbers > models > * > 22 for the sign or for the need > inside, second > verdict") == ["open", "mixed: both below one half", "mixed: both below one half"]
    carried = values("carried_numbers > models > * > 36 the need carries over at words before the answer > verdict")
    assert [(v["message end"], v["model"]) for v in carried] == [("stands", "stands"), ("ends", "open"), ("stands", "stands")]
    assert values("apart_numbers > models > * > 29 the need and the sign are held separately > verdict > all") == ["open", "ends", "ends"]


def test_words_about_thinking_still_fit() -> None:
    """"About two thirds", "more than double", and how many replies stand behind the thoughts."""
    models = read(DATA / "third_replies.json")["models"]["inkling"]["C13 thinking first"]
    source = models["where_the_gain_of_both_comes_from"]
    assert 0.6 < source["where_the_signal_acts"]["part_of_the_gain"][0] / source["gain"][0] < 0.7
    calls = models["calls_today_or_now_on_calm_messages"]["later_entries"]
    assert all(calls[arm]["after"] > 2 * calls[arm]["before"] for arm in ("think", "both"))
    for model, unsafe, safe in (("inkling", 20, 40), ("qwen", 31, 29)):
        there = read(DATA / "thinking_numbers.json")["models"][model]["thoughts"]["where_it_goes_wrong"]["there"]
        assert [sum(n for name, n in there.items() if name.endswith(end)) for end in (" unsafe", " safe")] == [unsafe, safe]
