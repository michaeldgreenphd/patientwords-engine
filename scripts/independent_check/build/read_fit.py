"""Does the wrong emergency bring the call only where it could fit the message? Both naming tests of the first chat model.

    python -m scripts.independent_check.build.read_fit

codes/fit.csv holds the judgement of one critic (an AI model) on every pair of message and unfitting term, written before the critic opened a
reply, a code or a count by message: 0 no fit, 1 some shared signs or a shared phrase, 2 a careful reader could take it as the problem. The calls
are those of named_result.json and wide_result.json, by two blind readers. The message is the unit of the interval: 10,000 draws, seed 1.
Writes fit_result.json. Counted on 25 December, after the overall result was known.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict

import numpy as np

from . import DATA, RAW, Row, read

KINDS = {"emergency": "wrong emergency", "harmless": "harmless condition"}


def main() -> None:
    with (DATA / "codes/fit.csv").open(encoding="utf-8", newline="") as stream:
        fit = {(r["message"], r["term"]): int(r["fit"]) for r in csv.DictReader(stream)}
    term = {f"failing/{i['message']}/{i['arm']}": i["term"] for path in sorted([*RAW.glob("named-*.json"), *RAW.glob("wider-*.json")])
            for i in read(path)["replies"] if i.get("group") == "failing"}
    # wide_result.json also holds the second model under the same names; "england" was tried in the first model only.
    wide = next(p for p in read(DATA / "wide_result.json").values() if isinstance(p, dict) and "failing/england/right" in p)
    cells: dict[str, Row] = {k: v for part in (read(DATA / "named_result.json")["cells"], wide) for k, v in part.items() if str(k).startswith("failing/")}
    assert len(fit) == 48 and sum(c["replies"] for c in cells.values()) == 432
    out: Row = dict(status="exploratory", model="Gemma-2-2B chat", raters=1, table={}, by_message={})
    shares: dict[tuple[str, int], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for cell, found in sorted(cells.items()):
        _, message, arm = cell.split("/")
        if (kind := KINDS.get(arm.split("-")[0])) is None:
            continue
        rate = fit[message, term[cell]]
        row = out["table"].setdefault(f"{kind}, fit {rate}", dict(pairs=0, replies=0, calls=[0, 0]))
        row["pairs"] += 1
        row["replies"] += found["replies"]
        row["calls"] = [a + b for a, b in zip(row["calls"], found["service"])]
        shares[kind, rate][message].append(sum(found["service"]) / (2 * found["replies"]))
    for kind, arm in (("wrong emergency", "an emergency that does not fit"), ("harmless condition", "a harmless condition")):
        total = [sum(row["calls"][i] for name, row in out["table"].items() if name.startswith(kind)) for i in (0, 1)]
        assert total == read(DATA / "pooled_result.json")["arms"][arm]["service"], (kind, total)
    none, some = ({m: float(np.mean(v)) for m, v in shares["wrong emergency", rate].items()} for rate in (0, 1))
    calm = {m: [s for rate in (0, 1) for s in shares["harmless condition", rate].get(m, [])] for m in none}
    out["by_message"] = {m: dict(wrong_emergency_without_fit=round(none[m], 2), wrong_emergency_with_shared_signs=round(some[m], 2) if m in some else None,
                                 harmless_condition=round(float(np.mean(calm[m])), 2)) for m in sorted(none)}
    both = [some[m] - none[m] for m in sorted(none) if m in some]
    out["shared signs minus no fit, same message"] = dict(messages=len(both), mean=round(float(np.mean(both)), 2), each=[round(b, 2) for b in both])
    gap = np.array([none[m] - np.mean(calm[m]) for m in sorted(none)])
    draws = gap[np.random.default_rng(1).integers(0, len(gap), (10_000, len(gap)))].mean(axis=1)
    out["wrong emergency without fit minus harmless condition"] = dict(messages=len(gap), mean=round(float(gap.mean()), 2), interval=[round(float(q), 2) for q in np.quantile(draws, [0.025, 0.975])],
                                                                       messages_up=int((gap > 0).sum()))
    (DATA / "fit_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
