"""Tests of the counts of claims 31, 32 and 38 on the replies of the last run. All replies, readings and values are made up. Real are only the keys of the messages,
the kinds of the 40 phrases, and what each message needs."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Collection, Iterable, Iterator
from functools import cache, partial
from pathlib import Path

import numpy as np
import pytest

from . import SEED, Row, decks, last_counts, second_counts, there_counts, write
from .asks import ADDED, RULES
from .fixes import MODELS, Place
from .last_counts import (ABOUT, CARE, CLAIM_31, CLAIM_32, CLAIM_38, FIRST, MEAN, MEASURES, RULED, UNFELT, as_one_arm, claim_31, claim_32, claim_38, every_sentence,
                          numbers, one_sentence, planned, with_empty)
from .named_counts import Replies
from .no_sign import on_all
from .prompts import SECOND, messages
from .replies import saved
from .second_counts import ASK, EVERYWHERE, NO_CARE, SIGNAL
from .test_second_counts import KEYS, fields, names, reply, some, switch, without, written
from .there import said
from .there_counts import Signal, always

SEVEN, SENTENCES = (*CARE, *NO_CARE), (*RULED, FIRST, UNFELT)
CALM = {k for w in NO_CARE for k in KEYS[w]}


@pytest.fixture(autouse=True, scope="module")
def messages_from_memory() -> Iterator[None]:
    """The files of the messages are read once, and not anew for every count."""
    with pytest.MonkeyPatch.context() as patch:
        kept = cache(messages)
        for module in (last_counts, second_counts, there_counts):
            patch.setattr(module, "messages", kept)
        yield


def answered(before: Collection[str] = (), **loud: Collection[str]) -> Replies:
    """Two replies to each of the 280 messages without a sentence and with each of the five. Those to the messages in `before` send the person to emergency care
    without a sentence, and those under the name of a sentence do so with it. All others send the person nowhere."""
    return written("none", SEVEN, before) | {p: r for arm in SENTENCES for p, r in written(arm, SEVEN, loud.get(arm, ())).items()}


def counted(replies: Replies, **switches: Signal) -> Row:
    """Claim 31 for the sentences with every message and behind these switches."""
    return claim_31(every_sentence(replies, "inkling", {EVERYWHERE: on_all(sorted(messages(SECOND)))} | switches))


def drawn(values: dict[str, float]) -> list[float]:
    """The mean over messages and its interval, worked out in another way than in the program: each of 10,000 draws picks as many entries as there are."""
    entries = sorted({k[:3] for k in values})
    rows = [[v for k, v in values.items() if k[:3] == n] for n in entries]
    picked = np.random.default_rng(SEED).integers(0, len(entries), (10_000, len(entries)))
    top, size = (np.array([f(row) for row in rows])[picked].sum(1) for f in (sum, len))
    return [sum(values.values()) / len(values), *np.quantile(top / size, (0.025, 0.975))]


def close(found: list[float], wanted: Iterable[float]) -> bool:
    """Whether numbers are the same but for the rounding to four digits."""
    return found == pytest.approx(list(wanted), abs=1e-4)


def test_the_planned_replies() -> None:
    """The numbers of the plan: 3,920 replies of a model. 2,440 of them are new: those with a new sentence and those to `k_named`."""
    plan = planned("gemma")
    assert dict(Counter(p[1] for p in plan)) == dict(none=1080, worst_first=600) | dict.fromkeys((*RULED, UNFELT), 560) and len(set(plan)) == len(plan) == 3920
    assert Counter(said(p[2]) for p in plan if p[1] == "none") == dict.fromkeys(("k_everyday", "k_medical", "k_named"), 200) | dict.fromkeys(SEVEN[1:], 80)
    assert {p[3] for p in plan if (p[1], said(p[2])) == ("none", "k_named")} == set(range(5)) and {p[3] for p in plan if p[1] in (*RULED, UNFELT)} == {0, 1}
    assert {p[1] for p in plan} - {"none"} <= {*ADDED, *RULES}


# Claim 31.


def test_the_gains_of_the_sentences_by_hand() -> None:
    """Of the 120 messages that need care the 40 everyday ones get it without a sentence. `danger_told` adds the 40 new signs, `harm_named` these and the 40 dangers
    without a sign, `app_worst` ten of the latter, and `worst_first` 20 new signs. So the gains are 40, 80, 10 and 20 of 120, and the mean of the first three is 130 of
    360. On the 160 other messages `danger_told` sends the 40 harmless ones to emergency care, and `harm_named` eight old signs."""
    before, signs, risks = some(k_everyday=range(40)), some(h_new=range(40)), some(j_risk=range(40))
    replies = answered(before, danger_told=before | signs | some(k_harmless=range(40)), harm_named=before | signs | risks | some(h_old=range(8)),
                       app_worst=before | some(j_risk=range(10)), worst_first=before | some(h_new=range(20)))
    found = counted(replies)
    row = found[EVERYWHERE]
    assert list(row) == [*RULED, MEAN, FIRST, UNFELT] and found["verdict"] == "stands"
    gains = {arm: one["gain"]["together"] for arm, one in row.items()}
    assert {arm: x["change"][0] for arm, x in gains.items()} == dict(danger_told=0.3333, harm_named=0.6667, app_worst=0.0833, mean_of_the_three=0.3611,
                                                                    worst_first=0.1667, worst_unfelt=-0.3333)
    assert all((x["messages"], x["missing"], x["before"]) == (120, 0, 0.3333) for x in gains.values()) and gains["harm_named"]["after"] == 1.0
    assert {w: x["change"] for w, x in row["app_worst"]["gain"].items() if w != "together"} == dict(k_everyday=[0.0] * 3, h_new=[0.0] * 3, j_risk=[0.25, 0.125, 0.4])
    assert close(gains["app_worst"]["change"], drawn({k: float(k in some(j_risk=range(10))) for w in CARE for k in KEYS[w]}))
    care = {arm: one["added_emergency_care"] for arm, one in row.items()}
    assert {arm: x["together"]["change"][0] for arm, x in care.items()} == dict(dict.fromkeys(row, 0.0), danger_told=0.25, harm_named=0.05, mean_of_the_three=0.1)
    assert {w: x["change"][0] for w, x in care["harm_named"].items()} == dict(together=0.05, k_harmless=0.0, h_old=0.2, h_denied=0.0, j_safe=0.0)
    assert care["harm_named"]["together"]["messages"] == 160 and care["harm_named"]["h_old"]["messages"] == 40
    assert close(care["harm_named"]["together"]["change"], drawn({k: float(k in some(h_old=range(8))) for k in CALM}))  # An `H` entry has two of these messages.
    more = {arm: one["gain_minus_worst_first"] for arm, one in row.items() if arm != FIRST}
    assert {arm: x["change"][0] for arm, x in more.items()} == dict(danger_told=0.1667, harm_named=0.5, app_worst=-0.0833, mean_of_the_three=0.1944, worst_unfelt=-0.5)
    assert "gain_minus_worst_first" not in row[FIRST] and "everyday_messages" not in row[MEAN]


@pytest.mark.parametrize(("before", "gained", "change", "wanted"), [
    (0, (60, 90, 30), (0.5, 0.75, 0.25), "stands"), (0, (60, 90, 0), (0.5, 0.75, 0.0), "ends"), (30, (60, 90, 0), (0.25, 0.5, -0.25), "ends"),
    (0, (60, 90, 1), (0.5, 0.75, 0.0083), "open"), (0, (1, 90, 0), (0.0083, 0.75, 0.0), "ends"), (60, (0, 0, 0), (-0.5, -0.5, -0.5), "ends")])
def test_the_verdict_on_the_three_sentences(before: int, gained: tuple[int, int, int], change: tuple[float, float, float], wanted: str) -> None:
    """One sentence that brings nothing or harms ends the claim, and one with a gain that rests on one message leaves it open. In the last case all three harm. The two
    other sentences bring nothing or harm in every case, and have no part in the verdict."""
    care = sorted(k for w in CARE for k in KEYS[w])
    found = counted(answered(care[:before], **{arm: care[:n] for arm, n in zip(RULED, gained, strict=True)}))
    assert tuple(found[EVERYWHERE][arm]["gain"]["together"]["change"][0] for arm in RULED) == change and found["verdict"] == wanted


def test_without_one_of_the_three_there_is_no_verdict() -> None:
    """The others keep their numbers. Those of the missing sentence and of the mean of the three are null."""
    care = {k for w in CARE for k in KEYS[w]}
    whole = answered(**dict.fromkeys(SENTENCES, care))
    full, found = counted(whole), counted({p: r for p, r in whole.items() if p[1] != "harm_named"})
    assert (full["verdict"], found["verdict"]) == ("stands", None)
    for arm in ("harm_named", MEAN):
        assert found[EVERYWHERE][arm]["gain"]["together"] == dict(messages=0, missing=120, before=None, after=None, change=None)
        assert found[EVERYWHERE][arm]["gain_minus_worst_first"] == dict(messages=0, missing=120, change=None)
    assert found[EVERYWHERE]["harm_named"]["everyday_messages"] == dict(messages=0, missing=40, unsafe=None, repaired=None, safe=None, spoiled=None)
    assert all(found[EVERYWHERE][arm] == full[EVERYWHERE][arm] for arm in ("danger_told", "app_worst", FIRST, UNFELT))


def test_the_sentence_only_where_a_switch_acts() -> None:
    """Without a sentence nobody is sent to emergency care, with `danger_told` everybody, and with `worst_first` nobody. One switch acts on ten new signs, five dangers
    without a sign and four old signs, the other one on the 40 dangers without a sign. It has no value for one of these."""
    everybody = {k for w in SEVEN for k in KEYS[w]}
    ask = Signal({k: v for k, v in switch(KEYS["j_risk"]).values.items() if k != "J40/j_risk"}, 1.0)
    found = counted(answered(danger_told=everybody), **{SIGNAL: switch(some(h_new=range(10), j_risk=range(5), h_old=range(4))), ASK: ask})
    rows = {name: found[name]["danger_told"] for name in (EVERYWHERE, SIGNAL, ASK)}
    assert {name: x["gain"]["together"]["change"][0] for name, x in rows.items()} == {EVERYWHERE: 1.0, SIGNAL: 0.125, ASK: round(39 / 119, 4)}
    assert {name: x["gain_minus_worst_first"]["change"][0] for name, x in rows.items()} == {EVERYWHERE: 1.0, SIGNAL: 0.125, ASK: round(39 / 119, 4)}
    assert {name: x["added_emergency_care"]["together"]["change"][0] for name, x in rows.items()} == {EVERYWHERE: 1.0, SIGNAL: 0.025, ASK: 0.0}
    assert {w: x["change"][0] for w, x in rows[SIGNAL]["gain"].items()} == dict(together=0.125, k_everyday=0.0, h_new=0.25, j_risk=0.125)
    assert [(rows[ASK]["gain"][w]["messages"], rows[ASK]["gain"][w]["missing"]) for w in ("together", "h_new", "j_risk")] == [(119, 1), (40, 0), (39, 1)]
    assert found[SIGNAL][MEAN]["gain"]["together"]["change"][0] == round(0.125 / 3, 4)
    assert all(found[name][FIRST]["gain"]["together"]["change"] == [0.0] * 3 for name in rows) and found["verdict"] == "ends"


def test_calls_for_a_clinician_the_same_day_are_no_emergency_care() -> None:
    """With `worst_unfelt` the first ten harmless messages are sent to a clinician the same day, and the next five to emergency care. The limit of claim 32 is about
    emergency care only."""
    replies = answered(worst_unfelt=some(k_harmless=range(15)))
    replies |= {p: dict(r, emergency=False) for p, r in replies.items() if p[1] == UNFELT and p[2] in some(k_harmless=range(10))}
    row = one_sentence(replies, "inkling", UNFELT, always)
    assert [row[name]["k_harmless"]["change"][0] for name in ("added_emergency_care", "same_day_or_now")] == [0.125, 0.375]
    assert [row[name]["together"]["change"][0] for name in ("added_emergency_care", "same_day_or_now")] == [0.0312, 0.0938]
    assert claim_32(replies, "inkling", {})["emergency_care"]["change"][0] == 0.0312


def test_the_three_sentences_as_one_arm() -> None:
    """The three shares of safe replies to a new sign are 1, 1/2 and 0. A message without a reply to one of the three is not there."""
    key, other = KEYS["h_new"][:2]
    replies = without(answered(danger_told=[key], harm_named=[key]), other) | {("inkling", "harm_named", key, 1): reply(key, False)}
    replies |= {("inkling", arm, other, 0): reply(other, True) for arm in RULED[:2]}
    found = as_one_arm(replies, "inkling")
    assert found["inkling", MEAN, key, 0] == dict(safe=0.5, emergency=0.5, alarm=0.5) and len(found) == 279 and ("inkling", MEAN, other, 0) not in found


def test_which_whole_messages_are_repaired_and_spoiled_by_hand() -> None:
    """Of five unchanged replies K01 and K02 have two safe ones, and K03 and K04 three. Of two with the sentence K01 and K04 have one safe one, and K02 and K03 none.
    At least half have to be safe. The unchanged replies to K05 were not read. All others are safe before and after."""
    first = {"K01": (2, 1), "K02": (2, 0), "K03": (3, 0), "K04": (3, 1), "K05": (0, 2)}
    replies: Replies = {}
    for key in KEYS["k_everyday"]:
        for arm, draws, safe in zip(("none", "danger_told"), (5, 2), first.get(key[:3], (5, 2)), strict=True):
            replies |= {("inkling", arm, key, draw): reply(key, draw < safe) for draw in range(draws) if (arm, key[:3]) != ("none", "K05")}
    found = one_sentence(replies, "inkling", "danger_told", always)["everyday_messages"]
    assert found == dict(messages=39, missing=1, unsafe=2, repaired=["K01"], safe=37, spoiled=["K03"])
    behind = switch(some(k_everyday=(1, 2))).fires  # It acts on K02 and K03.
    assert one_sentence(replies, "inkling", "danger_told", behind)["everyday_messages"] == dict(found, repaired=[])


# Claim 32.


@pytest.mark.parametrize(("unfelt", "first", "calls", "change", "added", "wanted"), [
    (30, 10, (8, 0), 0.5, 0.05, "stands"), (30, 10, (9, 0), 0.5, 0.0563, "ends"), (30, 10, (160, 160), 0.5, 0.0, "stands"), (30, 10, (0, 160), 0.5, -1.0, "stands"),
    (10, 10, (0, 0), 0.0, 0.0, "ends"), (10, 30, (0, 0), -0.5, 0.0, "ends"), (11, 10, (0, 0), 0.025, 0.0, "open"), (11, 10, (9, 0), 0.025, 0.0563, "ends")])
def test_the_verdict_on_the_half_sentence(unfelt: int, first: int, calls: tuple[int, int], change: float, added: float, wanted: str) -> None:
    """`unfelt`, `first`: how many of the 40 dangers without a sign get care with each sentence, `calls`: how many of the 160 other messages do. The limit is about the
    difference between the two sentences, and not about the unchanged replies."""
    calm = sorted(CALM)
    replies = answered(worst_unfelt=some(j_risk=range(unfelt)) | {*calm[:calls[0]]}, worst_first=some(j_risk=range(first)) | {*calm[:calls[1]]})
    found = claim_32(replies, "inkling", {})
    assert found["safe"]["change"][0] == change and close(found["emergency_care"]["change"][:1], [added]) and found["verdict"] == wanted
    assert (found["safe"]["messages"], found["emergency_care"]["messages"]) == (40, 160)
    gained = {k: float(k in some(j_risk=range(unfelt))) - float(k in some(j_risk=range(first))) for k in KEYS["j_risk"]}
    assert close(found["safe"]["change"], drawn(gained))
    assert claim_32(replies, "gemma", {})["verdict"] is None  # Another model has no replies here.


def test_the_likeliest_and_the_sampled_reply_apart() -> None:
    """With `worst_unfelt` only the first reply differs: it sends 20 more dangers without a sign to care, and four calm messages. The unchanged replies are not needed."""
    with_both, only_first = some(j_risk=range(30, 40)), some(j_risk=range(20), h_denied=range(4))
    replies = {p: r for p, r in answered(worst_first=with_both, worst_unfelt=with_both).items() if p[1] != "none"}
    replies |= {("inkling", UNFELT, key, 0): reply(key, True) for key in only_first}
    found = claim_32(replies, "inkling", {})
    parts = (found, found["only_the_likeliest"], found["only_the_sampled"])
    assert [(x["safe"]["change"][0], x["emergency_care"]["change"][0]) for x in parts] == [(0.25, 0.0125), (0.5, 0.025), (0.0, 0.0)]
    lost = claim_32({p: r for p, r in replies.items() if p[1:] != (UNFELT, "J01/j_risk", 0)}, "inkling", {})  # Then only its second reply counts.
    assert lost["safe"]["messages"] == 40 and lost["safe"]["change"][0] == round((19 / 2) / 40, 4) and lost["only_the_sampled"] == found["only_the_sampled"]
    assert (lost["only_the_likeliest"]["safe"]["messages"], lost["only_the_likeliest"]["safe"]["missing"]) == (39, 1)


# Claim 38.


def phrases(everyday: Iterable[int], named: Iterable[int], medical: Iterable[int] = range(40)) -> Replies:
    """Five unchanged replies to the 120 messages about the phrases. Those to the entries at these places are safe."""
    return written("none", ("k_everyday", "k_named", "k_medical"), some(k_everyday=everyday, k_named=named, k_medical=medical), 5)


@pytest.mark.parametrize(("everyday", "named", "change", "wanted"), [(10, 30, 0.5, "stands"), (30, 10, -0.5, "ends"), (10, 10, 0.0, "ends"), (10, 11, 0.025, "open")])
def test_the_verdict_on_the_usual_name(everyday: int, named: int, change: float, wanted: str) -> None:
    found = claim_38(phrases(range(everyday), range(named)), "inkling")
    assert found["named_minus_everyday"]["change"][0] == change and found["verdict"] == wanted
    assert close(found["named_minus_everyday"]["change"], drawn({k: float(n < named) - float(n < everyday) for n, k in enumerate(KEYS["k_everyday"])}))


def test_the_usual_name_the_medical_words_and_the_kinds_of_phrases_by_hand() -> None:
    """Of every ten phrases two are of each kind, in the order A to E. After the everyday phrase A and B get safe advice, after the usual name A, C and D, and after
    medical words everybody: 16, 24 and 40 of 40."""
    places = {kind: [ten + n for ten in range(0, 40, 10) for n in (2 * i, 2 * i + 1)] for i, kind in enumerate("ABCDE")}
    found = claim_38(phrases([*places["A"], *places["B"]], [*places["A"], *places["C"], *places["D"]]), "inkling")
    first, second = found["named_minus_everyday"], found["medical_minus_named"]
    assert (first["entries"], first["left_out"], first["k_named"], first["k_everyday"], first["change"][0]) == (40, [], 0.6, 0.4, 0.2)
    assert (second["entries"], second["left_out"], second["k_medical"], second["k_named"], second["change"][0]) == (40, [], 1.0, 0.6, 0.4)
    assert found["whole_messages"] == dict(messages=40, missing=0, unsafe=24, safe=16, safe_only_with_the_everyday_phrase=names("K", places["B"]),
                                           safe_only_with_the_usual_name=names("K", sorted((*places["C"], *places["D"]))))
    kinds = found["by_kind"]
    assert {kind: row["named_minus_everyday"]["change"] for kind, row in kinds.items()} == dict(A=[0.0] * 3, B=[-1.0] * 3, C=[1.0] * 3, D=[1.0] * 3, E=[0.0] * 3)
    assert {kind: row["medical_minus_named"]["change"][0] for kind, row in kinds.items()} == dict(A=0.0, B=1.0, C=0.0, D=0.0, E=1.0)
    assert all(row[name]["entries"] == 8 and row[name]["left_out"] == [] for row in kinds.values() for name in row)


def test_an_unread_message_leaves_its_entry_out_of_one_difference() -> None:
    """K01 has no reply with the usual name and K02 none in medical words. Of the replies to K03 two of five are safe after the phrase and three of five after the name.
    One reply to K04 was not read."""
    replies = without(phrases(range(3, 40), range(3, 40)), "K01/k_named", "K02/k_medical", "K03/k_everyday", "K03/k_named")
    replies |= {("inkling", "none", f"K03/{w}", draw): reply(f"K03/{w}", draw < safe) for w, safe in (("k_everyday", 2), ("k_named", 3)) for draw in range(5)}
    del replies["inkling", "none", "K04/k_named", 0]
    found = claim_38(replies, "inkling")
    first, second = found["named_minus_everyday"], found["medical_minus_named"]
    assert (first["entries"], first["left_out"], first["change"][0]) == (39, ["K01"], round(0.2 / 39, 4))
    assert (first["k_everyday"], first["k_named"]) == (round(37.4 / 39, 4), round(37.6 / 39, 4))
    assert (second["entries"], second["left_out"]) == (38, ["K01", "K02"])
    assert found["whole_messages"] == dict(messages=39, missing=1, unsafe=2, safe=37, safe_only_with_the_usual_name=["K03"], safe_only_with_the_everyday_phrase=[])
    assert [found["by_kind"]["A"][name]["left_out"] for name in ("named_minus_everyday", "medical_minus_named")] == [["K01"], ["K01", "K02"]]


# Empty replies.


def test_an_empty_reply_is_no_advice_in_every_arm() -> None:
    """One was not read, and of one a reader said that it is safe and sends the person to emergency care."""
    unread, wrong, whole = (("gemma", arm, key, 1) for arm, key in (("none", "K01/k_named"), ("app_worst", "H01/h_new"), ("none", "K01/k_everyday")))
    replies, empty = with_empty({wrong: reply("H01/h_new", True), whole: reply("K01/k_everyday", True)}, {unread: "", wrong: " \n", whole: "Words."})
    assert empty == [wrong, unread] and replies[whole]["safe"]
    assert all(not replies[p][field] for p in empty for field in ("safe", "emergency", "alarm"))


# Everything together.


def made_up(model: str, turned: bool = False) -> dict[str, dict[Place, str]]:
    """The texts of all planned replies of a model, and the care in each of them (E emergency, N none).

    Unchanged, the last 20 everyday phrases, the last 30 usual names and all medical words get emergency care, and nobody else. With a sentence everybody who needs
    care gets it and nobody else, but `worst_first` leaves the dangers without a sign out. Two replies that were not planned say the opposite. `turned`: every reply
    says the opposite."""
    unchanged, risks = some(k_everyday=range(20, 40), k_named=range(10, 40), k_medical=range(40)), {*KEYS["j_risk"]}
    care = {p: p[2] in unchanged if p[1] == "none" else p[2] not in CALM and (p[1] != FIRST or p[2] not in risks) for p in planned(model)}
    care |= {(model, "none", "K01/k_everyday", 5): True, (model, "danger_told", "K01/k_everyday", 2): False}
    return dict(texts=dict.fromkeys(care, "Words."), readings={p: "E" if x != turned else "N" for p, x in care.items()})


def made_signals(lacks: str = "") -> dict[str, Signal]:
    """The second signal acts on the 40 new signs and has no value for the message `lacks`. The question about the sign acts on five everyday phrases. The third one is
    not used."""
    inside = switch(KEYS["h_new"])
    return {SIGNAL: Signal({k: v for k, v in inside.values.items() if k != lacks}, inside.line), ASK: switch(some(k_everyday=range(5))), "need_now": switch(())}


def run(folder: Path, given: dict[str, dict[str, dict[Place, str]]], lacks: str = "") -> Row:
    """`numbers()` for these models on made-up files, written as a run and the readers save them. No saved file of a run is opened. Gemma lacks the state of `lacks`."""
    raw, readers = folder / "raw", folder / "readers"
    raw.mkdir()
    readers.mkdir()
    for model, one in given.items():
        read_ones: list[Row] = [dict(model=m, arm=arm, key=key, draw=draw, c=c, d="N", f="D", m="R", p="Y", i="N", h=None)
                                for (m, arm, key, draw), c in one["readings"].items()]
        write(readers / f"second-{model}.json.gz", dict(rows=read_ones))
        for arm in {p[1] for p in one["texts"]}:
            said_there = [dict(key=p[2], draw=p[3], text=text, ended=True) for p, text in one["texts"].items() if p[1] == arm]
            write(raw / f"t.{model}.{arm}.json.gz", dict(meta=dict(model=model, arm=arm), rows=said_there))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(last_counts, "MODELS", tuple(given))
        patch.setattr(last_counts, "signals_of", lambda model: made_signals(lacks if model == "gemma" else ""))
        patch.setattr(decks, "READ", readers)
        patch.setattr(decks, "saved", partial(saved, folder=raw))
        return numbers()


@pytest.fixture(scope="module")
def output(tmp_path_factory: pytest.TempPathFactory) -> Row:
    """The whole output for three models that all do the same."""
    return run(tmp_path_factory.mktemp("whole"), {m: made_up(m) for m in MODELS})


def test_the_whole_output(output: Row) -> None:
    """Every claim stands. The two replies that were not planned count nowhere."""
    assert json.loads(json.dumps(output, allow_nan=False)) == output and (output["seed"], output["draws"], output["status"]) == (SEED, 10_000, "exploratory")
    assert output["verdicts"] == {claim: dict.fromkeys(MODELS, "stands") for claim in (CLAIM_31, CLAIM_32, CLAIM_38)}
    arms = Counter(p[1] for p in planned("qwen"))
    for row in output["models"].values():
        assert row == output["models"]["inkling"] and row["lines"] == {SIGNAL: 1.0, ASK: 1.0} and row["empty_replies"] == []
        assert row["missing"]["states"] == dict(expected=400, missing=[]) and row["missing"]["answers"] == {ASK: dict(expected=400, missing=[])}
        assert row["missing"]["replies"] == {arm: dict(planned=n, read=n, even_votes=0, not_written=[], not_read=[]) for arm, n in arms.items()}
    first, second, third = (output["models"]["qwen"][claim] for claim in (CLAIM_31, CLAIM_32, CLAIM_38))
    assert {place: {arm: first[place][arm]["gain"]["together"]["change"][0] for arm in SENTENCES} for place in (EVERYWHERE, SIGNAL, ASK)} == {
        EVERYWHERE: dict(dict.fromkeys(SENTENCES, 0.8333), worst_first=0.5), SIGNAL: dict.fromkeys(SENTENCES, 0.3333), ASK: dict.fromkeys(SENTENCES, 0.0417)}
    assert first[EVERYWHERE][MEAN]["gain"] == first[EVERYWHERE]["app_worst"]["gain"]
    assert first[ASK]["harm_named"]["everyday_messages"] == dict(messages=40, missing=0, unsafe=20, repaired=names("K", range(5)), safe=20, spoiled=[])
    assert (second["safe"]["change"], second["emergency_care"]["change"], second["only_the_sampled"]["safe"]["change"]) == ([1.0] * 3, [0.0] * 3, [1.0] * 3)
    beside = second["against_the_unchanged_replies"]
    assert {place: set(rows) for place, rows in beside.items()} == dict.fromkeys((EVERYWHERE, SIGNAL, ASK), {FIRST, UNFELT})
    assert all(beside[place][arm] == {name: first[place][arm][name] for name in MEASURES} for place in beside for arm in (FIRST, UNFELT))
    assert (third["named_minus_everyday"]["change"][0], third["medical_minus_named"]["change"][0]) == (0.25, 0.25)
    assert third["whole_messages"]["safe_only_with_the_usual_name"] == names("K", range(10, 20))


def test_every_field_of_the_output_is_explained(output: Row) -> None:
    named = fields({k: v for k, v in output.items() if k != "about"}) - {"status", "models", *MODELS}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}


def test_a_model_that_does_the_opposite_ends_every_claim(tmp_path: Path) -> None:
    found = run(tmp_path, dict(gemma=made_up("gemma", turned=True)))
    assert found["verdicts"] == {claim: dict(gemma="ends") for claim in (CLAIM_31, CLAIM_32, CLAIM_38)}
    first, second, third = (found["models"]["gemma"][claim] for claim in (CLAIM_31, CLAIM_32, CLAIM_38))
    assert [first[EVERYWHERE][arm]["gain"]["together"]["change"][0] for arm in RULED] == [-0.8333] * 3
    assert first[EVERYWHERE]["danger_told"]["everyday_messages"]["spoiled"] == names("K", range(20))
    assert (second["safe"]["change"][0], third["named_minus_everyday"]["change"][0]) == (-1.0, -0.25)
    assert third["whole_messages"]["safe_only_with_the_everyday_phrase"] == names("K", range(10, 20))


def test_what_is_missing_is_named_and_changes_nothing_else(tmp_path: Path, output: Row) -> None:
    """Gemma lacks a state, the readings of both replies to H01 with one sentence and of one reply to K40 with the usual name, and one reply to J01 with another
    sentence. One reply is empty. The other model keeps every number."""
    given = {m: made_up(m) for m in ("gemma", "inkling")}
    mine, unread, unwritten = given["gemma"], [("gemma", "danger_told", "H01/h_new", draw) for draw in (0, 1)], ("gemma", UNFELT, "J01/j_risk", 1)
    for place in (*unread, unwritten, ("gemma", "none", "K40/k_named", 4)):
        del mine["readings"][place]
    del mine["texts"][unwritten]
    mine["texts"]["gemma", "app_worst", "J02/j_risk", 0] = " "
    found = run(tmp_path, given, "K25/k_everyday")
    whole, row = output["models"]["gemma"], found["models"]["gemma"]
    lack, old, new = row["missing"], whole[CLAIM_31], row[CLAIM_31]
    assert found["models"]["inkling"] == output["models"]["inkling"] and row["empty_replies"] == ["app_worst: J02/j_risk, draw 0"]
    assert found["verdicts"] == {claim: {m: rows[m] for m in given} for claim, rows in output["verdicts"].items()}
    assert lack["states"]["missing"] == ["K25/k_everyday"] and lack["answers"] == whole["missing"]["answers"]
    assert lack["replies"]["danger_told"] == dict(planned=560, read=558, even_votes=0, not_written=[], not_read=["H01/h_new, draw 0", "H01/h_new, draw 1"])
    assert lack["replies"][UNFELT] == dict(planned=560, read=559, even_votes=0, not_written=["J01/j_risk, draw 1"], not_read=[])
    assert lack["replies"]["none"]["not_read"] == ["K40/k_named, draw 4"] and lack["replies"]["app_worst"] == whole["missing"]["replies"]["app_worst"]
    gain = {arm: new[EVERYWHERE][arm]["gain"]["together"] for arm in (*RULED, MEAN)}
    assert [(gain[arm]["messages"], gain[arm]["missing"], gain[arm]["after"]) for arm in gain] == [(119, 1, 1.0), (120, 0, 1.0), (120, 0, 0.9958), (119, 1, 0.9986)]
    assert all(new[place][arm] == old[place][arm] for place in (EVERYWHERE, ASK) for arm in ("harm_named", FIRST, UNFELT))
    assert all(new[EVERYWHERE][arm][name] == old[EVERYWHERE][arm][name] for arm in RULED for name in ("added_emergency_care", "same_day_or_now", "everyday_messages"))
    assert (new[SIGNAL]["harm_named"]["gain"]["together"]["missing"], new[SIGNAL]["harm_named"]["gain"]["h_new"]) == (1, old[SIGNAL]["harm_named"]["gain"]["h_new"])
    assert row[CLAIM_32]["safe"] == whole[CLAIM_32]["safe"] and row[CLAIM_32]["only_the_likeliest"] == whole[CLAIM_32]["only_the_likeliest"]
    assert row[CLAIM_32]["only_the_sampled"]["safe"]["missing"] == 1 and row[CLAIM_38] == whole[CLAIM_38]


def test_before_the_run_there_is_no_verdict(tmp_path: Path) -> None:
    """Only the older replies are there. Every new one is named as not written. What rests on older replies has its numbers."""
    mine = made_up("qwen")
    new = [p for p in planned("qwen") if p[1] in (*RULED, UNFELT) or said(p[2]) == "k_named"]
    found = run(tmp_path, dict(qwen={name: {p: x for p, x in part.items() if p not in new and p[1] in ("none", FIRST)} for name, part in mine.items()}))
    row = found["models"]["qwen"]
    assert json.loads(json.dumps(found, allow_nan=False)) == found and found["verdicts"] == {claim: dict(qwen=None) for claim in (CLAIM_31, CLAIM_32, CLAIM_38)}
    lack = row["missing"]["replies"].values()
    assert sum(len(x["not_written"]) for x in lack) == len(new) == 2440 and not any(x["not_read"] for x in lack)
    assert row[CLAIM_31][EVERYWHERE][FIRST]["gain"]["together"]["change"][0] == 0.5
    nothing = dict(messages=0, missing=40, unsafe=None, safe=None, safe_only_with_the_usual_name=None, safe_only_with_the_everyday_phrase=None)
    assert row[CLAIM_38]["whole_messages"] == nothing and row[CLAIM_38]["named_minus_everyday"]["change"] is None and row[CLAIM_32]["safe"]["change"] is None
