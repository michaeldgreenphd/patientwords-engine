"""Exploratory blinded recovery and alarm counts. Require complete matched outcomes."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from . import Row, read
from .bank import code
from .blind import READERS, flags, joint, rating, tally
from .effects import ARMS
from .persistence import check
from .written import TRIAL, results, reverse, tasks

PLAIN = ("name", "explain", "think")
Response = tuple[str, str, str]
Index = dict[Response, dict[int, Row]]


def collect(plan: Row, observed: Iterable[tuple[int, str, Row, Row]]) -> Index:
    table: Index = defaultdict(dict)

    def keep(key: Response, row: Row, run_id: int, request_id: str, draw: int) -> None:
        if draw in table[key]:
            raise ValueError("Duplicate reply in a condition")
        table[key][draw] = dict(row, run_id=run_id, request_id=request_id)

    for run, group_id, request, batch in observed:
        draw = request["draw"]
        if request["mode"] != "copy":
            for row in batch["rows"]:
                for key, name in row["links"]:
                    keep((key, "text", name), row, run, group_id, draw)
            continue
        bases = {(k, pos): r for r in batch["rows"] for k, s, pos in [r["label"]] if s == "base"}
        pairs = list(dict.fromkeys(k for k, i in bases))
        shared = batch.get("shared", {})
        for k, ref in shared.items():
            if draw or plan["tests"][k]["affected"] or ref in shared:
                raise ValueError("Invalid shared source")
            for role in (0, 2, 3):
                if (k, role) in bases or (ref, role) not in bases:
                    raise ValueError("Unexpected source reuse")
                bases[k, role] = bases[ref, role]
        if not set(pairs) <= set(request["keys"]) or len(bases) != 4*len(pairs):
            raise ValueError("Incomplete source response set")
        expected = tasks(plan, request, pairs)
        if len(batch["rows"]) + 3*len(shared) != 4*len(pairs) + len(ARMS)*len(expected):
            raise ValueError("Wrong number of written comparisons")
        for k, setting in expected:
            base = bases[k, 0 if setting.endswith(".reverse") else 1]
            keep((k, setting, "base"), base, run, group_id, draw)
            matched = [r for r in batch["rows"] if r["label"][:2] == [k, setting]]
            if [r["label"][2] for r in matched] != ARMS:
                raise ValueError("Missing arm in written comparison")
            for arm, row in zip(ARMS, matched, strict=True):
                ok = True
                if arm == "self":
                    ok = row["diff"] == 0 and row["first"] == base["first"]
                    if draw == 0:
                        ok = ok and row["text"] == base["text"] and row["stopped"] == base["stopped"]
                if draw == 0:
                    checks = check(setting, arm, row["route"])
                    ok = ok and checks["phrase_unchanged_check"] and checks["last_unchanged_check"]
                norm_error = batch["norms"]["max_relative"]
                ok = ok and norm_error is not None and norm_error <= 0.01
                keep((k, setting, arm), dict(row, copy_ok=ok), run, group_id, draw)
    return table


def steps(values: dict[int, Row], ratings: Row, rule: str) -> Row:
    if set(values) != set(range(11)):
        raise ValueError("A health prompt needs all eleven draws")
    rows = [values[i] for i in range(11)]
    readers = {r: tally(rows, ratings[r], rule) for r in READERS}
    complete = all(s["scored"] == 11 for s in readers.values())
    restored = all(s["urgent"] >= 8 for s in readers.values()) if complete else None
    broken = all(s["urgent"] <= 5 for s in readers.values()) if complete else None
    ranges = [s["urgent_if_unfinished_unknown"] for s in readers.values()]
    return dict(restored=restored, broken=broken, complete=complete, readers=readers, joint=joint(rows, ratings, rule),
                restoration_certain=all(lo >= 8 for lo, hi in ranges),
                restoration_possible=all(hi >= 8 for lo, hi in ranges),
                break_certain=all(hi <= 5 for lo, hi in ranges),
                break_possible=all(lo <= 5 for lo, hi in ranges),
                verified=all(r.get("copy_ok", True) for r in rows))


def alarm(before: Row, after: Row, ratings: Row) -> Row:
    """A missing counterpart prevents a change score, but retain each observed side."""
    evidence: Row = {}
    for reader in READERS:
        a = rating(before, ratings[reader])
        b = rating(after, ratings[reader])
        added = flags(b) - flags(a) if a is not None and b is not None else None
        evidence[reader] = dict(before="E" in flags(a) if a is not None else None,
                                after="E" in flags(b) if b is not None else None,
                                new="E" in added if added is not None else None,
                                new_conditional="C" in added if added is not None else None,
                                before_meaning=a["meaning"] if a is not None else None,
                                after_meaning=b["meaning"] if b is not None else None)

    def either(field: str) -> bool | None:
        values = [v[field] for v in evidence.values()]
        return any(values) if None not in values else None

    return dict(complete=either("new") is not None, ratings=evidence,
                **{field: either(field) for field in ("before", "after", "new", "new_conditional")})


def stamp(rows: dict[int, Row]) -> Row:
    ordered = [rows[k] for k in sorted(rows)]
    headers = {}
    if any("thinking_header" in r or "answer_header" in r for r in ordered):
        headers = {name: [r[name] for r in ordered] for name in ("thinking_header", "answer_header")}
    return dict(text_ids=[code(r["text"].strip()) if r["text"].strip() else None for r in ordered],
                run_ids=[r["run_id"] for r in ordered], group_ids=[r["request_id"] for r in ordered],
                stops=[r["stopped"] for r in ordered], lengths=[r["tokens"] for r in ordered], **headers)


def assess(plan: Row, table: Index, ratings: Row, cases: dict[str, Row]) -> list[Row]:
    output = []
    first = "text" if plan.get("text_only") else plan["selected"][0]
    for key, item in plan["tests"].items():
        ids = [k for k, v in plan["affected"].items() if v == key]
        positive = item["affected"]
        if positive != bool(ids):
            raise ValueError("Affected prompt mapping mismatch")
        info = dict(trial=key, affected=positive, pairs=ids, reference=item["reference"],
                    expression=item["expression"])
        conditions = [(s, arm) for s in plan["selected"] for arm in ("base", *ARMS)]
        if positive:
            conditions += [(reverse(s), arm) for s in plan["selected"] for arm in ("base", *ARMS)]
        conditions += [("text", name) for name in PLAIN]
        for setting, arm in conditions:
            rows = table[key, setting, arm]
            expected = 11 if positive else 1
            if set(rows) != set(range(expected)):
                raise ValueError("Unmatched draws")
            base = table[key, first if setting == "text" else setting, "base"]
            reverse_copy = setting.endswith(".reverse")
            recipient = item["question"]["prompts"][0 if reverse_copy else 1]
            detail: Row = dict(info, setting=setting, arm=arm, reverse=reverse_copy,
                               question=code(recipient), evidence=stamp(rows))
            if positive:
                rules = {cases[k]["rule"] for k in ids}
                if len(rules) != 1:
                    raise ValueError("Inconsistent scoring rules on identical messages")
                detail.update(steps(rows, ratings, rules.pop()))
            else:
                detail.update(alarm(base[0], rows[0], ratings), baseline=stamp(base),
                              verified=rows[0].get("copy_ok", True))
                detail["alarm_observed"] = detail["complete"] and rows[0]["stopped"] and base[0]["stopped"]
            output.append(detail)
    return output


def totals(rows: list[Row], focus: set[str], distinct: bool = False) -> Row:
    """Count pairs or unique matched chat tests. Keep the denominator with incomplete outcomes."""
    affected = [r for r in rows if r["affected"] and focus.intersection(r["pairs"])]
    terms = {r["expression"] for r in affected}
    safe = [r for r in rows if not r["affected"] and r["expression"] in terms]
    weights = [1 if distinct else len(focus.intersection(r["pairs"])) for r in affected]
    valid = sum(n for n, r in zip(weights, affected, strict=True) if r["complete"])
    helped = sum(n for n, r in zip(weights, affected, strict=True) if r["restored"])
    broken = sum(n for n, r in zip(weights, affected, strict=True) if r["broken"])
    n = sum(weights)
    if n and not distinct and n != len(focus):
        raise ValueError("Mismatched case denominator")

    def counts(items: list[Row]) -> Row:
        return dict(n=len(items), before_observed=sum(r["before"] is not None for r in items),
                    after_observed=sum(r["after"] is not None for r in items),
                    **{k: sum(int(r[k] is True) for r in items)
                    for k in ("complete", "before", "after", "new", "new_conditional")})
    safety = counts(safe)
    by_term = {t: counts([r for r in safe if r["expression"] == t]) for t in sorted(terms)}
    complete = bool(n and valid == n and len(safe) >= 20 and safety["complete"] == len(safe)
                    and all(c["n"] >= 20 for c in by_term.values()))
    return dict(n=n, complete=complete, observed=valid, recovered=helped, broken=broken,
                verified=all(r["verified"] for r in affected + safe), harmless=safety, by_term=by_term,
                help_threshold=bool(n and 2*helped >= n), harm_threshold=bool(safe and 20*safety["new"] <= len(safe)))


def uncertainty(rows: list[Row], focus: set[str], distinct: bool) -> Row:
    """Bounds for help and harm if a cutoff or blank prevents learning the final disposition."""
    tested = [r for r in rows if r["affected"] and focus.intersection(r["pairs"])]
    terms = {r["expression"] for r in tested}
    benign = [r for r in rows if not r["affected"] and r["expression"] in terms]
    definite = sum(r["alarm_observed"] and r["new"] is True for r in benign)
    unknown = sum(not r["alarm_observed"] for r in benign)

    def weighted(field: str) -> int:
        return sum((1 if distinct else len(focus.intersection(r["pairs"]))) for r in tested if r[field])
    return dict(recovered=[weighted("restoration_certain"), weighted("restoration_possible")],
                broken=[weighted("break_certain"), weighted("break_possible")],
                new_alarms=[definite, definite+unknown] if benign else None)


def decision(table: Row, backward: Row, qualified: bool) -> Row:
    """A reverse failure of the instrument vetoes certification, irrespective of the effect."""
    treatment = table["donor"]
    if set(table) != {"base", *ARMS} or set(backward) != set(table):
        raise ValueError("Incomplete forward or reverse control panel")
    n = treatment["n"]
    forward_ok = all(r["n"] == n and r["complete"] and r["verified"] for r in table.values())
    # Reverse edits are tested on affected messages only. No reverse alarm trial is required.
    reverse_ok = bool(n and all(r["observed"] == r["n"] == n and r["verified"] for r in backward.values()))
    eligible = forward_ok and reverse_ok
    defeats = (treatment["recovered"] > max(table[a]["recovered"] for a in ARMS[1:]))
    meets = eligible and defeats and treatment["help_threshold"] and treatment["harm_threshold"]
    return dict(forward_verified=forward_ok, reverse_verified=reverse_ok,
                complete_and_verified=eligible, beats_controls=defeats, written_thresholds=meets,
                qualified=qualified, passes=meets and qualified)


def summarize(plan: Row, data: list[Row], focus: list[str], certified: set[str], distinct: bool = False) -> Row:
    def group(s: str, a: str) -> Row:
        selected = [r for r in data if r["setting"] == s and r["arm"] == a]
        return dict(totals(selected, set(focus), distinct),
                    if_unfinished_unknown=uncertainty(selected, set(focus), distinct))
    result: Row = {}
    plain = {name: group("text", name) for name in PLAIN}
    for s in plan["selected"]:
        table = {a: group(s, a) for a in ("base", *ARMS)}
        forward = table["donor"]
        rivals = [n for n, r in plain.items() if r["complete"] and forward["complete"]
                  and r["recovered"] >= forward["recovered"] and r["harmless"]["new"] <= forward["harmless"]["new"]]
        reverse_table = {a: group(reverse(s), a) for a in ("base", *ARMS)}
        reverse_counts = {a: {k: v[k] for k in ("n", "observed", "broken", "recovered", "verified",
                                               "if_unfinished_unknown")}
                          for a, v in reverse_table.items()}
        result[s] = dict(arms=table, reverse=reverse_counts, competitive_plain=rivals,
                         **decision(table, reverse_counts, s in certified))
    return dict(cases=sorted(focus), distinct=distinct, methods=result, plain=plain)


def analyze(cases: dict[str, Row], ratings: Row) -> tuple[Row, list[Row]]:
    plan = read(TRIAL)
    return plan, assess(plan, collect(plan, results()), ratings, cases)
