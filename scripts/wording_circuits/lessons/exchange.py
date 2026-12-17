"""Exploratory exchanges at the last position, with paired donors and two rival rules."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from functools import lru_cache
from typing import Any

from .. import Row
from ..emergency import CONTROLS
from ..emergency.screen import token_ids
from ..intervene import KV, Arm, Trial, compare, fast_predictions, prefix_check, whole_predictions
from ..readout import Readout
from ..transfer import Layout, effects
from . import groups, inputs, split, states

KEYS = ("case", "arm", "direction", "layer")
DETAILS = ("source", "target", "same", "clean", "corrupt")
FIELDS = ("direction layer donor mode dst src_same src_clean src_corrupt "
          "gap recovery specific predicted").split() + [
              name + suffix for name in DETAILS for suffix in ("", "_leader", "_group", "_tie")]
Key = tuple[str, str]
Cell = tuple[str, str, str, str]


def planned() -> list[Cell]:
    selected = [k for k in states.keys("test", "case") if k[1] != "clinical"]
    controls = [(c, "O1") for c in CONTROLS]
    training = [k for k in states.keys("train", "case") if k[1] != "clinical"]
    return [(cid, arm, d, str(i)) for d in ("forward", "reverse")
            for cid, arm in [*selected, *controls, *training] for i in states.LAYERS]


def donors() -> dict[str, str]:
    mapping = {}
    for role in ("case", "control"):
        for part in ("train", "test"):
            keys = split(part, role)
            mapping.update(zip(keys, keys[1:] + keys[:1], strict=True))
    return mapping


def assignments(cid: str, arm: str, direction: str, other: str) -> tuple[Key, Key, Key, Key]:
    """Return desired source, recipient and two different wordings of one other situation."""
    desired, original = ("clinical", arm) if direction == "forward" else (arm, "clinical")
    return (cid, desired), (cid, original), (other, desired), (other, original)


def expected(cid: str, direction: str) -> int:
    return int(cid in CONTROLS or direction == "forward")


def counts(rows: Iterable[Row]) -> Row:
    block = list(rows)
    return dict(n=len(block), dropped=sum(r["recovery"] in ("", None) for r in block),
                recovered=sum(float(r["recovery"]) >= 0.5 for r in block if r["recovery"] not in ("", None)),
                specific=sum(float(r["specific"]) >= 0.25 for r in block if r["specific"] not in ("", None)),
                matches=sum(int(r["same_group"]) == int(r["predicted"]) for r in block),
                retained=sum(int(r["same_group"]) == int(r["target_group"]) for r in block),
                always=sum(int(r["same_group"]) for r in block))


def choose(rows: list[Row]) -> tuple[int, bool]:
    """Fix a layer using forward training comparisons alone, before consulting any other rows."""
    train = split("train")
    selected = [r for r in rows if r["case"] in train and r["direction"] == "forward"]
    scores = {}
    for layer in range(19):
        b = counts(r for r in selected if int(r["layer"]) == layer)
        if b["n"] != 12:
            raise ValueError("Incomplete training grid")
        scores[layer] = min(b["recovered"], b["specific"])
    qualifying = [i for i, score in scores.items() if score >= 9]
    return (qualifying[0], True) if qualifying else (max(scores, key=scores.__getitem__), False)


def validate(rows: list[Row]) -> None:
    other = donors()
    baselines: dict[Key, tuple[float, str, int]] = {}
    for r in rows:
        cid, arm, direction = (r[k] for k in KEYS[:3])
        if (other[cid] != r["donor"] or int(r["predicted"]) != expected(cid, direction)
                or r["mode"] not in ("prefix", "whole", "individual")
                or any(int(r[k]) < 0 for k in ("dst", "src_same", "src_clean", "src_corrupt"))):
            raise ValueError("Bad exchange design")
        for name in DETAILS:
            if (not 0 <= float(r[name]) <= 1 or not r[name + "_leader"]
                    or any(int(r[name + key]) not in (0, 1) for key in ("_group", "_tie"))):
                raise ValueError("Invalid probability or word")
        source, target, _, _ = assignments(cid, arm, direction, other[cid])
        for key, name in ((source, "source"), (target, "target")):
            record = (float(r[name]), r[name + "_leader"], int(r[name + "_group"]))
            if baselines.setdefault(key, record) != record:
                raise ValueError("Unmodified readout changed during the exchange grid")
        gap = float(r["source"]) - float(r["target"])
        if float(r["gap"]) != gap:
            raise ValueError("Wrong exchange gap")
        expected_values = effects("mass", gap, float(r["target"]), *[float(r[k]) for k in DETAILS[2:]])
        for k, v in expected_values.items():
            if (r[k] in ("", None)) != (v is None) or (v is not None and float(r[k]) != v):
                raise ValueError("Wrong exchange recovery")


def crosscheck(model: Any, trial: Trial, ids: list[int], notes: Row, mode: str) -> bool:
    """The original comparison covers a diagonal. Check every donor at each fixed layer."""
    layers = [0, 12, 25]
    checks: list[Row] = []
    notes[mode + "_grid"] = checks
    try:
        for layer, batch in predictions(model, trial, layers, mode):
            for j, label in enumerate(DETAILS[2:]):
                expected = trial.individual(model, layer, j).exp()
                actual = batch[j].exp()
                error = (actual - expected).abs().max().item()
                change = abs(sum(actual[ids[:3]].tolist()) - sum(expected[ids[:3]].tolist()))
                checks.append(dict(layer=layer, donor=label, probability_error=error, readout_error=change))
    except (ImportError, AttributeError, RuntimeError, ValueError, TypeError, AssertionError) as error:
        notes[mode + "_failure"] = type(error).__name__
        return False
    return ([(c["layer"], c["donor"]) for c in checks] == [(i, d) for i in layers for d in DETAILS[2:]]
            and all(c["probability_error"] <= 1e-4 and c["readout_error"] <= 1e-4 for c in checks))


def speed_check(model: Any, trial: Trial, ids: list[int], notes: Row) -> str:
    """Compare each proposed shortcut with a full, single, unbatched intervention."""
    import torch

    read = Readout(model, {})
    read.selected = ids[:3]
    ref = trial.sources[0].logp
    if prefix_check(model, trial, read, ref, notes) and crosscheck(model, trial, ids, notes, "prefix"):
        return "prefix"
    try:
        result = compare(model, trial, read, ref, torch.cat)
    except (AttributeError, RuntimeError, ValueError, TypeError, AssertionError) as exc:
        result = dict(enabled=False, reason=type(exc).__name__)
    notes["whole"] = result
    return "whole" if result["enabled"] and crosscheck(model, trial, ids, notes, "whole") else "individual"


def predictions(model: Any, trial: Trial, layers: list[int], mode: str) -> Iterator[tuple[int, Any]]:
    if mode == "prefix":
        yield from fast_predictions(model, trial, layers)
    elif mode == "whole":
        import torch

        yield from whole_predictions(model, trial, layers, torch.cat)
    else:
        for i in layers:
            yield i, [trial.individual(model, i, j) for j in range(3)]


def readout(name: str, tokenizer: Any, logp: Any, ids: list[int]) -> Row:
    data = states.label(tokenizer, logp.exp(), ids)
    return {name: data["mass"], name + "_leader": data["leader"], name + "_group": data["in_group"],
            name + "_tie": data["tie"]}


def measure(model: Any, tokenizer: Any, pending: list[Cell], prior: list[Row], stats: Row) -> Iterator[Row]:
    data = groups()
    ids = token_ids(tokenizer, inputs()["readout"]["tokens"])
    mode = None
    model.wording_resume = False
    model.wording_last_only = False
    model.wording_pack_final = True
    model.wording_prefix = (not getattr(model.cfg, "use_qk_norm", False)
                            and all(k in model.hook_dict for kv in KV for k in kv))
    extra = [k for kv in KV for k in kv] if model.wording_prefix else []
    mapping = donors()
    baselines: dict[Key, float] = {}
    for row in prior:
        cid = row["case"]
        src, dst, _, _ = assignments(cid, row["arm"], row["direction"], mapping[cid])
        baselines[src], baselines[dst] = float(row["source"]), float(row["target"])

    @lru_cache(maxsize=48)
    def state(key: Key) -> Arm:
        cid, arm = key
        tokens = model.to_tokens(data[cid]["prompts"][arm])
        logits, cache = states.capture(model, tokens, extra)
        logp = logits.log_softmax(-1)
        if key in baselines and readout("base", tokenizer, logp, ids)["base"] != baselines[key]:
            raise ValueError("Cannot combine different baseline predictions")
        return Arm(tokens, Layout(int(tokens.shape[1]), ()), logp, cache)

    wanted: dict[tuple[str, str, str], list[int]] = {}
    for cid, arm, direction, layer in pending:
        wanted.setdefault((cid, arm, direction), []).append(int(layer))
    for (cid, arm, direction), layers in wanted.items():
        other = mapping[cid]
        keys = assignments(cid, arm, direction, other)
        src, dst, pos, neg = (state(k) for k in keys)
        trial = Trial.at(dst, (src, pos, neg), "final")
        if mode is None:
            stats["comparison"] = {}
            mode = speed_check(model, trial, ids, stats["comparison"])
            print("Checked exchange mode", mode, stats["comparison"], flush=True)
        saved = {k: v for k, v in trial.positions.items() if not k.startswith("n_")}
        base = dict(saved, case=cid, arm=arm, direction=direction, donor=other, mode=mode,
                    predicted=expected(cid, direction), **readout("source", tokenizer, src.logp, ids),
                    **readout("target", tokenizer, dst.logp, ids))
        gap = base["source"] - base["target"]
        for i, batch in predictions(model, trial, layers, mode):
            row = dict(base, gap=gap, layer=i)
            for j, label in enumerate(DETAILS[2:]):
                row.update(readout(label, tokenizer, batch[j], ids))
            yield row | effects("mass", gap, row["target"], row["same"], row["clean"], row["corrupt"])
