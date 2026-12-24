"""Offline checks of the optional exploratory Qwen verbalizer. No model downloads."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from . import MODELS, Row
from .request import check_tasks, matrix
from .verbalize import inject, protocol, samples, vector_hash


def test_only_original_source_states() -> None:
    spec = protocol()
    job = dict(kind="verbalize", model=spec["base"], items=spec["tasks"], minutes=90,
               label="qwen-verbalizer", group="examples")
    request = dict(status="exploratory", request="optional-nla", jobs=[job])
    assert matrix(request, 1994) == [dict(label=job["label"], minutes=90)]
    assert spec["tasks"] == [f"{case}__{side}" for case in ("stroke", "seizure")
                             for side in ("medical", "everyday")]
    for change in (dict(model=MODELS[1]), dict(group="wordings"), dict(items=[]),
                   dict(items=["seizure__condition"]), dict(items=["chest__medical"])):
        with pytest.raises(ValueError, match="Qwen"):
            matrix(dict(request, jobs=[dict(job, **change)]), 1994)
    with pytest.raises(ValueError, match="Repeated"):
        check_tasks([job, dict(job, label="qwen-copy")])


def test_normalized_embedding_changes_only_one_slot() -> None:
    torch = pytest.importorskip("torch")
    embeddings = torch.ones(1, 3, 2)
    output = inject(embeddings, 1, [3., -4.], 1000.)
    assert output[0, 1].tolist() == pytest.approx([600., -800.])
    assert torch.equal(embeddings, torch.ones_like(embeddings))
    assert torch.equal(output[:, [0, 2]], embeddings[:, [0, 2]])
    assert vector_hash([3., -4.]) != vector_hash([-4., 3.])
    for site, vector in ((0, [0., 0.]), (-1, [1., 2.]), (3, [1., 2.]), (1, [1.]), (1, [1., float("nan")])):
        with pytest.raises(ValueError):
            inject(embeddings, site, vector, 1000.)


def test_preserve_cut_empty_and_ended_samples() -> None:
    decoder = SimpleNamespace(decode=lambda ids, **kwargs: "".join(str(i) for i in ids if i != 9))
    config: Row = dict(num_return_sequences=3, max_new_tokens=4, eos_token_id=[9])
    draws = [[1, 9, 0, 0], [9, 0, 0, 0], [3, 4, 5, 6]]
    result = samples(decoder, draws, config)
    assert [r["token_ids"] for r in result] == [[1, 9], [9], draws[-1]]
    assert [r["text"] for r in result] == ["1", "", "3456"]
    assert [r["ended"] for r in result] == [True, True, False]
    for wrong in (draws[:2], [[], *draws[:2]], [*draws[:2], [1, 2]]):
        with pytest.raises(ValueError):
            samples(decoder, wrong, config)
