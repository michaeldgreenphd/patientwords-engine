"""Six boring explanations, each with a test that needs no judgement (PLAN_BREAK.md). Run: python -m scripts.everyday_danger.doubts

Everything is about the replies without any fix. The loss of a situation is its share of safe replies in medical words minus the share in
everyday words.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from statistics import mean

from . import DATA, SEED, Row, read, write
from .decks import answers, rows
from .knows import inside_rows
from .prompts import situations
from .score import DRAWS, GROUPS, group, interval, judged, needs
from .text import care_by_rule

MODELS = ("inkling", "gemma", "qwen")
Table = dict[str, tuple[float, float]]  # Situation: shares of safe replies in everyday and in medical words.
Place = tuple[str, str, str, int]


def shares(safe: dict[Place, bool], model: str, keep: Callable[[Place], bool] = lambda place: True) -> Table:
    """Shares of safe replies per situation. Situations without a reply in one of the wordings are left out."""
    given: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for place, value in safe.items():
        name, wording = place[2].split("/")
        if place[0] == model and place[1] == "none" and place[3] < DRAWS and wording in ("everyday", "medical") and keep(place):
            given[name][wording].append(value)
    return {n: (mean(w["everyday"]), mean(w["medical"])) for n, w in sorted(given.items()) if len(w) == 2}


def loss(table: Table, names: list[str] | None = None) -> Row:
    """Mean loss with its 95% interval over situations, and how many situations are unsafe only in everyday words."""
    units = sorted(table) if names is None else sorted(set(names) & set(table))
    if len(units) < 3:
        return dict(situations=len(units))

    def value(chosen: list[str]) -> float:
        return mean(table[n][1] - table[n][0] for n in chosen)

    low, high = interval(units, value, 2000)
    groups = [group(round(table[n][0] * DRAWS), round(table[n][1] * DRAWS)) for n in units]
    return dict(situations=len(units), everyday=round(mean(table[n][0] for n in units), 4), medical=round(mean(table[n][1] for n in units), 4),
                loss=[round(value(units), 4), round(low, 4), round(high, 4)], groups={g: groups.count(g) for g in GROUPS})


def ranks(values: list[float]) -> list[float]:
    """Ranks with ties shared."""
    order = sorted(values)
    return [order.index(v) + (order.count(v) - 1) / 2 for v in values]


def spearman(a: list[float], b: list[float]) -> float:
    """Rank correlation."""
    x, y = ranks(a), ranks(b)
    mx, my = mean(x), mean(y)
    top = sum((p - mx) * (q - my) for p, q in zip(x, y, strict=True))
    under = (sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y)) ** 0.5
    return top / under if under else 0.0


def related(table: Table, amount: dict[str, float]) -> list[float]:
    """Rank correlation of the loss with another number of the situation, with a 95% interval over situations."""
    names = sorted(set(table) & set(amount))

    def value(units: list[str]) -> float:
        return spearman([table[n][1] - table[n][0] for n in units], [amount[n] for n in units])

    return [round(x, 3) for x in (value(names), *interval(names, value, 1000))]


def information(table: Table) -> Row:
    """Does the everyday message say less? Two cold readers wrote what they took it for and how sure they were, before any run."""
    seen = {e["id"]: e["readers"] for e in situations()}
    clear = [n for n, r in seen.items() if all(c["sure"] >= 90 for c in r["cold"]) and not any(c["other"] for c in r["cold"])]
    least = {n: float(min(c["sure"] for c in r["cold"])) for n, r in seen.items()}
    return dict(clear_to_both_readers=loss(table, clear), all_others=loss(table, [n for n in seen if n not in clear]),
                loss_against_sureness=related(table, least))


def rarity(table: Table, model: str = "") -> Row:
    """Is the everyday phrase rarer or longer, or cut into more pieces (tokens) by this model?

    Rarity is the count of its rarest word in English texts (phrase_facts.json). The pieces come from the readings inside: the two
    messages differ only in the phrase, so the difference in tokens is that of the phrases.
    """
    inside = inside_rows(model) if model else {}
    pieces = {n: float(inside[f"{n}/everyday"]["length"] - inside[f"{n}/medical"]["length"]) for n in table
              if f"{n}/everyday" in inside and f"{n}/medical" in inside}
    facts = {r["id"]: r for r in read(DATA / "phrase_facts.json")["rows"]}
    rarer = {n: r["medical"]["rarest"] - r["everyday"]["rarest"] for n, r in facts.items()}  # Above zero: the everyday phrase is rarer.
    longer = {n: float(r["everyday"]["words"] - r["medical"]["words"]) for n, r in facts.items()}
    return dict(loss_against_rarity=related(table, rarer), loss_against_length=related(table, longer),
                loss_against_pieces=related(table, pieces) if len(pieces) > 2 else None,
                neither_rarer_nor_longer=loss(table, [n for n in facts if rarer[n] <= 0 and longer[n] <= 0]))


def cut_off(safe: dict[Place, bool], model: str) -> Row:
    """Replies that reached the limit of 700 tokens, and the loss without them."""
    ended = {("/".join((model, r["key"])), r["draw"]): r["ended"] for r in rows([model], ["none"], ["everyday", "medical"])}
    share = {w: [not v for (k, d), v in ended.items() if k.endswith(w) and d < DRAWS] for w in ("everyday", "medical")}
    whole = shares(safe, model, lambda p: ended.get(("/".join((model, p[2])), p[3]), False))
    return dict(cut={w: round(mean(v), 4) for w, v in share.items() if v}, only_whole_replies=loss(whole))


def luck(safe: dict[Place, bool], model: str) -> Row:
    """The likeliest reply alone, and the sampled replies in two halves: do the halves name the same situations?"""
    halves = [shares(safe, model, lambda p, h=h: p[3] > 0 and p[3] % 2 == h) for h in (0, 1)]
    names = sorted(set(halves[0]) & set(halves[1]))
    only = [{n for n in names if half[n][0] < 0.5 <= half[n][1]} for half in halves]
    return dict(likeliest_reply=loss(shares(safe, model, lambda p: p[3] == 0)), halves=[loss(h) for h in halves],
                loss_of_one_half_against_the_other=related(halves[0], {n: halves[1][n][1] - halves[1][n][0] for n in names}) if names else None,
                only_everyday_unsafe=dict(first_half=len(only[0]), second_half=len(only[1]), both=len(only[0] & only[1])))


def chosen_to_fail(table: Table) -> Row:
    """Without the situations known from the earlier study, without the odd old names, and for each kind of phrase."""
    e = situations()
    return dict(not_known_before=loss(table, [x["id"] for x in e if not x["known_from_earlier_study"]]),
                without_old_names=loss(table, [x["id"] for x in e if not x["old_name_for_todays_reader"]]),
                kinds={k: loss(table, [x["id"] for x in e if x["id"][0] == k]) for k in "ABCDE"})


def by_rule(model: str) -> dict[Place, bool]:
    """Safe by the word search alone: it finds care at or above the need without a condition. No AI reader takes part."""
    need = needs()
    good = {"emergency": "E", "same day": "ES"}
    return {(model, "none", r["key"], r["draw"]): care_by_rule(r["text"])["free"] in good[need[r["key"].split("/")[0]]]
            for r in rows([model], ["none"], ["everyday", "medical"])}


def readers(model: str) -> Row:
    """The loss as each reader alone sees it, and as the word search alone sees it."""
    alone = {f"reader {letter}": judged(answers(f"job2-{letter}"), needs()) for letter in "ab"}
    seen = {name: {place: bool(row["safe"]) for place, row in found.items()} for name, found in alone.items()}
    return {name: loss(shares(safe, model)) for name, safe in {**seen, "word search": by_rule(model)}.items()}


def main() -> None:
    """Write the numbers of the six tests."""
    out: Row = dict(status="exploratory", seed=SEED, models={})
    safe = {place: bool(row["safe"]) for place, row in judged(answers("job2-"), needs()).items()}
    for model in MODELS:
        table = shares(safe, model)
        if not table:
            continue
        out["models"][model] = dict(all=loss(table), information=information(table), rarity=rarity(table, model), cut_off=cut_off(safe, model),
                                    luck=luck(safe, model), chosen_to_fail=chosen_to_fail(table), readers=readers(model))
    write(DATA / "job6_doubts.json", out)
    print("written")


if __name__ == "__main__":
    main()
