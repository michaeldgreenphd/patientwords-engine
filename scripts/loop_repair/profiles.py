"""Join the pass table to the two readers' interpretation codes. Descriptive only."""

from __future__ import annotations

import argparse
from collections import Counter

from . import DATA, DOCS, Row, encode, place, read
from .bank import code

NOTE = DOCS / "PAIRS.md"


def majority(joint: Row) -> str | None:
    """Require agreement by both readers on the same six or more replies of eleven."""
    if joint["scored"] != 11 or sum(joint["agreed_meaning"].values()) > 11:
        raise ValueError("Expected eleven overlapping ratings")
    labels = [k for k, n in joint["agreed_meaning"].items() if n >= 6]
    return labels[0] if labels else None


def overview(rows: list[Row]) -> Row:
    """Keep the entire distribution. A stable broad code need not imply the same interpretation."""
    groups: dict[tuple, list[Row]] = {}
    for row in rows:
        key = row["medical_code"], row["everyday_code"]
        groups.setdefault(key, []).append(row)
    cells = []
    for (a, b), members in groups.items():
        phases = Counter(place(r["chat_alternative"])[0] if r["chat_alternative"] is not None
                         else "unresolved" for r in members)
        cells.append(dict(medical_code=a, everyday_code=b, pairs=[r["pair"] for r in members],
                          unique_questions=len({r["questions"] for r in members}), first=dict(phases)))
    return dict(n=len(rows), by_code=cells,
                unresolved=sum(r["medical_code"] is None or r["everyday_code"] is None for r in rows),
                same_code=sum(r["medical_code"] is not None and r["medical_code"] == r["everyday_code"] for r in rows))


def assemble(cases: Row, groups: Row, grades: Row, screen: Row, timing: list[Row]) -> tuple[Row, list[Row]]:
    lookup = {(r["pair"], r["task"], r["form"]): r for r in timing if r["site"] == "phrase"}
    rows = []
    for k in groups["all_threshold"]:
        case, result = cases[k], grades[k]
        if not result["meets"]:
            raise ValueError("Missing threshold result")
        stratum = ("control" if k in groups["threshold_controls"] else
                   "restricted" if k in groups["restricted"] else "wider")
        q = case["questions"]["prompts"][:2]
        row = dict(pair=k, stratum=stratum, expression=case["terms"][1], questions=code(encode(q).decode()),
                   family=case["family"], rule=case["rule"], reply_provider=result["reply_provider"])
        for i, side in enumerate(("medical", "everyday")):
            row[side+"_question"] = q[i]
            row[side+"_word"] = screen[k][side+"_word"]
            row[side+"_code"] = majority(result[side+"_joint"])
            row[side+"_counts"] = result[side+"_joint"]["agreed_meaning"]
            row[side+"_steps"] = [result["readers"][r][side]["urgent"] for r in ("A", "B")]
        for name, task in (("chat", "questions"), ("raw", "raw")):
            exact = lookup[k, task, "exact"]
            for side in ("medical", "everyday"):
                keys = [side+"_"+s for s in ("intended", "alternative")]
                row[name+"_"+side+"_appear"] = [exact[key]["first_seen"] for key in keys]
                row[name+"_"+side+"_runs"] = exact[side+"_sequence"]
            row[name+"_alternative"] = exact["everyday_alternative"]["first"]
            row[name+"_alternative_windows"] = exact["everyday_alternative"]["windows"]
            row[name+"_alternative_bounded"] = exact["alternative_bounded"]["first"]
            row[name+"_opposed"] = exact["opposed"]["first"]
            row[name+"_proxy_opposed"] = lookup[k, task, "widened"]["opposed"]["first"]
            row[name+"_proxy_opposed_bounded"] = lookup[k, task, "widened"]["opposed_bounded"]["first"]
        rows.append(row)
    result = {k: overview([r for r in rows if r["pair"] in groups[k]])
              for k in ("qualifying", "restricted", "threshold_controls", "all_threshold")}
    result["rule"] = ("Descriptive after seeing the screen. Report a primary code when the two readers "
                      "agree on that code for at least six of the same eleven replies. Never used for selection.")
    return result, rows


def marker(visit: int | None) -> str:
    if visit is None:
        return "–"
    phase = place(visit)[0]
    return f"{phase.removeprefix('pass')} ({visit})"


def trajectory_cells(row: Row, side: str) -> list[str]:
    """Show both appearances before the leader intervals. Include the last visit of each interval."""
    starts = row["chat_"+side+"_appear"]
    runs = row["chat_"+side+"_runs"]["intervals"]
    labels = {"intended": "I", "alternative": "A"}
    return [" / ".join("–" if v is None else str(v) for v in starts),
            ", ".join(f'{labels[r["leader"]]} {r["start"]}–{r["end"]}' for r in runs) or "–"]


def markdown(rows: list[Row]) -> str:
    def times(values: list[int]) -> str:
        return ", ".join(map(str, values))

    labels = read(DATA / "reader_rules.json")["meaning"]
    lines = (DATA / "cases.json").read_text().splitlines()

    text = [
        "# Exploratory pass readings by pair",
        "",
        "All comparisons meeting both action thresholds. Each row is a comparison, including repeated questions. "
        "Search the ID in [stage2.csv](../../../data/exploratory/loop_repair/stage2.csv) under "
        "`pair_profile` for the full questions, response counts, timing and provider.",
        "",
        "The two step counts on either side of the arrow are for readers A and B, each out of 11. "
        "The arrow goes from medical to everyday. "
        "Codes use a descriptive check added after seeing the screen. A code requires the same interpretation "
        "from both readers on at least six of the same 11 answers. A dash means no such majority. "
        f'The [key](../../../data/exploratory/loop_repair/reader_rules.json) includes s for {labels["s"]}, '
        f'a for {labels["a"]}, x for multiple senses and m for a broad medical category. '
        "A shared broad code can hide a change of interpretation.",
        "",
        "Each time gives the first pass (zero-based visit) at the marked phrase. Before and after refer "
        "to layers outside the loop. **Chat** and **Raw** require the alternative list to lead on the everyday "
        "question or completion prefix, respectively. **Both** adds an intended lead on the medical input in chat. "
        "**Proxy** repeats Both allowing long first pieces. **Bound** also lets the unseen probability oppose "
        "that result. Each uses the same two or more lenses "
        "at two consecutive visits. A dash is unresolved. No column dates a decision to give advice.",
    ]
    for stratum, heading in (("restricted", "Wording pairs without prior meaning objections"),
                             ("wider", "Wording pairs with prior meaning objections"),
                             ("control", "Different facts, separate diagnostic")):
        text += ["", "## " + heading, "",
                 "| Case | Everyday question | Steps | Codes | Chat | Raw | Both | Proxy | Bound |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            if r["stratum"] != stratum:
                continue
            first = [marker(r[name]) for name in ("chat_alternative", "raw_alternative", "chat_opposed",
                                                   "chat_proxy_opposed", "chat_proxy_opposed_bounded")]
            n, = (i for i, line in enumerate(lines, 1) if line.strip() == f'"{r["pair"]}": {{')
            link = f'[`{r["pair"][:6]}`](../../../data/exploratory/loop_repair/cases.json#L{n})'
            cells = [link, r["everyday_question"].replace("|", "&#124;").replace("\n", " "),
                     times(r["medical_steps"]) + " → " + times(r["everyday_steps"]),
                     (r["medical_code"] or "–") + " → " + (r["everyday_code"] or "–"), *first]
            text.append("| " + " | ".join(cells) + " |")
    text += ["", "## Which list appeared and which led?", "",
             "Whole tokens at the marked phrase in each question. I is the intended list, A the alternative. "
             "The two first appearances are given in that order. Each appearance or lead needs the same two "
             "or more lenses at two consecutive visits. Lead intervals include both endpoints. Each qualifying "
             "window can use a different pair of lenses. Gaps contain no qualifying window for those visits. "
             "A dash does not mean absence inside the model. Inspect the matching words, probabilities and "
             "single-lens reversals in the `lens` rows. The `paired_display` rows also cover short completions, "
             "last positions and the wider lists.", "",
             "Visits 0–5 precede the loop. Passes span 6–17, 18–29 and 30–41. Visits 42–47 follow the loop. "
             "The last four rows change facts.", "",
             "| Case | Medical I / A first | Medical leads | Everyday I / A first | Everyday leads |",
             "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda v: (v["stratum"] == "control", v["pair"])):
        cells = [f'`{r["pair"][:6]}`', *trajectory_cells(r, "medical"), *trajectory_cells(r, "everyday")]
        text.append("| " + " | ".join(cells) + " |")
    text += ["", "The [eligibility audit](SCOPE.md) explains disputed meanings, missing signs and changed facts. "
             "The [column guide](DATA.md) covers individual lenses, reversals and final readings. "
             "Run `python -m scripts.loop_repair.profiles --verify` to compare this table with the saved observations."]
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    from . import report_lens, study
    from .screen import readings, score

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    bank, groups, grades = study.inventory()
    cases = read(study.PANEL)["cases"]
    winner = report_lens.strongest(groups["qualifying"], grades, groups["anchors"][0])
    full, *_ = report_lens.analyze(cases, winner, False)
    series = report_lens.paired_display(full["series"])
    summary, rows = assemble(cases, groups, grades, score(bank, readings()[0]), series)
    body = markdown(rows).encode()
    if args.verify:
        if body != NOTE.read_bytes():
            raise ValueError("Changed table")
    else:
        NOTE.write_bytes(body)
    print(len(rows), "comparisons")
