"""Choose the copy settings on ordinary knowledge, without reading a health outcome."""

from __future__ import annotations

from collections import defaultdict

from . import DATA, Row, digest, encode, read
from .collect import preserve
from .design import RULES, settings
from .screen import leading
from .sweep import plan_path, results


def priority(row: Row) -> tuple:
    return (-row["hits"], len(row["passes"]), row["layer"], row["position"] != "phrase", row["passes"])


def evaluate(name: str = "fact_plan") -> Row:
    if name not in ("fact_plan", "carriers"):
        raise ValueError("Calibration needs an ordinary plan")
    path = plan_path(name)
    plan = read(path)
    criteria = read(DATA / "facts.json")
    arms = read(RULES)["arms"]
    observations: dict[str, dict[str, Row]] = defaultdict(dict)
    for run, group, data, result in results(name):
        for record in result["rows"]:
            k, setting, arm = record["label"]
            if arm != "donor":
                continue
            facts = plan["cases"][k]
            wanted = facts["wanted"].strip().casefold()
            same = [r for r in result["rows"] if r["label"][:2] == [k, setting]]
            baseline = next(r for r in result["rows"] if r["label"] == [k, "base", 1])
            source = next(r for r in result["rows"] if r["label"] == [k, "base", 0])
            if len(same) != len(arms) or [s["label"][2] for s in same] != arms or k in observations[setting]:
                raise ValueError("Unmatched calibration controls")
            b = leading(baseline["text"])
            words = {s["label"][2]: leading(s["text"]) for s in same}
            hits = {a: bool(b is not None and b != wanted and w == wanted) for a, w in words.items()}
            observations[setting][k] = dict(run=run, group=group, wanted=wanted, original=b, source=leading(source["text"]),
                                             words=words, switches=hits, self_diff=same[1]["diff"],
                                             self_identical=same[1]["ids"] == baseline["ids"])
    expected = set(settings("facts")) if name == "fact_plan" else {s for g in plan["groups"].values()
                                                                    for k, s in g["tasks"]}
    if set(observations) != expected:
        raise ValueError("Missing settings")
    summary = []
    for setting, rows in observations.items():
        if set(rows) != set(plan["cases"]):
            raise ValueError("Missing facts")
        _, layer, passes, site, _ = setting.split(".")
        switches = {a: sum(x["switches"][a] for x in rows.values()) for a in arms}
        exact = all(x["self_diff"] == 0 and x["self_identical"] for x in rows.values())
        passes_check = (switches["donor"] >= criteria["minimum_hits"]
                        and switches["random"] <= criteria["maximum_random"] and exact)
        summary.append(dict(setting=setting, layer=int(layer), passes=passes, position=site, hits=switches["donor"],
                            by_arm=switches, exact=exact, calibrated=passes_check))
    ranking = sorted(summary, key=priority)
    best = {site: next(x for x in ranking if x["position"] == site) for site in ("phrase", "last")}
    return dict(status="exploratory", plan=digest(path), best=best, overall=ranking[0],
                settings=ranking, observations=observations)


if __name__ == "__main__":
    result = evaluate()
    print(result["best"])
    preserve(DATA / "calibration.json", encode(result))
