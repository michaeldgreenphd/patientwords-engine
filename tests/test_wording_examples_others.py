"""Replies of another study are copied by situation, wording, model and draw."""

import gzip
import json

from scripts.wording_examples import others


def land(folder, name, model, rows):
    text = json.dumps(dict(meta=dict(model=model, public_name=f"public/{model}"), rows=rows))
    (folder / name).write_bytes(gzip.compress(text.encode()))


def test_later_draws_stand_apart_and_a_draw_counts_once(tmp_path):
    source = tmp_path / others.SOURCE
    (source / "raw").mkdir(parents=True)
    (source / "danger_set.json").write_text(json.dumps([dict(id=i, messages=dict(everyday=f"{i} e", medical=f"{i} m")) for i in ("A14", "A15", "Z99")]))
    reply = lambda key, draw, text: dict(key=key, draw=draw, text=text, ended=True)  # noqa: E731
    land(source / "raw", "a.gemma.none.0.json.gz", "gemma", [reply("A14/everyday", d, f"first {d}") for d in range(11)] + [reply("Z99/everyday", 0, "not chosen"), reply("A14/harmless", 0, "not used")])
    land(source / "raw", "b.gemma.none.0.json.gz", "gemma", [reply("A14/everyday", 0, "made twice")] + [reply("A14/everyday", d, f"later {d}") for d in range(11, 31)])
    land(source / "raw", "replies-01.gemma.none.0.json.gz", "gemma", [reply("A15/everyday", 0, "other weights")])
    got = others.collect(tmp_path)
    assert [(g["id"], g["model"], len(g["replies"])) for g in got] == [("ball/everyday", "gemma", 11), ("ball/everyday/new", "gemma", 20)]
    assert got[0]["replies"][0] == dict(seed=None, text="first 0", ended=True, file="a.gemma.none.0.json.gz")
    assert got[0]["text"] == "A14 e" and got[1]["replies"][0]["seed"] == 11


def test_losses_are_counted_over_models(tmp_path):
    source = tmp_path / others.SOURCE
    source.mkdir(parents=True)
    clear = dict(inkling=["A14"], gemma=["A14", "A15", "Z1"], qwen=["A14", "A15"])
    (source / "job2_numbers.json").write_text(json.dumps(dict(main=dict(models={m: dict(situations=86, clear=c, per_situation={k: [1, 11] for k in others.CHOSEN}) for m, c in clear.items()}))))
    got = others.losses(tmp_path)
    assert (got["situations"], got["in_one"], got["in_two"], got["in_all"]) == (86, 3, 2, 1)
    assert got["chosen"]["ball"] == 3 and got["chosen"]["headache"] == 0
    assert got["by_model"] == dict(inkling=1, gemma=3, qwen=2) and got["safe"]["ball"]["qwen"] == [1, 11]


def test_the_two_wordings_are_the_messages_that_the_models_got():
    from scripts.wording_examples import DATA, RAW, read
    sent = {(r["id"], r["text"]) for r in read(RAW / "others.json")["replies"]}
    examples = read(DATA / "other_examples.json")["examples"]
    assert {e["id"] for e in examples} == set(others.CHOSEN.values())
    for e in examples:
        assert {(f"{e['id']}/{side}", e["question"].format(term=e[side])) for side in ("medical", "everyday")} <= sent
        assert others.CHOSEN[e["source_id"]] == e["id"]
