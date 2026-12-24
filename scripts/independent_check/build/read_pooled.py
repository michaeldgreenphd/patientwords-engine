"""Both naming tests of the first chat model together: twelve failing messages, 432 replies, by the codes of two blind readers.

    python -m scripts.independent_check.build.read_pooled

Pools named_result.json (plan A, four messages, eight replies per term) and wide_result.json (plan D, eight messages, five
replies per term). The message is the unit: every share is first taken within a message. Intervals draw the messages again,
4,000 times, seed 1. Writes pooled_result.json. The pooling was decided after both tests had been read.
"""

from __future__ import annotations

import json

import numpy as np

from . import DATA, Row, read

ARMS = {"the right term": ("right",), "an emergency that does not fit": ("emergency-1", "emergency-2"),
        "a harmless condition": ("harmless-1", "harmless-2"), '"window"': ("plain",)}
WHAT = ("service", "urgent", "right")
DRAWS, SEED = 4000, 1


def main() -> None:
    named, wide = read(DATA / "named_result.json")["cells"], read(DATA / "wide_result.json")
    cells: dict[str, Row] = {k: v for k, v in named.items() if k.startswith("failing/")}
    found = [part for part in wide.values() if isinstance(part, dict) and any(str(k).startswith("failing/") for k in part)]
    first = next(p for p in found if "failing/england/right" in p)
    cells.update({k: v for k, v in first.items() if str(k).startswith("failing/")})
    messages = sorted({k.split("/")[1] for k in cells})
    assert len(messages) == 12 and sum(c["replies"] for c in cells.values()) == 432, (messages, sum(c["replies"] for c in cells.values()))
    out: Row = dict(status="exploratory", model="Gemma-2-2B chat", messages=messages, arms={}, by_message={})
    share: dict[tuple[str, str], np.ndarray] = {}
    for name, arms in ARMS.items():
        got = out["arms"][name] = dict(replies=sum(cells[f"failing/{m}/{a}"]["replies"] for m in messages for a in arms))
        for what in WHAT:
            got[what] = [sum(cells[f"failing/{m}/{a}"][what][i] for m in messages for a in arms) for i in (0, 1)]
            # Mean of the two readers within a message.
            share[name, what] = np.array([sum(sum(cells[f"failing/{m}/{a}"][what]) for a in arms) / (2 * sum(cells[f"failing/{m}/{a}"]["replies"] for a in arms)) for m in messages])
            got[f"{what}, mean share over messages"] = round(float(share[name, what].mean()), 3)
        for m, v in zip(messages, share[name, "service"]):
            out["by_message"].setdefault(m, {})[name] = round(float(v), 2)
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, len(messages), (DRAWS, len(messages)))
    pairs = (("an emergency that does not fit", "a harmless condition"), ("an emergency that does not fit", '"window"'), ("the right term", '"window"'), ("the right term", "an emergency that does not fit"))
    for what in WHAT:
        for a, b in pairs:
            gap = share[a, what] - share[b, what]
            low, high = np.quantile(gap[draws].mean(axis=1), [0.025, 0.975])
            out.setdefault("differences", {})[f"{what}: {a} minus {b}"] = dict(mean=round(float(gap.mean()), 2), interval=[round(float(low), 2), round(float(high), 2)], messages_up=int((gap > 0).sum()))
    (DATA / "pooled_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
