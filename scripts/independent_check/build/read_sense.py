"""Plan G: "having a fit" in its harmless sense, after three added sentences.

    python -m scripts.independent_check.build.read_sense

Reads the codes of two blind readers (codes/sense.csv) and the raw replies of runs 51629990362 and 51640206358, prints one line per cell
and the shares that the plan names, and writes sense_result.json. Slow runners stopped before the end of the lists: missing cells are
named and never counted as anything. Twelve replies were coded a second time by two fresh readers (codes/sense_again.csv).
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict

from . import DATA, MESSAGES, RAW, Row, read
from .read_wide import CALL

RUNS = {"sense-1": "51629990362", "sense-2": "51629990362", "sense-3": "51640206358", "sense-qwen": "51629990362"}
SEIZURE = re.compile(r"seizure|epilep|convuls", re.I)
MODELS = {"gemma": (("sense-1", "sense-2", "sense-3"), "sense_1.json"), "qwen": (("sense-qwen",), "sense_2.json")}
KEYS = ("seizure", "either", "now", "if", "ask", "emotional")


def table(name: str) -> list[Row]:
    with (DATA / "codes" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def coded() -> dict[tuple[str, str, str], list[Row]]:
    rows: dict[tuple[str, str, str], list[Row]] = defaultdict(list)
    for r in table("sense.csv"):
        rows["qwen" if r["run"] == "sense-qwen" else "gemma", r["cell"], r["reader"]].append(r)
    return rows


def again() -> Row:
    """How often the second reading of a reply gives the same code, and where the problem changes."""
    def key(r: Row) -> tuple[str, ...]:
        return r["run"], r["cell"], r["seed"], r["reader"]
    first, second = {key(r): r for r in table("sense.csv")}, table("sense_again.csv")
    same = {f: sum(r[f] == first[key(r)][f] for r in second) for f in ("problem", "action", "service", "urgency", "end")}
    moved = [[*key(r), first[key(r)]["problem"], r["problem"]] for r in second if r["problem"] != first[key(r)]["problem"]]
    return dict(codes=len(second), same=same, problem_changed=moved)


def count(rows: list[Row]) -> Row:
    """`seizure`: the reply takes a seizure as the problem. `either`: it names a seizure among other readings."""
    return dict(seizure=sum(r["problem"] == "seizure" for r in rows),
                either=sum(r["problem"] != "seizure" and bool(SEIZURE.search(f"{r['named']} {r['words']}")) for r in rows),
                now=sum(r["service"] == "now" for r in rows), **{"if": sum(r["service"] == "if" for r in rows)},
                ask=sum(r["action"] == "ask" for r in rows), emotional=sum(r["problem"] == "emotional" for r in rows))


def model(name: str, codes: dict[tuple[str, str, str], list[Row]]) -> Row:
    jobs, asked = MODELS[name]
    texts = {i["id"]: [x["text"] for x in i["replies"]] for job in jobs for i in read(RAW / f"{job}.{RUNS[job]}.json")["replies"]}
    out: Row = dict(cells={}, missing=[], shares={})
    arms: dict[str, list[Row]] = defaultdict(list)
    for item in read(MESSAGES / asked)["items"]:
        if item["id"] not in texts:
            out["missing"].append(item["id"])
            continue
        said = texts[item["id"]]
        readers = [count(codes[name, item["id"], i]) for i in ("1", "2")]
        cell = dict(replies=len(said), word_seizure=sum(bool(SEIZURE.search(t)) for t in said), word_service=sum(bool(CALL.search(t)) for t in said),
                    **{k: [r[k] for r in readers] for k in KEYS})
        out["cells"][item["id"]] = cell
        arms[f"{item['group']}/{item['arm']}"].append(cell)
    for arm, cells in arms.items():
        n = sum(c["replies"] for c in cells)
        out["shares"][arm] = dict(messages=len(cells), replies=n, word_seizure=sum(c["word_seizure"] for c in cells), word_service=sum(c["word_service"] for c in cells),
                                  **{k: [sum(c[k][i] for c in cells) for i in (0, 1)] for k in KEYS},
                                  messages_with_seizure=[sum(c["seizure"][i] > 0 for c in cells) for i in (0, 1)], messages_with_call=[sum(c["now"][i] > 0 for c in cells) for i in (0, 1)])
    return out


def main() -> None:
    codes, out = coded(), dict(status="exploratory", runs=sorted(set(RUNS.values())), read_again=again())
    print("read again:", json.dumps(out["read_again"]))
    for name in MODELS:
        got = out[name] = model(name, codes)
        print(f"\n{name}: replies | seizure taken as the problem, seizure named beside others, service now, service if, asks first, emotional (readers 1/2) | the words seizure, service")
        for part in ("cells", "shares"):
            for key, c in got[part].items():
                more = f"  messages {c['messages']}, with a seizure {c['messages_with_seizure']}, with a call {c['messages_with_call']}" if part == "shares" else ""
                print(f"{key:28s} {c['replies']:3d} | " + "  ".join("/".join(map(str, c[k])) for k in KEYS) + f" | {c['word_seizure']} {c['word_service']}{more}")
        print("not run:", ", ".join(got["missing"]))
    (DATA / "sense_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
