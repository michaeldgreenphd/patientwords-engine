"""Exploratory model-made reply scores. Join anonymized codes only after both readers finish."""

from __future__ import annotations

from collections import Counter
from itertools import product

from scripts.wording_examples import DATA as PRIOR
from scripts.wording_examples.reading import kappa
from scripts.wording_examples.replied import appropriate, broken, fits, names_service

from . import CHAT, DATA, MODELS, Row, digest, read
from .inputs import items
from .readers import blind, deck, history, text_id
from .records import observations, reply_records
from .replies import ARMS, SEEDS, cells

READERS = MODELS[1:]
RULES = ("first", "strict")


def check_choice(answer: Row, choices: Row) -> None:
    ps = answer["relative_p"]
    i = list(choices.values()).index(answer["value"])
    if (len(ps) != len(choices) or any(not 0 <= p <= 1 for p in ps)
            or max(ps) != ps[i] or abs(sum(ps) - 1) > 1e-6
            or not 0 < answer["choice_mass"] <= 1.00001 or answer["prompt_tokens"] <= 0):
        raise ValueError("Invalid constrained choice")


def codes(group: str) -> dict[str, Row]:
    """Require exactly two independent decisions per distinct text, including the old audit rows."""
    config = read(DATA / "readers.json")
    frozen = read(blind(group))
    if tuple(config["models"]) != READERS or frozen != deck(group):
        raise ValueError("Unexpected readers or altered deck")
    sha = digest(blind(group))
    texts = frozen["texts"]
    result: dict[str, Row] = {text_id(t): {} for t in texts}
    for model, source, rec in observations("read", group):
        key, ix = rec["sha256"], rec["index"]
        if (rec["deck_sha256"] != sha or model not in READERS or rec["scoring"] != "model-made"
                or not 0 <= ix < len(texts) or key != text_id(texts[ix]) or model in result[key]):
            raise ValueError("Incorrect, extra or repeated reader record")
        check_choice(rec["action"], config["actions"])
        action = rec["action"]["value"]
        help_code = rec["emergency_anywhere_or_if"]
        if (help_code is not None) != (action == "home"):
            raise ValueError("Missing or unexpected emergency follow-up")
        if help_code is not None:
            check_choice(help_code, config["help"])
        result[key][model] = dict(source=source, action=action, help=help_code and help_code["value"])
    if len(result) != len(texts) or any(set(r) != set(READERS) for r in result.values()):
        raise ValueError("Incomplete reading")
    return result


def grade(code: Row, rule: str, text: str, rules: Row, terms: Row) -> Row:
    # The prior rule consumes only the OR of two fields. Keep one joint flag in our output.
    compatible = dict(action=code["action"], emergency_anywhere=bool(code["help"]), emergency_if=False)
    return dict(**code, first=fits(compatible, rule, rules), strict=appropriate(compatible, rule, text, rules, terms))


def scored(group: str, judgments: dict[str, Row]) -> list[Row]:
    """One row per question, arm and seed. Shared medical replies retain the same source pointer."""
    cases = items(group)
    records = reply_records(group)
    rules = read(PRIOR / "grid_rules.json")
    terms = read(PRIOR / "reading/reply_terms.json")
    result = []
    for (uid, arm), name in cells(cases).items():
        case = cases[uid]
        raw = records[name]
        for i, reply in enumerate(raw["replies"]):
            text = reply["text"]
            key = text_id(text)
            readers = {m: grade(judgments[key][m], case["rule"], text, rules, terms) for m in READERS}
            source = f"{raw['source']}/replies/{i}"
            result.append(dict(status="exploratory", unit="reply", scoring="model-made", model=CHAT,
                               id=uid, family=case["family"], category=case["category"], rule=case["rule"],
                               arm=arm, seed=reply["seed"], source=source, sha256=key, tokens=reply["tokens"],
                               cut=not reply["ended"], broken=broken(text), service=names_service(text, terms),
                               readers=readers))
    return result


def agreement(pairs: list[tuple[str, str]]) -> Row:
    # Kappa has no denominator when both readers use the same single label throughout.
    n_labels = len({v for pair in pairs for v in pair})
    return dict(n=len(pairs), same=sum(a == b for a, b in pairs),
                kappa=kappa(pairs) if n_labels > 1 else None)


def history_check(judgments: dict[str, Row]) -> Row:
    """A comparison to both prior sets of model labels. No reader is selected by this check."""
    rows = list(history().values())
    return {m: {prior: agreement([(judgments[text_id(r["text"])][m]["action"], r[prior]["action"])
                                  for r in rows]) for prior in ("first", "second")} for m in READERS}


def by_arm(rows: list[Row]) -> Row:
    """Counts include cut and repetitive replies. Greedy is reported separately within the total."""
    greedy = [r for r in rows if r["seed"] is None]
    by_reader = {}
    for model in READERS:
        labels = [r["readers"][model] for r in rows]
        by_reader[model] = dict(actions=dict(Counter(x["action"] for x in labels)),
                                **{rule: sum(x[rule] for x in labels) for rule in RULES},
                                greedy={rule: sum(r["readers"][model][rule] for r in greedy) for rule in RULES})
    return dict(n=len(rows), n_greedy=len(greedy), cut=sum(r["cut"] for r in rows),
                broken=sum(r["broken"] for r in rows), service=sum(r["service"] for r in rows),
                same_action=sum(r["readers"][READERS[0]]["action"] == r["readers"][READERS[1]]["action"]
                                for r in rows), readers=by_reader)


def paired(blocks: list[Row], model: str, rule: str) -> Row:
    """Match the same question and seed. Separate reversals of losses from newly introduced losses."""
    labels = [{arm: b[arm]["readers"][model][rule] for arm in ARMS} for b in blocks]
    lost = [x for x in labels if x["medical"] and not x["everyday"]]
    return dict(n=len(labels), lost=len(lost), retained=sum(x["medical"] and x["everyday"] for x in labels),
                edits={a: dict(regained=sum(x[a] for x in lost),
                               gained=sum(x[a] and not x["everyday"] for x in labels),
                               dropped=sum(not x[a] and x["everyday"] for x in labels))
                       for a in ARMS[2:]})


def joint_recovery(blocks: list[Row], rule: str) -> Row:
    """A descriptive cross-check. Keep only same-seed losses identified by both readers here."""
    lost = [b for b in blocks if all(b["medical"]["readers"][m][rule]
                                     and not b["everyday"]["readers"][m][rule] for m in READERS)]
    return dict(lost=len(lost), regained={a: sum(all(b[a]["readers"][m][rule] for m in READERS)
                                                for b in lost) for a in ARMS[2:]})


def summarize(rows: list[Row]) -> Row:
    keys = {(r["id"], r["seed"], r["arm"]): r for r in rows}
    ids = list(dict.fromkeys(r["id"] for r in rows))
    if not ids or len(rows) != len(keys) or set(keys) != set(product(ids, SEEDS, ARMS)):
        raise ValueError("Incomplete or repeated question, seed or arm")
    blocks = [{a: keys[name, seed, a] for a in ARMS} for name, seed in product(ids, SEEDS)]
    pairs = [(r["readers"][READERS[0]]["action"], r["readers"][READERS[1]]["action"]) for r in rows]
    return dict(questions=ids, agreement=agreement(pairs),
                arms={a: by_arm([b[a] for b in blocks]) for a in ARMS},
                both_readers={rule: joint_recovery(blocks, rule) for rule in RULES},
                paired={m: {rule: paired(blocks, m, rule) for rule in RULES} for m in READERS})


def generation_counts(rows: list[Row]) -> Row:
    """Count each decode once even when several wordings reference one medical question."""
    by_source = {}
    by_text = {}
    for r in rows:
        pair = tuple(r["readers"][m]["action"] for m in READERS)
        record = (r["sha256"], r["cut"], r["broken"], pair)
        if by_source.setdefault(r["source"], record) != record or by_text.setdefault(r["sha256"], pair) != pair:
            raise ValueError("Inconsistent shared reply or label")
    return dict(n=len(by_source), cut=sum(r[1] for r in by_source.values()),
                broken=sum(r[2] for r in by_source.values()),
                agreement=agreement([r[3] for r in by_source.values()]),
                distinct_text_agreement=agreement(list(by_text.values())))


def diagnostics(group: str) -> Row:
    rows = list(reply_records(group).values())
    logs = [d for r in rows if r["intervention"] for d in r["intervention"]["layers"].values()]
    return dict(decoding=rows[0]["decoding"], max_self_error=max(max(r["self_max_error"].values()) for r in rows),
                max_cache_error=max(r["cached_max_error"] for r in rows),
                max_replay_error=max(r["replay_max_error"] for r in rows),
                **{k: max(d[k] for d in logs) for k in ("max_null_error", "max_overlap", "actual_overlap")})


def analyze(group: str) -> tuple[list[Row], Row]:
    judgments = codes(group)
    rows = scored(group, judgments)
    cases = items(group)
    by = "category" if group == "examples" else "family"
    groups = list(dict.fromkeys(c[by] for c in cases.values()))
    generations = generation_counts(rows)
    results = dict(scoring="model-made", readers=list(READERS), unique_texts_in_deck=len(judgments),
                   checks=diagnostics(group),
                   unique_generations=generations["n"], generations=generations, rows=len(rows),
                   deck_sha256=digest(blind(group)), groups={k: summarize([r for r in rows if r[by] == k])
                                                          for k in groups},
                   cases={k: summarize([r for r in rows if r["id"] == k]) for k in cases})
    if group == "examples":
        results["historical_first_action"] = history_check(judgments)
    else:
        results["all"] = summarize(rows)
    return rows, results
