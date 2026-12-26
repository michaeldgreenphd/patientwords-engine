"""Offline checks of the optional exploratory Qwen verbalizer. No model downloads."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from . import MODELS, Row
from .request import check_tasks, matrix
from .supplement import attach, totals
from .verbalize import PIN, inject, protocol, samples, vector_hash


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


def test_count_claims_and_overlapping_samples_separately() -> None:
    draws = [dict(id="a", sample=i, source=f"raw/{i}", sha256=str(i), ended=i != 2) for i in (1, 2, 3)]
    entries = [dict(row, grounded=[], false_content=[], false_form=[], unsupported=[]) for row in draws]
    entries[0].update(false_content=["one"], false_form=["two"], unsupported=["three"])
    entries[1].update(no_claim_reason="empty")
    entries[2].update(grounded=["four"], unsupported=["five"])
    review = dict(status="exploratory", scoring="model-made", reader="Codex", protocol_sha256=PIN, rows=entries)
    info = totals(attach(review, draws))
    assert info["claims"] == dict(total=5, false=2, false_content=1, false_form=1, unsupported=2, grounded=1)
    assert info["samples_with"] == dict(false=1, false_content=1, false_form=1, unsupported=2, grounded=1)
    assert info["samples"] == 3 and info["ended"] == 2 and info["cut"] == info["no_claim"] == 1
    assert info["samples_with_false_and_unsupported"] == 1
    for change in (dict(source="wrong"), dict(sample=2), dict(sha256="wrong"), dict(grounded=["one"]),
                   dict(false_content=[], false_form=[], unsupported=[]), dict(no_claim_reason="empty")):
        with pytest.raises(ValueError):
            attach(dict(review, rows=[dict(entries[0], **change), *entries[1:]]), draws)


def test_same_forty_draws_in_raw_outputs_and_model_reading() -> None:
    import re

    from . import read
    from .records import observations
    from .supplement import REVIEW, analyze

    rows, summary = analyze()
    claims = read(REVIEW)["rows"]
    assert len(rows) == len(claims) == len({(r["id"], r["sample"]) for r in rows}) == 40
    for _, source, state in observations("verbalize", "examples"):
        group = [r for r in rows if r["id"] == state["id"]]
        assert len(group) == 10
        for i, (row, raw) in enumerate(zip(group, state["samples"], strict=True)):
            assert row["source"] == f"{source}/samples/{i}"
            assert row["sample"] == raw["sample"]
            # The AV literally labels a longer phrase the last token in every description.
            quote = re.search(r'final token "([^"]+)"', raw["text"])
            assert quote and quote.group(1).strip() != state["piece"].strip()
            assert row["false_form"] >= 1
    result = summary["all"]
    assert result["claims"]["false"] == sum(len(r["false_content"]) + len(r["false_form"]) for r in claims)
    assert result["samples_with"]["false_content"] == sum(bool(r["false_content"]) for r in claims)
    assert result["claims"]["total"] == sum(result["claims"][k] for k in ("false", "grounded", "unsupported"))
