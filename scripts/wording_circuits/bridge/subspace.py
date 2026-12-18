"""Fit exploratory directions on training contrasts only. Work in float32 until the state write."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from .. import Row
from ..followups import SEEDS, TARGETS, TRAIN, midpoint, predict
from ..lessons import groups, probes
from . import native
from . import rank_score as score


def principal(rows: list[Any], k: int) -> tuple[Any, list[float]]:
    """Use the origin for no wording difference, retaining a shared shift across contrasts."""
    import numpy as np

    matrix = np.stack(rows).astype(np.float32)
    _, singular, right = np.linalg.svd(matrix, full_matrices=False)
    if len(singular) < k or singular[k-1] <= singular[0] * max(matrix.shape) * np.finfo(np.float32).eps:
        raise ValueError("Insufficient independent training contrasts")
    return right[:k].T.copy(), singular.tolist()


def contrasts(train: dict[str, Row]) -> tuple[list[Any], list[Any]]:
    """For the arbitrary comparison, compare opposite labels in the same wording slot."""
    labels = probes.labels(None)
    wording = [arms["clinical"] - vector for arms in train.values() for a, vector in arms.items() if a != "clinical"]
    positive, negative = [[c for c in train if labels[c, "clinical"] == y] for y in (1, 0)]
    between = [train[p][a] - train[n][a] for p in positive for n in negative for a in train[p]]
    return wording, between


@dataclass
class Projection:
    basis: Any
    target: Any

    def apply(self, x: Any) -> Any:
        if self.basis.shape[1] == 1:
            return midpoint.replace(x, self.basis[:, 0], self.target[0])
        return x + self.basis @ (self.target - self.basis.T @ x)


def random_bases(width: int) -> dict[str, Any]:
    import numpy as np
    import torch

    result = {}
    for seed in SEEDS:
        draw = torch.randn((max(score.SIZES), width), generator=torch.Generator().manual_seed(seed))
        result[str(seed)] = np.linalg.qr(draw.numpy().T, mode="reduced")[0]
    return result


def fit(train: dict[str, Row], random: dict[str, Any], stats: Row) -> dict[str, Projection]:
    """One nested basis for each family and fit. Every basis has its own projected midpoint."""
    import numpy as np

    if tuple(train) != TRAIN or any(set(a) != {"clinical", "N1", "N2", "N3"} for a in train.values()):
        raise ValueError("Unknown training split")
    labels = probes.labels(None)
    stats.update(labels={c: labels[c, "clinical"] for c in TRAIN}, label_seed=probes.SEED,
                 spectra={}, bases={}, numpy=np.__version__)
    result = {}
    for fit_name in dict.fromkeys(f for f, _ in score.FITS):
        keep = {c: v for c, v in train.items() if fit_name != f"omit-{c}"}
        sizes = [k for f, k in score.FITS if f == fit_name]
        within, between = contrasts(keep)
        wording, s = principal(within, max(sizes))
        arbitrary, t = principal(between, max(sizes))
        stats["spectra"][fit_name] = dict(training=list(keep), wording=s, arbitrary=t)
        clinical, everyday = [np.stack([v for arms in keep.values() for a, v in arms.items()
                                        if (a == "clinical") == y]).mean(0) for y in (True, False)]
        for k in sizes:
            for method, basis in dict(wording=wording, arbitrary=arbitrary, **random).items():
                name = score.name(fit_name, k, method)
                u = basis[:, :k].copy()
                c, e = clinical @ u, everyday @ u
                center = (c + e) / 2
                if center.dtype != np.float32 or u.dtype != np.float32:
                    raise ValueError("Unexpected arithmetic precision")
                result[name] = Projection(u, center)
                stats["bases"][name] = dict(sha256=hashlib.sha256(u.tobytes()).hexdigest(),
                                            error=float(abs(u.T @ u - np.eye(k)).max()),
                                            midpoint=center.tolist())
    return result


def check(stats: Row) -> None:
    labels = probes.labels(None)
    keys = score.variants()
    bases = stats["bases"]
    spectra = stats["spectra"]
    if (stats["seeds"] != list(SEEDS) or stats["label_seed"] != probes.SEED
            or stats["labels"] != {c: labels[c, "clinical"] for c in TRAIN}
            or set(bases) != set(keys) or set(spectra) != {f for f, _ in score.FITS}):
        raise ValueError("Wrong fit, labels, or comparison seeds")
    for f, k in score.FITS:
        data = spectra[f]
        kept = [c for c in TRAIN if f != f"omit-{c}"]
        if (data["training"] != kept or len(data["wording"]) != 3 * len(kept)
                or len(data["arbitrary"]) != (16 if f == "full" else 8)):
            raise ValueError("Wrong training cases or contrast count")
        for values in (data["wording"], data["arbitrary"]):
            if not 0 < values[k-1] <= values[0] < math.inf or sorted(values, reverse=True) != values:
                raise ValueError("Invalid spectrum")
        stamps = set()
        for v in midpoint.NAMES:
            rec = bases[score.name(f, k, v)]
            stamp = rec["sha256"]
            if (not 0 <= rec["error"] < 1e-5 or len(rec["midpoint"]) != k or len(stamp) != 64
                    or stamp in stamps or not all(math.isfinite(a) for a in rec["midpoint"])
                    or (v in midpoint.RANDOM and stamp != bases[score.name("full", k, v)]["sha256"])):
                raise ValueError("Invalid subspace or midpoint")
            stamps.add(stamp)
    predict.check_replays(stats.get("discarded", []), {key: [keys] for key in TARGETS})


def measure(model: Any, tokenizer: Any, ids: list[int], stats: Row) -> Iterator[Row]:
    import torch

    data = groups()
    backend = predict.Backend(tokenizer, native.packed, native.serial, native.individual)
    states = native.training_states(model, tokenizer, data)
    train = {c: {a: v.numpy() for a, v in group.items()} for c, group in states.items()}
    projections = fit(train, random_bases(model.config.hidden_size), stats)
    check(stats)
    stats.update(checks=[], discarded=[])
    for key in TARGETS:
        prompt = native.capture(model, tokenizer, data[key[0]]["prompts"][key[1]], key)
        x = prompt.vector.float().numpy()
        changes = {name: torch.from_numpy(p.apply(x)).to(prompt.vector.dtype) for name, p in projections.items()}
        yield from predict.batch(model, prompt, changes, ids, stats["checks"] if key == TARGETS[0] else None,
                                 discarded=stats["discarded"], backend=backend)
