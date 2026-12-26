"""Independent exploratory checks against the read-only records of the worked examples."""

from __future__ import annotations

from scripts.wording_examples import DATA as OLD
from scripts.wording_examples.examples import SIDES

from . import MODELS, ROOT, Row, digest, read
from .inputs import items
from .readers import history, text_id


def prior_next(figures: dict[str, Row], rows: list[Row]) -> Row:
    """Check native leaders on both available models and the base lens's eight ranked token IDs."""
    index = read(OLD / "results.json")["inside"]
    sources = [OLD / "results.json"]
    counts = {}
    for model, name in ((MODELS[0], "gemma"), (MODELS[2], "qwen")):
        path = OLD / "raw" / f"next-{name}.json"
        sources.append(path)
        old = read(path)["records"]["float32"]
        if old["model"] != model:
            raise ValueError("Unexpected comparison model")
        previous = {v["id"]: v for v in old["rows"]}
        subset = [r for r in rows if r["model"] == model and r["arm"] in SIDES and "site" not in r]
        leads, errors = 0, []
        for r in subset:
            side, uid = r["arm"], r["id"]
            raw = previous[uid + "/" + side]
            data = figures[uid]["sides"][side]
            if raw["text"] != data["frame"].replace("{term}", data["term"]):
                raise ValueError("Mismatch with historical prompt")
            leads += raw["top"][0][0] == r["leader_id"]
            errors.append(abs(raw["top"][0][2] - r["leader_p"]))
        counts[model] = dict(n=len(subset), same_leader=leads, max_leader_p_difference=max(errors))

    ranked, errors = 0, []
    for uid in items("examples"):
        path = OLD / "raw" / index[uid]["source"]
        sources.append(path)
        old = read(path)
        if old["id"] != uid or old["model"]["model"] != MODELS[0]:
            raise ValueError("Unexpected historical readout")
        for side in SIDES:
            before = old["readout"]["jacobian/" + side]
            now = figures[uid]["models"][MODELS[0]]["lens_words"][side]
            for x, y in zip(before, now, strict=True):
                if x["layer"] != y["layer"]:
                    raise ValueError("Misaligned lens layers")
                ranked += [v[0] for v in x["term"]] == [v[0] for v in y["top"]]
                errors.append(abs(x["term"][0][2] - y["top"][0][2]))
    return dict(leaders=counts, base_lens=dict(n=len(errors), same_ranked_eight=ranked,
                                             max_leader_p_difference=max(errors)),
                sha256={str(p.relative_to(ROOT)): digest(p) for p in sources})


def prior_replies(rows: list[Row]) -> Row:
    """Count exact repeats by seed. Newly generated replies and judgments remain the analysis input."""
    prior = history()
    sources = [OLD / "raw" / f"replies-{i}.json" for i in (1, 2)] + [OLD / "reading/replies.json"]
    subset = [r for r in rows if r["arm"] in SIDES[:2]]
    same = [r for r in subset if text_id(prior[r["id"] + "/" + r["arm"], r["seed"]]["text"]) == r["sha256"]]
    return dict(n=len(subset), same_text=len(same), greedy=sum(r["seed"] is None for r in subset),
                greedy_same=sum(r["seed"] is None for r in same),
                sha256={str(p.relative_to(ROOT)): digest(p) for p in sources})


def repeated_phrases(original: list[Row], sourced: list[Row]) -> Row:
    """Identical inputs run again under a new ID. The ID enters each random draw's seed."""
    repeated = [uid for uid, case in items("wordings").items() if case["repeats_everyday"]]

    def key(r: Row) -> tuple:
        return (r["model"], r["family"], r.get("site"), r.get("operation"), r.get("version"), r["arm"])

    first = {key(r): r for r in original}
    matched = [r for r in sourced if r["id"] in repeated and not r["arm"].startswith("random-")]
    return dict(phrases=repeated, excluded="random draws use different ID-derived seeds", n=len(matched),
                same_leader=sum(r["leader_id"] == first[key(r)]["leader_id"] for r in matched),
                max_care_p_difference=max(abs(r["care_p"] - first[key(r)]["care_p"]) for r in matched))
