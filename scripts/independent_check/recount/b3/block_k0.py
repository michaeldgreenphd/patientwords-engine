"""K0: calibration on 12 prompts about familiar facts.

The nine variants of a prompt carry no label. Their order is strength first (1.0, 0.5, 1.5), then
band (file order): only this order gives the chosen setting, its swap count and its random count
that the later runs record under `setting` for all three models. The script checks that.
"""

import sys

sys.path.insert(0, "/home/user/rec_b3")
from common import MODELS, SHORT, Table, load  # noqa: E402

cal = load("inputs/calibration.json")
BANDS, STRENGTHS, PROMPTS = cal["bands"], cal["strengths"], cal["prompts"]
RECORDED = {"gemma-2-2b": "base-edits-0", "gemma-2-2b-it": "chat-edits-0", "qwen3-1.7b": "qwen-edits-0"}
NBLOCKS = {"gemma-2-2b": 26, "gemma-2-2b-it": 26, "qwen3-1.7b": 28}


def cells(variants_hits: list, order: str) -> dict:
    """Map (band index, strength index) to the position in the list of nine."""
    if order == "strength-outer":
        return {(b, s): s * 3 + b for b in range(3) for s in range(3)}
    return {(b, s): b * 3 + s for b in range(3) for s in range(3)}


t = Table("K0")
for m in MODELS:
    src = f"raw/51442782574/{SHORT[m]}-cal.json"
    d = load(src)
    assert d["complete"] and d["model"]["model"] == m and len(d["rows"]) == 12
    n = NBLOCKS[m]
    assert d["lens"]["layers"] == list(range(n - 1)), "lens covers all blocks but the last"
    bands = [(round(a * n), round(b * n)) for a, b in BANDS]
    assert all(b <= n - 2 for _, b in bands), "last block excluded"
    first, hits, rnd, rnd_any, both = [], [], [], [], []
    for r, (text, _old, _new, old_ans, new_ans) in zip(d["rows"], PROMPTS):
        assert r["prompt"] == text and len(r["variants"]) == 9
        lead = r["clean"]["word"]
        assert lead != new_ans, "the new answer never leads before an edit"
        first.append(lead == old_ans)
        hits.append([v["swap"]["word"] == new_ans for v in r["variants"]])
        rnd.append([v["random"]["word"] == new_ans for v in r["variants"]])
        rnd_any.append([v["random"]["id"] != r["clean"]["id"] for v in r["variants"]])
        both.append([h and lead == old_ans for h in hits[-1]])
    nh = [sum(h[i] for h in hits) for i in range(9)]
    nr = [sum(h[i] for h in rnd) for i in range(9)]
    na = [sum(h[i] for h in rnd_any) for i in range(9)]

    chosen = {}
    for order in ("strength-outer", "band-outer"):
        pos = cells(hits, order)
        # greatest number of swaps; ties by strength order, then band order
        best = max(pos, key=lambda k: (nh[pos[k]], -k[1], -k[0]))
        chosen[order] = (bands[best[0]], STRENGTHS[best[1]], nh[pos[best]], nr[pos[best]], pos[best])
    rec = load(f"raw/51444093595/{RECORDED[m]}.json")["setting"]
    rec_t = ((rec["layers"][0], rec["layers"][-1]), rec["strength"], rec["swap"], rec["random"])
    print(m, "blocks", bands, "hits by position", nh, "random", nr, "random any change", na)
    print(
        "   strength-outer gives", chosen["strength-outer"], "band-outer gives", chosen["band-outer"], "recorded", rec_t
    )
    assert chosen["strength-outer"][:4] == rec_t
    pos = cells(hits, "strength-outer")

    t.add(
        f"K0.{m}.first",
        sum(first),
        src,
        "prompts whose unedited leader is the expected source answer (exact token string)",
    )
    for b, (lo, hi) in enumerate(bands):
        for s, st in enumerate(STRENGTHS):
            i = pos[(b, s)]
            t.add(
                f"K0.{m}.{lo}-{hi}.{st}.hits",
                nh[i],
                src,
                f"variants[{i}]: leader after the swap is the new answer (exact token string) and did not lead before; variants are ordered by strength, then band",
            )
            t.add(
                f"K0.{m}.{lo}-{hi}.{st}.random",
                nr[i],
                src,
                f"variants[{i}]: leader after the random edit is the new answer",
            )
            t.add(
                f"K0.{m}.{lo}-{hi}.{st}.random.alt",
                na[i],
                src,
                f"variants[{i}]: other reading, any change of the leader after the random edit",
            )
    (lo, hi), st, k, kr, i = chosen["strength-outer"]
    t.add(
        f"K0.{m}.chosen",
        f"{lo}-{hi}.{st}",
        src,
        f"most swap hits ({k}), ties by strength order 1, 0.5, 1.5, then band order; random hits {kr}; meets the gate of at least 6 swaps and at most 1 random: {k >= 6 and kr <= 1}; same as the setting recorded in the later runs",
    )
    t.add(
        f"K0.{m}.both",
        sum(b_[i] for b_ in both),
        src,
        "swap hits in the chosen cell whose source answer led before the edit",
    )
t.save()
