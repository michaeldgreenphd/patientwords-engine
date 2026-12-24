"""Hosted Jacobian-lens readout path (scripts/jlens_readout.py) - offline.

The Neuronpedia lens response schema is undocumented, so the parser is
defensive across the plausible shapes; these tests pin each recognized shape,
the depth classification, the unsupported-model probe contract, and the
trigger/workflow wiring (defaults dict completeness, part naming, distinct
output filenames so behavioral collectors never ingest lens readouts).
"""

import importlib.util
import json
from pathlib import Path

import yaml

_ROOT = Path(__file__).resolve().parents[1]
_MODULE_PATH = _ROOT / "scripts" / "jlens_readout.py"
_SPEC = importlib.util.spec_from_file_location("jlens_readout", _MODULE_PATH)
jlens = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(jlens)

_FT_PATH = _ROOT / "scripts" / "fire_trigger.py"
_FT_SPEC = importlib.util.spec_from_file_location("fire_trigger", _FT_PATH)
ft = importlib.util.module_from_spec(_FT_SPEC)
_FT_SPEC.loader.exec_module(ft)


def _response(layers):
    """Response with two positions; the FINAL one carries `layers`."""
    return {"meta": {}, "tokens": [{"layers": []}, {"layers": layers}], "done": {}}


def test_depth_profile_layers_shape_with_dict_tokens():
    resp = _response([
        {"layer": 3, "topTokens": [{"token": " alpha"}, {"token": "beta"}]},
        {"layer": 7, "topTokens": [{"token": " tgt"}, {"token": " alpha"}]},
    ])
    profile, status = jlens.depth_profile(resp, "tgt", topn=8)
    assert status == "ok"
    assert [(e["layer"], e["target_rank"]) for e in profile] == [(3, None), (7, 1)]
    assert profile[0]["top1"] == " alpha"


def test_depth_profile_pair_list_and_bare_string_tokens():
    resp = _response([
        {"layer": 1, "top": [[" tgt", 0.4], ["other", 0.1]]},
        {"layer": 2, "tokens": ["plain", " tgt"]},
    ])
    profile, status = jlens.depth_profile(resp, "tgt", topn=8)
    assert status == "ok"
    assert [(e["layer"], e["target_rank"]) for e in profile] == [(1, 1), (2, 2)]


def test_depth_profile_lens_wrapper_and_numeric_dict_shapes():
    wrapped = _response([])
    wrapped["tokens"][-1] = {"lens": {"JACOBIAN_LENS": {"layers": [
        {"layer": 5, "topTokens": [{"token": " tgt"}]}]}}}
    profile, status = jlens.depth_profile(wrapped, "tgt", topn=8)
    assert status == "ok" and profile[0]["layer"] == 5 and profile[0]["target_rank"] == 1

    numeric = _response([])
    numeric["tokens"][-1] = {"2": [" x"], "10": [" tgt"]}
    profile, status = jlens.depth_profile(numeric, "tgt", topn=8)
    assert status == "ok"
    assert [(e["layer"], e["target_rank"]) for e in profile] == [(2, None), (10, 1)]


def test_depth_profile_unrecognized_shape_reports_not_crashes():
    resp = _response([])
    resp["tokens"][-1] = {"mystery": True}
    profile, status = jlens.depth_profile(resp, "tgt", topn=8)
    assert profile == []
    assert "unrecognized layer shape" in status


def test_depth_profile_no_tokens():
    profile, status = jlens.depth_profile({"meta": {}}, "tgt", topn=8)
    assert profile == [] and status == "no tokens[] in response"


def test_confirmed_hosted_schema_results_top_tokens_with_meta_layers():
    """The REAL response shape, pinned 2026-07-11 against a committed
    gemma-2-2b raw response: tokens[i].results = [{type, top_tokens:
    [[strings] per layer]}], layer numbering from meta.layers_by_type."""
    resp = {
        "meta": {"kind": "meta", "model": "gemma-2-2b",
                 "layers_by_type": {"JACOBIAN_LENS": [0, 1, 2]},
                 "top_n": 8, "prompt_len": 2},
        "tokens": [
            {"kind": "token", "position": 0, "token": "x", "results": []},
            {"kind": "token", "position": 1, "token": " y", "is_generated": False,
             "results": [{"type": "JACOBIAN_LENS",
                          "top_tokens": [["</em>", " junk"],
                                         [" tgt", " other"],
                                         [" other", " tgt"]]}]},
        ],
        "done": {},
    }
    profile, status = jlens.depth_profile(resp, "tgt", topn=8)
    assert status == "ok"
    assert [(e["layer"], e["target_rank"], e["match"]) for e in profile] == [
        (0, None, None), (1, 1, "exact"), (2, 2, "exact")]


def test_confirmed_schema_layer_numbers_fall_back_positional_on_meta_mismatch():
    resp = {
        "meta": {"layers_by_type": {"JACOBIAN_LENS": [5]}},  # wrong length
        "tokens": [{"results": [{"type": "JACOBIAN_LENS",
                                 "top_tokens": [[" tgt"], [" x"]]}]}],
    }
    profile, status = jlens.depth_profile(resp, "tgt", topn=8)
    assert status == "ok"
    assert [e["layer"] for e in profile] == [0, 1]


def test_prefix_match_catches_wordpiece_and_singular_forms():
    # Observed on the batch-6 probe: target ' antivirals' surfaces in the lens
    # as ' antiviral' (singular / leading wordpiece). Prefix matches count;
    # short function words never do.
    variants = jlens.target_variants("antivirals")
    assert jlens.target_match(" antivirals", variants) == "exact"
    assert jlens.target_match(" antiviral", variants) == "prefix"
    assert jlens.target_match(" anti", variants) == "prefix"
    assert jlens.target_match(" ant", variants) is None      # under MIN_PREFIX_CHARS
    assert jlens.target_match(" the", jlens.target_variants("therapy")) is None  # strip floor
    assert jlens.target_match(" ther", jlens.target_variants("therapy")) == "prefix"
    assert jlens.target_match(" unrelated", variants) is None


def test_exhausted_500_retries_is_probe_negative_before_any_success(tmp_path, monkeypatch):
    """Observed 2026-07-11: the endpoint answers persistent 500s for unserved
    models. Before any successful measurement that records supported=false and
    exits 0; after a success it must abort loudly (a truncated batch is a
    failure, not evidence of non-support)."""
    pairs = [{"top_prompt": "clin", "bottom_prompt": "pat",
              "target_clinical_token": "tgt", "generation": {}}]
    pairs_path = tmp_path / "pairs_z.json"
    pairs_path.write_text(json.dumps(pairs), encoding="utf-8")

    class Fake500:
        status_code = 500
        text = "internal"

    class FakeSession:
        headers = {}

        def post(self, *a, **k):
            return Fake500()

    import sys
    import types
    fake_requests = types.SimpleNamespace(
        Session=lambda: FakeSession(),
        exceptions=types.SimpleNamespace(ConnectionError=OSError, Timeout=OSError),
    )
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    monkeypatch.setattr(jlens.time, "sleep", lambda s: None)
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(pairs_path), "--model", "maybe-1b",
                     "--out", str(out), "--limit", "1"])
    assert rc == 0
    probe = json.loads((out / "jlens_probe.json").read_text(encoding="utf-8"))
    assert probe["supported"] is False
    assert "500" in probe["detail"] and "re-probe" in probe["detail"]

    # mid-batch: first prompt succeeds, second 500s forever -> the pair is
    # recorded as an error row, the partial summary still lands on disk, and
    # the exit is nonzero (loud). Contract changed 2026-07-28: two 17T runs
    # each lost 60 measured pairs to the old bare raise on one poisoned pair.
    class FlakySession:
        headers = {}
        calls = 0

        def post(self, *a, **k):
            FlakySession.calls += 1
            if FlakySession.calls == 1:
                class OK:
                    status_code = 200
                    text = ""

                    def raise_for_status(self):
                        pass

                    def json(self):
                        return {"meta": {}, "tokens": [{"results": []}], "done": {}}
                return OK()
            return Fake500()

    fake_requests.Session = lambda: FlakySession()
    out2 = tmp_path / "out2"
    rc = jlens.main(["--pairs", str(pairs_path), "--model", "maybe-1b",
                     "--out", str(out2), "--limit", "1"])
    assert rc == 1
    summary = json.loads((out2 / "jlens_summary.part_01.json").read_text(encoding="utf-8"))
    assert summary["results"] == []
    assert summary["errors"][0]["index"] == 1
    assert "patient" in summary["errors"][0]["error"]


def _ok_response():
    class OK:
        status_code = 200
        text = ""

        def raise_for_status(self):
            pass

        def json(self):
            return {"meta": {}, "tokens": [{"results": []}], "done": {}}
    return OK()


def _fake_requests_module(session_factory):
    import types
    return types.SimpleNamespace(
        Session=session_factory,
        exceptions=types.SimpleNamespace(ConnectionError=OSError, Timeout=OSError),
    )


def _pairs_file(tmp_path, n):
    pairs = [{"top_prompt": f"clin {i}", "bottom_prompt": f"pat {i}",
              "target_clinical_token": "tgt", "generation": {}} for i in range(n)]
    path = tmp_path / "pairs_z.json"
    path.write_text(json.dumps(pairs), encoding="utf-8")
    return path


def test_poisoned_pair_is_skipped_and_batch_continues(tmp_path, monkeypatch):
    """One pair that 500s forever must not truncate the batch: it becomes an
    error row and every later pair is still measured (17T field failure)."""
    class Fake500:
        status_code = 500
        text = "internal"

    class Session:
        headers = {}

        def post(self, *a, **k):
            # Pair 2 (prompts "clin 1"/"pat 1") 500s persistently - a poisoned
            # pair; every other prompt succeeds. Keyed on the prompt so the
            # retry loop's call count is irrelevant.
            if "1" in (k.get("json") or {}).get("prompt", ""):
                return Fake500()
            return _ok_response()

    import sys
    monkeypatch.setitem(sys.modules, "requests", _fake_requests_module(lambda: Session()))
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    monkeypatch.setattr(jlens.time, "sleep", lambda s: None)
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(_pairs_file(tmp_path, 3)), "--model", "maybe-1b",
                     "--out", str(out), "--limit", "3"])
    assert rc == 1
    summary = json.loads((out / "jlens_summary.part_01.json").read_text(encoding="utf-8"))
    measured = [r["index"] for r in summary["results"]]
    assert 1 in measured and 3 in measured
    assert [e["index"] for e in summary["errors"]] == [2]
    assert "partial" not in summary  # completed the chunk despite the error row


def test_three_consecutive_failures_stop_the_run_keeping_data(tmp_path, monkeypatch):
    """Consecutive pair failures mean the endpoint is down, not a poisoned
    prompt: stop after 3, keep the measured prefix, mark partial, exit loud."""
    class Fake500:
        status_code = 500
        text = "internal"

    class Session:
        headers = {}
        calls = 0

        def post(self, *a, **k):
            Session.calls += 1
            if Session.calls <= 2:  # pair 1 OK
                return _ok_response()
            return Fake500()        # everything after: down

    import sys
    monkeypatch.setitem(sys.modules, "requests", _fake_requests_module(lambda: Session()))
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    monkeypatch.setattr(jlens.time, "sleep", lambda s: None)
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(_pairs_file(tmp_path, 9)), "--model", "maybe-1b",
                     "--out", str(out), "--limit", "9"])
    assert rc == 1
    summary = json.loads((out / "jlens_summary.part_01.json").read_text(encoding="utf-8"))
    assert len(summary["results"]) == 1
    assert len(summary["errors"]) == 3
    assert summary["partial"] is True and "consecutive" in summary["_partial"]


def test_summary_flushes_incrementally_during_the_run(tmp_path, monkeypatch):
    """A crash or job timeout mid-run must still leave the measured prefix on
    disk: the part file is flushed after every pair (marked as an in-progress
    partial), so the workflow's always() commit step lands it."""
    seen = {}

    class Session:
        headers = {}
        calls = 0

        def post(self, *a, **k):
            Session.calls += 1
            if Session.calls == 3:  # pair 1 done; peek at disk before pair 2 finishes
                path = tmp_path / "out" / "jlens_summary.part_01.json"
                seen["mid_run"] = json.loads(path.read_text(encoding="utf-8"))
            return _ok_response()

    import sys
    monkeypatch.setitem(sys.modules, "requests", _fake_requests_module(lambda: Session()))
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    monkeypatch.setattr(jlens.time, "sleep", lambda s: None)
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(_pairs_file(tmp_path, 2)), "--model", "maybe-1b",
                     "--out", str(out), "--limit", "2"])
    assert rc == 0
    assert len(seen["mid_run"]["results"]) == 1
    assert seen["mid_run"]["partial"] is True
    final = json.loads((out / "jlens_summary.part_01.json").read_text(encoding="utf-8"))
    assert len(final["results"]) == 2
    assert "partial" not in final and "errors" not in final


def test_target_variants_cover_space_and_case_but_not_substrings():
    v = jlens.target_variants("sleep")
    assert {"sleep", " sleep", "Sleep", " Sleep"} == v
    assert "sleeping" not in v
    assert jlens.target_variants("") == set()
    assert jlens.target_variants(None) == set()


def test_classify_absent_suppressed_retained():
    readable = [{"layer": 10, "target_rank": 2, "top1": "x"},
                {"layer": 25, "target_rank": None, "top1": "y"}]
    absent = [{"layer": 10, "target_rank": None, "top1": "x"},
              {"layer": 25, "target_rank": None, "top1": "y"}]
    retained = [{"layer": 10, "target_rank": 3, "top1": "x"},
                {"layer": 25, "target_rank": 1, "top1": "t"}]
    assert jlens.classify(retained, readable)["patient_depth_class"] == "suppressed"
    assert jlens.classify(retained, absent)["patient_depth_class"] == "absent"
    assert jlens.classify(retained, retained)["patient_depth_class"] == "retained"
    assert jlens.classify(retained, [])["patient_depth_class"] is None
    out = jlens.classify(retained, readable)
    assert out["first_layer"] == {"clinical": 10, "patient": 10}
    assert out["last_layer_rank"] == {"clinical": 1, "patient": None}


def test_build_summary_carries_join_keys_and_credit():
    s = jlens.build_summary("qwen3-1.7b", [], start_index=6, topn=8)
    assert s["backend"] == "jlens-hosted"
    assert s["graph_model"] == "qwen3-1.7b"
    assert s["start_index"] == 6
    assert "anthropics/jacobian-lens" in s["method_credit"]


def test_logit_lens_type_threads_through_body_and_parser():
    # LOGIT_LENS comparison arm (2026-07-14): the request asks for it and the
    # parser reads the matching results entry, not the first one it sees.
    body = jlens.lens_request_body("gemma-2-2b", "p", 8, "LOGIT_LENS")
    assert body["type"] == ["LOGIT_LENS"]
    token_entry = {"results": [
        {"type": "JACOBIAN_LENS", "top_tokens": [["a"]]},
        {"type": "LOGIT_LENS", "top_tokens": [["b"]]},
    ]}
    resp = {"meta": {"layers_by_type": {"JACOBIAN_LENS": [0], "LOGIT_LENS": [0]}}}
    assert list(jlens._layer_entries_from_results(token_entry, resp, "LOGIT_LENS")) == [(0, ["b"])]
    assert list(jlens._layer_entries_from_results(token_entry, resp)) == [(0, ["a"])]


def test_output_filename_never_collides_with_behavioral_summaries():
    # Collectors glob batch_summary*.json; the lens path must not match it.
    src = _MODULE_PATH.read_text(encoding="utf-8")
    assert "jlens_summary." in src
    assert 'f"batch_summary' not in src


def test_fire_trigger_knows_jlens_readout():
    assert "jlens-readout" in ft.TRIGGERS
    assert ft.KNOWN_KEYS["jlens-readout"] == frozenset(
        {"models", "pairs_file", "limit", "offset", "topn", "lens_type", "steer_spec",
         "save_raw", "commit_outputs"})
    # unknown-key typo is a hard error, like every other trigger
    try:
        ft.validate_params("jlens-readout", {"models": "m", "topN": "8"})
    except ValueError as exc:
        assert "topN" in str(exc)
    else:
        raise AssertionError("unknown key accepted")


def test_workflow_wiring_defaults_and_part_naming():
    wf = _ROOT / ".github" / "workflows" / "jlens_readout.yml"
    parsed = yaml.safe_load(wf.read_text(encoding="utf-8"))
    assert parsed["concurrency"]["cancel-in-progress"] is False
    text = wf.read_text(encoding="utf-8")
    # push-path defaults dict must contain every trigger key (CI silently
    # drops keys absent from `defaults`)
    for key in ('"models"', '"pairs_file"', '"limit"', '"offset"', '"topn"',
                '"lens_type"', '"steer_spec"', '"save_raw"', '"commit_outputs"'):
        assert f"{key}:" in text.replace(f"{key} :", f"{key}:"), key
    # steering runs route to jlens_steer.py and __jsteer_ dirs
    assert 'KIND="jsteer"' in text
    assert "scripts/jlens_steer.py" in text
    assert '".github/trigger/jlens-readout.json"' in text
    assert "part_%02d' $((OFFSET + 1))" in text     # part naming from offset
    assert "__${KIND}_${MODEL}" in text             # dir distinct from logits dirs
    # LOGIT_LENS comparison runs must never write into __jlens_ dirs
    assert 'KIND="loglens"' in text
    assert "--lens-type" in text
    assert "NEURONPEDIA_API_KEY" in text
    # list->string normalization before str(): the push path must join lists
    assert 'isinstance(cfg.get("models"), list)' in text


def test_unsupported_model_probe_contract(tmp_path, monkeypatch):
    """A 404-ish response records supported=false and exits 0 (probe runs
    across the matrix must stay green on unsupported models)."""
    pairs = [{"top_prompt": "clin", "bottom_prompt": "pat",
              "target_clinical_token": "tgt", "generation": {}}]
    pairs_path = tmp_path / "pairs_x.json"
    pairs_path.write_text(json.dumps(pairs), encoding="utf-8")

    class FakeResp:
        status_code = 404
        text = "model not found"

    class FakeSession:
        headers = {}

        def post(self, *a, **k):
            return FakeResp()

    import sys
    import types
    fake_requests = types.SimpleNamespace(
        Session=lambda: FakeSession(),
        exceptions=types.SimpleNamespace(ConnectionError=OSError, Timeout=OSError),
    )
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(pairs_path), "--model", "nope-1b",
                     "--out", str(out), "--limit", "1"])
    assert rc == 0
    probe = json.loads((out / "jlens_probe.json").read_text(encoding="utf-8"))
    assert probe == {"model": "nope-1b", "supported": False,
                     "detail": probe["detail"], "checked_utc": probe["checked_utc"]}
    assert "404" in probe["detail"]
    assert not list(out.glob("jlens_summary*"))


def test_supported_model_end_to_end_summary(tmp_path, monkeypatch):
    pairs = [{"top_prompt": "clin", "bottom_prompt": "pat",
              "target_clinical_token": "tgt", "generation": {}}] * 2
    pairs_path = tmp_path / "pairs_y.json"
    pairs_path.write_text(json.dumps(pairs), encoding="utf-8")

    layers = [{"layer": 4, "topTokens": [{"token": " tgt"}]},
              {"layer": 20, "topTokens": [{"token": " other"}]}]

    class FakeResp:
        status_code = 200
        text = ""

        def raise_for_status(self):
            pass

        def json(self):
            return {"meta": {}, "tokens": [{"layers": layers}], "done": {}}

    class FakeSession:
        headers = {}

        def post(self, *a, **k):
            return FakeResp()

    import sys
    import types
    fake_requests = types.SimpleNamespace(
        Session=lambda: FakeSession(),
        exceptions=types.SimpleNamespace(ConnectionError=OSError, Timeout=OSError),
    )
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    out = tmp_path / "out"
    rc = jlens.main(["--pairs", str(pairs_path), "--model", "qwen3-1.7b",
                     "--out", str(out), "--offset", "1", "--save-raw"])
    assert rc == 0
    summary = json.loads((out / "jlens_summary.part_02.json").read_text(encoding="utf-8"))
    assert summary["start_index"] == 2
    assert len(summary["results"]) == 1
    r = summary["results"][0]
    assert r["index"] == 2                       # global 1-based join key
    assert r["patient_depth_class"] == "suppressed"
    assert r["first_layer"] == {"clinical": 4, "patient": 4}
    probe = json.loads((out / "jlens_probe.json").read_text(encoding="utf-8"))
    assert probe["supported"] is True and probe["pairs_measured"] == 1
    assert list((out / "jlens_raw").glob("pair_002_*.json.gz"))


def test_midbatch_unsupported_keeps_measured_pairs(tmp_path, monkeypatch):
    """F-H09 (audit 1, 2026-07-17): a mid-batch 4xx is an anomaly, not a
    capability verdict - measured pairs must land (marked partial) and the
    probe must not flip to supported=false."""
    import importlib.util
    import json as _json
    import sys
    import types
    from pathlib import Path as _P

    spec = importlib.util.spec_from_file_location(
        "jlens_readout_h09", _P(__file__).resolve().parents[1] / "scripts" / "jlens_readout.py")
    jr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jr)

    pairs = tmp_path / "pairs.json"
    pairs.write_text(_json.dumps([
        {"top_prompt": "c1", "bottom_prompt": "p1", "target_clinical_token": " t"},
        {"top_prompt": "c2", "bottom_prompt": "p2", "target_clinical_token": " t"},
    ]), encoding="utf-8")

    calls = {"n": 0}

    def fake_post(session, body, timeout=180.0):
        calls["n"] += 1
        if calls["n"] >= 3:  # pair 2, clinical side: a prompt-specific 400
            return None, "unsupported (400): bad prompt"
        return {"meta": {"layers_by_type": {"JACOBIAN_LENS": [0]}},
                "tokens": [{"kind": "token", "position": 0, "token": "x",
                            "results": [{"type": "JACOBIAN_LENS", "top_tokens": [[" t"]]}]}]}, None

    monkeypatch.setattr(jr, "post_lens", fake_post)
    fake_requests = types.SimpleNamespace(Session=lambda: types.SimpleNamespace(headers={}))
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test")

    out = tmp_path / "out"
    rc = jr.main(["--model", "gemma-2-2b", "--pairs", str(pairs),
                  "--out", str(out)])
    assert rc == 0
    summary = _json.loads((out / "jlens_summary.part_01.json").read_text())
    assert len(summary["results"]) == 1
    assert summary["partial"] is True
    probe = _json.loads((out / "jlens_probe.json").read_text())
    assert probe["supported"] is True


def test_insights_refuses_empty_census(tmp_path, monkeypatch, capsys):
    """F-H08 (audit 1, 2026-07-17): no lens summaries for the base model must
    refuse (exit 3), never overwrite the committed census with an empty one."""
    import importlib.util
    import sys
    from pathlib import Path as _P

    spec = importlib.util.spec_from_file_location(
        "jlens_insights_h08", _P(__file__).resolve().parents[1] / "scripts" / "jlens_insights.py")
    ji = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ji)

    out = tmp_path / "census.json"
    out.write_text("{\"n_pairs\": 42}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["jlens_insights.py",
                                      "--trace-root", str(tmp_path / "missing"),
                                      "--out", str(out)])
    rc = ji.main()
    assert rc == 3
    assert "refused" in capsys.readouterr().out
    assert out.read_text() == "{\"n_pairs\": 42}"


def test_a_prompt_longer_than_the_route_takes_is_an_error_and_not_an_unserved_model(tmp_path, monkeypatch):
    """The route answers 400 to a prompt over 1,024 characters. Sent first, it recorded the model as not served."""
    sent = []

    class Session:
        headers = {}

        def post(self, *a, **k):
            sent.append(k["json"]["prompt"])
            return _ok_response()

    import sys
    monkeypatch.setitem(sys.modules, "requests", _fake_requests_module(lambda: Session()))
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    path = _pairs_file(tmp_path, 2)
    pairs = json.loads(path.read_text(encoding="utf-8"))
    pairs[0]["bottom_prompt"] = "x" * 1025
    path.write_text(json.dumps(pairs), encoding="utf-8")
    out = tmp_path / "out"
    assert jlens.main(["--pairs", str(path), "--model", "maybe-1b", "--out", str(out)]) == 1
    assert sent == [pairs[1]["top_prompt"], pairs[1]["bottom_prompt"]]
    summary = json.loads((out / "jlens_summary.part_01.json").read_text(encoding="utf-8"))
    assert [e["index"] for e in summary["errors"]] == [1]
    assert [r["index"] for r in summary["results"]] == [2]
    assert json.loads((out / "jlens_probe.json").read_text(encoding="utf-8"))["supported"] is True


def test_another_lens_is_never_read_as_the_requested_one():
    response = {"meta": {"layers_by_type": {"LOGIT_LENS": [0]}},
                "tokens": [{"results": [{"type": "LOGIT_LENS", "top_tokens": [[" tgt"]]}]}]}
    assert jlens.depth_profile(response, "tgt", 8, "JACOBIAN_LENS")[0] == []
    assert jlens.depth_profile(response, "tgt", 8, "LOGIT_LENS")[1] == "ok"


def test_a_too_long_prompt_is_no_evidence_that_the_model_is_served(tmp_path, monkeypatch):
    """It is found before any call, so a refusal of the next pair is still the first answer of the endpoint."""
    import sys
    import types

    class Refuses:
        headers = {}

        def post(self, *a, **k):
            return types.SimpleNamespace(status_code=404, text="model not found")

    monkeypatch.setitem(sys.modules, "requests", _fake_requests_module(lambda: Refuses()))
    monkeypatch.setenv("NEURONPEDIA_API_KEY", "test-key")
    path = _pairs_file(tmp_path, 2)
    pairs = json.loads(path.read_text(encoding="utf-8"))
    pairs[0]["bottom_prompt"] = "x" * 1025
    path.write_text(json.dumps(pairs), encoding="utf-8")
    out = tmp_path / "refused"
    assert jlens.main(["--pairs", str(path), "--model", "nope-1b", "--out", str(out)]) == 0
    assert json.loads((out / "jlens_probe.json").read_text(encoding="utf-8"))["supported"] is False

    path.write_text(json.dumps(pairs[:1]), encoding="utf-8")
    out = tmp_path / "all-too-long"
    assert jlens.main(["--pairs", str(path), "--model", "nope-1b", "--out", str(out)]) == 1
    assert not (out / "jlens_probe.json").exists()
