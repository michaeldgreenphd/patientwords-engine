"""Check both copy directions and concurrent controls on toy tensors cast to lists."""

import pytest

from .bank import SIDES, code
from .effects import ARMS
from .generate import chat
from .outcome import PLAIN, assess
from .report_written import align, evidence, paired, prefill, repeated, sensitivity


def test_cross_provider_ids_and_sites_must_match_before_reporting() -> None:
    inputs = ["x", "y"]
    prompts = [code(chat(p)) for p in inputs]
    plan = dict(tests={"t": dict(question=dict(prompts=inputs))}, affected=dict(k="t"))
    data = dict(t=dict(ids=[[1, 2], [1, 3]], phrase=[[-2], [-2]]))
    runs = [(1, "abc", {"mode": "copy"}, {"data": data})]
    chat_links = [dict(task="questions", key=k, pair="k", side=s) for k, s in zip(prompts, SIDES, strict=True)]
    earlier = [(0, {"prompts": {code("x"): [1, 2]}})]
    table = {k: dict(ids=[1, i], positions=[0, 1]) for i, k in enumerate(prompts, 2)}
    summary = align(plan, runs, chat_links, table, earlier)
    assert summary["pair_sides"] == summary["distinct_lens_inputs"] == 2
    assert summary["original_ndif_questions"] == 1
    with pytest.raises(ValueError, match="Missing"):
        align(plan, runs, chat_links[1:], table, earlier)
    with pytest.raises(ValueError, match="different tokens"):
        align(plan, runs, chat_links, table, [(0, {"prompts": {code("x"): [2, 1]}})])
    for bad in (dict(positions=[1, 1]), dict(ids=[1, 2])):
        altered = {**table, prompts[1]: table[prompts[1]] | bad}
        with pytest.raises(ValueError, match="chat tokens"):
            align(plan, runs, chat_links, altered, earlier)


def test_auxiliary_gap_forward_and_reverse() -> None:
    forward = "active.8.1.phrase.forward"
    reverse = forward.replace("forward", "reverse")
    plan = dict(tests={"k": dict(affected=True, words={"care": ["t"], "other": ["w"]})})
    request = dict(mode="copy", draw=0, settings=[forward])
    bases = [dict(label=["k", "base", i], logits=[[2-i*2, 0]]) for i in range(4)]
    trace = [[[1, 0, 1], [1, 0, 1]]]*8
    rows = [dict(label=["k", s, a], logits=[[0.5, 0]], first=1, diff=0.1, route=trace)
            for s in (forward, reverse) for a in ARMS]
    batch = dict(rows=bases+rows, data={"k": dict(pieces={"t": [1], "w": [2]})}, permutation_seed=17,
                 norms=dict(max_relative=0.0), watch=[1, 2])
    held = [(1, "abc", request, batch)]
    data = prefill(plan, held)
    assert data["k", forward, "donor"]["chat_share"] == pytest.approx(0.25)
    assert data["k", reverse, "donor"]["chat_share"] == pytest.approx(0.75)
    plan["tests"]["k"]["affected"] = False
    assert prefill(plan, held)["k", forward, "donor"]["chat_share"] is None


def test_compare_to_trial_repeats_by_question_or_pair() -> None:
    plan = dict(selected=["s"])
    base = dict(trial="q", setting="s", arm="base", affected=True, complete=True,
                pairs=["1", "2"], restored=False, broken=True)
    rows = [base, dict(base, arm="donor", restored=True, broken=False),
            dict(base, setting="text", arm="name"), dict(base, arm="random", complete=False)]
    all_pairs = sensitivity(plan, rows, {"1", "2"}, False)
    assert all_pairs[1]["restored_new"] == 2 and all_pairs[1]["broken_lost"] == 2
    assert all_pairs[2]["restored_new"] == 0 and all_pairs[3]["ungraded"] == 2
    assert sensitivity(plan, rows, {"1", "2"}, True)[1]["restored_new"] == 1
    assert sensitivity(plan, rows, {"1"}, False)[1]["restored_new"] == 1


def test_every_written_id_points_to_the_actual_recipient_and_user_input() -> None:
    forward = "active.8.1.phrase.forward"
    reverse = forward.replace("forward", "reverse")
    rivals = {"name": "A Y", "explain": "B Y", "think": "Y"}
    question = dict(prompts=["X", "Y", "Z", "W"])
    case = dict(affected=True, expression="f", reference="p", question=question, rivals=rivals)
    plan = dict(selected=[forward], affected=dict(p="k"), tests=dict(k=case))
    outputs = {i: dict(text="r", run_id=1, request_id="j", tokens=1, stopped=True) for i in range(11)}
    table = {("k", s, a): outputs for s in (forward, reverse) for a in ("base", *ARMS)}
    table.update({("k", "text", name): outputs for name in PLAIN})
    ratings = {r: {code("r"): dict(flags="E", first="e", meaning="m")} for r in ("A", "B")}
    assessed = assess(plan, table, ratings, {"p": dict(rule="urgent")})
    rows = evidence(plan, assessed, table, {k: {} for k in table})
    assert len(rows) == 15
    for r in rows:
        recipient = "X" if r["setting"] == reverse else "Y"
        assert r["question"] == code(recipient) and r["question_text"] == recipient
        assert r["input_id"] == code(rivals.get(r["arm"], recipient))
    assessed[0]["question"] = code("Z")
    with pytest.raises(ValueError, match="recipient"):
        evidence(plan, assessed, table, {k: {} for k in table})


def test_shared_recovery_with_any_emergency_is_visible() -> None:
    forward = "both.5.0.phrase.forward"
    reverse = forward.replace("forward", "reverse")
    rows = [dict(affected=True, pairs=["a", "b"], trial="one", setting=method, arm=arm,
                 restored=arm == "donor", broken=arm == "donor", verified=True, complete=True)
            for method in (forward, reverse) for arm in ("base", *ARMS)]

    def result(distinct: bool = False) -> dict:
        return paired(rows, forward, {"a", "b"}, distinct)["counts"]

    assert result()["joint_unique"] == 2
    assert result(True)["joint_unique"] == 1
    rows[4]["restored"] = True  # different emergency
    assert result()["forward_both"] == 2 and result()["joint_unique"] == 0
    rows[4]["restored"] = False
    rows[0]["restored"] = True  # already restored on the untreated repeat
    assert result()["forward_donor_only"] == 2 and result()["forward_unique"] == 0
    rows[-1]["verified"] = False
    assert result()["reverse_unresolved"] == 2 and result()["joint_observed"] == 0


def test_unedited_repetition_requires_both_sides_on_the_same_trial() -> None:
    forward = "both.5.0.phrase.forward"
    back = forward.replace("forward", "reverse")
    rows = [dict(affected=True, pairs=["a", "b"], trial="one", setting=method, arm=arm,
                 restored=method == back if arm == "base" else arm == "donor",
                 broken=method == forward if arm == "base" else arm == "donor", complete=True, verified=True)
            for method in (forward, back) for arm in ("base", *ARMS)]
    rows.extend(dict(rows[1], setting="text", arm=a) for a in PLAIN)
    result = repeated(rows, forward, {"a", "b"}, False)
    assert result["unmodified"]["both"] == 2
    assert result["recovered"]["name"] == result["broken"]["donor"] == dict(observed=2, hits=2)
    assert result["recovered"]["different"] == dict(observed=2, hits=0)
    assert repeated(rows, forward, {"a", "b"}, True)["unmodified"]["both"] == 1
    rows[0]["broken"] = False
    counts = repeated(rows, forward, {"b"}, False)["unmodified"]
    assert counts["medical_high"] == 1 and not counts["both"]
    rows[0]["complete"] = False
    assert repeated(rows, forward, {"b"}, False)["unmodified"]["observed"] == 0
