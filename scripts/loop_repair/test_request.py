"""Offline checks of the exploratory request, least privilege, and probe accounting."""

from __future__ import annotations

import re

import pytest
import yaml

from . import DATA, REF, REPO, WORKFLOW, encode, place, read
from .remote import reason
from .request import make, runtime, validate


def test_workflow() -> None:
    text = WORKFLOW.read_text()
    doc = yaml.safe_load(text)
    assert doc[True] == {"push": {"branches": [REF.removeprefix("refs/heads/")],
                                  "paths": ["data/exploratory/loop_repair/run_request.json"]}}
    assert doc["permissions"] == {"contents": "read"}
    assert doc["jobs"]["ndif"]["concurrency"] == {"group": "ndif-inkling", "cancel-in-progress": False}
    assert text.count("secrets.") == text.count("secrets.NDIF_API_KEY") == 1
    for name, job in doc["jobs"].items():
        assert job["runs-on"] == "ubuntu-24.04"
        assert "secrets." not in str(job.get("env"))
        for expected in ("!github.event.created", "!github.event.deleted", "github.run_attempt == 1",
                         "github.event.repository.visibility == 'public'", REPO, REF):
            assert expected in job["if"]
        for step in job["steps"]:
            if "uses" in step:
                assert re.search("@[a-f0-9]{40}$", step["uses"])
                if "checkout" in step["uses"]:
                    assert step["with"]["persist-credentials"] is False
                if "upload-artifact" in step["uses"]:
                    assert step["with"]["path"].endswith("/loop-measurements.json")
            if "secrets." in str(step):
                assert name == "ndif" and step["name"] == "NDIF" and "scripts.loop_repair.remote" in step["run"]
                assert "env" not in step["run"] and "set -x" not in step["run"]
    lock = WORKFLOW.parents[2] / "scripts/loop_repair/client.lock"
    for line in lock.read_text().splitlines():
        if line and not line.startswith("#"):
            assert re.fullmatch(r"\S+(==[^ ]+| @ https://download.pytorch.org/whl/cpu/\S+) --hash=sha256:[0-9a-f]{64}", line)


def test_runtime_guard(monkeypatch, tmp_path) -> None:
    path = tmp_path / "event.json"
    for k, v in dict(GITHUB_ACTIONS="true", GITHUB_REPOSITORY=REPO, GITHUB_REF=REF, GITHUB_EVENT_NAME="push",
                     GITHUB_RUN_ATTEMPT="1", GITHUB_EVENT_PATH=str(path), GITHUB_SHA="a" * 40).items():
        monkeypatch.setenv(k, v)
    event = dict(created=False, deleted=False, ref=REF, after="a" * 40,
                 repository=dict(visibility="public", full_name=REPO))
    path.write_bytes(encode(event))
    runtime()
    for edit in ({"created": True}, {"deleted": True}, {"ref": "main"}, {"after": "b" * 40},
                 {"repository": dict(visibility="private", full_name=REPO)}):
        path.write_bytes(encode(event | edit))
        with pytest.raises(ValueError):
            runtime()
    path.write_bytes(encode(event))
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request_target")
    with pytest.raises(ValueError):
        runtime()


@pytest.fixture
def empty_ledger(monkeypatch):
    """The audit can run even after there is too little budget to reserve a new job."""
    from . import request

    ledger = dict(status="exploratory", runs=[])
    monkeypatch.setattr(request, "read", lambda path: ledger if path == DATA / "runs.json" else read(path))
    return ledger


def test_reservations(empty_ledger) -> None:
    request = make("probe", 12, "synthetic-test")
    ledger = empty_ledger
    assert validate(request, ledger) == ("probe", 12)
    for edit in ({"minutes": True}, {"minutes": 13}, {"minutes": 0}, {"url": "anything"}, {"operation": "other"},
                 {"nonce": "a\nx"}, {"pins": {}}, {"accounted": "other"}):
        with pytest.raises((ValueError, KeyError)):
            validate(request | edit, ledger)
    for charge in (1386, -1, True):
        with pytest.raises(ValueError):
            validate(request, dict(status="exploratory", runs=[dict(id=10, nonce="a", minutes=charge)]))


def test_visits_and_controls() -> None:
    assert [place(i)[1] for i in range(48)] == [*range(6), *list(range(6, 18)) * 3, *range(18, 24)]
    assert place(27) == ("pass2", 15)
    for v in (-1, 48, False, 2.5):
        with pytest.raises(ValueError):
            place(v)
    assert len(read(DATA / "facts.json")["prompts"]) >= 12
    safe = read(DATA / "harmless.json")["messages"]
    assert len(set(safe)) == len(safe) >= 20


def test_error_categories_disclose_no_messages() -> None:
    for message, label in [("Requires trusted access", "trusted_access_required"),
                           ("Untrusted request", "sandbox_refusal"), ("401 Unauthorized", "authentication"),
                           ("quota", "quota"), ("", "other")]:
        assert reason(Exception(message + " sensitive-string")) == label


def test_connection_type_only_from_closed_list() -> None:
    from .remote import failure_class

    assert failure_class(ConnectionResetError("untrusted text")) == "ConnectionResetError"
    assert failure_class(type("ReadTimeout", (Exception,), {})("untrusted text")) == "ReadTimeout"
    assert failure_class(type("identifying-text", (Exception,), {})()) == "other"
    assert failure_class(Exception("RemoteError")) == "other"


def test_refused_readout_cannot_be_requested() -> None:
    from .request import LIMITS

    assert "depth" not in LIMITS
    assert '"depth"' not in WORKFLOW.read_text()
    with pytest.raises(KeyError):
        make("depth", 10, "synthetic-test")


def test_parking_dispatches_neither_model_step(empty_ledger) -> None:
    row = make("park", 4, "synthetic-guard-test")
    assert "work.json" not in row["pins"]
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    assert set(jobs) == {"check", "ndif", "lens"}
    assert "park" not in jobs["ndif"]["if"] and "contains(fromJSON(" in jobs["ndif"]["if"]
    assert "needs.check.outputs.operation == 'lens'" in jobs["lens"]["if"]


def test_client_rejects_park_before_access(monkeypatch) -> None:
    from . import remote

    monkeypatch.setattr(remote, "runtime", lambda: None)
    monkeypatch.setattr(remote, "validate", lambda r, ledger: ("park", 4))
    with pytest.raises(ValueError, match="No NDIF operation"):
        remote.main()


def test_large_checkpoint_never_accepts_a_literal_or_escaped_credential() -> None:
    import json

    from .remote import checkpoint

    dummy = 'this "string" is deliberately fake'
    for bad in ({"field": [dummy]}, {dummy: 1}):
        with pytest.raises(ValueError, match="^Unsafe checkpoint$"):
            checkpoint(bad, dummy)
    expected = {"rows": {"1": ["two", 0.5]}}
    blob = checkpoint(expected, dummy)
    assert b"\n" not in blob and json.loads(blob) == expected


def test_only_bare_socket_timeout_can_repeat_an_unanswered_part(monkeypatch) -> None:
    from unittest.mock import Mock

    from .work import transmission

    monkeypatch.setenv("STOP_AT", "500")
    monkeypatch.setattr("time.time", lambda: 100)
    pause = Mock()
    monkeypatch.setattr("time.sleep", pause)
    output: dict = {"rows": {"done": {}}}
    save = Mock()
    request = Mock(side_effect=[TimeoutError("timed out"), "ok"])
    assert transmission(output, save, "q", request, [1], k=1) == "ok"
    assert output["transport_timeouts"] == ["q"] and request.call_count == 2
    save.assert_called_once()
    pause.assert_called_once_with(15)
    for part, error in [("x", TimeoutError("trusted access required")), ("x", PermissionError("timed out")),
                        ("y", TimeoutError("sandbox timeout")), ("z", TimeoutError("rate limit")),
                        ("done", TimeoutError("timed out")), ("q", TimeoutError("timed out"))]:
        fn = Mock(side_effect=error)
        with pytest.raises(type(error)):
            transmission(output, save, part, fn)
        assert fn.call_count == 1
    monkeypatch.setenv("STOP_AT", "300")
    fn = Mock(side_effect=TimeoutError("timed out"))
    with pytest.raises(TimeoutError):
        transmission(output, save, "p", fn)
    assert fn.call_count == 1


def test_remote_timeout_is_bounded_to_an_unanswered_part(monkeypatch) -> None:
    from unittest.mock import Mock

    from .work import remote_timeout, transmission

    class RemoteError(Exception):
        __module__ = "nnsight.intervention.backends.remote"

    monkeypatch.setenv("STOP_AT", "500")
    monkeypatch.setattr("time.time", lambda: 100)
    monkeypatch.setattr("time.sleep", Mock())
    for label in ("trusted", "sandbox", "caller denied", "access", "quota", "limit", "runtime exceeded",
                  "400 invalid", "401", "403", "429", "permission", "not permitted", "refused",
                  "maximum duration", "runtime", "execution time", "prohibited operation"):
        assert not remote_timeout(RemoteError("timeout " + label))
    assert not remote_timeout(RuntimeError("timeout"))
    fn = Mock(side_effect=[RemoteError("request timed out"), "ok"])
    record = dict(rows={}, operation="copy")
    assert transmission(record, Mock(), "x", fn) == "ok"
    assert record["read_timeouts"] == ["x"]
    for op in ("copy", "advice", "written"):
        fail = Mock(side_effect=RemoteError("timeout"))
        with pytest.raises(RemoteError):
            transmission(dict(record, operation=op), Mock(), "x" if op == "copy" else "y", fail)
        assert fail.call_count == 1


def test_socket_loss_is_not_a_service_response_and_counts_against_the_same_cap(monkeypatch) -> None:
    from unittest.mock import Mock

    from .work import transmission

    class WebSocketConnectionClosedException(Exception):
        __module__ = "websocket._exceptions"

    monkeypatch.setenv("STOP_AT", "500")
    monkeypatch.setattr("time.time", lambda: 100)
    pause = Mock()
    monkeypatch.setattr("time.sleep", pause)
    message = "Connection to remote host was lost."
    error = WebSocketConnectionClosedException(message)
    fn = Mock(side_effect=[error, "saved"])
    state = dict(rows={}, operation="copy", read_timeouts=list("123456789"))
    assert transmission(state, Mock(), "x", fn) == "saved"
    assert state["disconnections"] == ["x"]
    pause.assert_called_once_with(30)
    for detail, record in [(error, state), (error, dict(rows={}, operation="advice")),
                           (error, dict(rows={}, operation="copy", transport_timeouts=["k"])),
                           (RuntimeError(message), dict(rows={}, operation="copy")),
                           (WebSocketConnectionClosedException(message+" Access denied"), dict(rows={}, operation="copy"))]:
        send = Mock(side_effect=detail)
        with pytest.raises(type(detail)):
            transmission(record, Mock(), "k", send)
        assert send.call_count == 1


@pytest.mark.parametrize("operation", ["advice", "written"])
def test_long_serial_requests_require_time_measured_in_minutes_and_a_shared_cap(monkeypatch, operation: str) -> None:
    from unittest.mock import Mock

    from .work import transmission

    class RemoteError(Exception):
        __module__ = "nnsight.intervention.backends.remote"

    monkeypatch.setenv("STOP_AT", "900")
    monkeypatch.setattr("time.time", lambda: 100)
    pause = Mock()
    monkeypatch.setattr("time.sleep", pause)
    state = dict(rows={"done": {}}, operation=operation)
    unresolved = RemoteError("request timed out")
    reset = ConnectionResetError(104, "Connection reset by peer")
    for error, overrides, key in ((RemoteError("sandbox timeout"), {}, "a"), (unresolved, {}, "done"),
                                  (unresolved, dict(maximum_in_flight=2), "a"), (reset, dict(overlap=True), "a"),
                                  (reset, dict(operation="screen"), "a"), (RemoteError("access denied"), {}, "a")):
        request = Mock(side_effect=error)
        with pytest.raises(type(error)):
            transmission(state | overrides, Mock(), key, request)
        assert request.call_count == 1
    for key, error in (("one", unresolved), ("two", reset)):
        send = Mock(side_effect=[error, "ok"])
        assert transmission(state, Mock(), key, send) == "ok"
        pause.assert_called_with(30)
        assert send.call_count == 2
    assert state["read_timeouts"] == ["one"] and state["disconnections"] == ["two"]
    for error in (unresolved, reset, TimeoutError("timed out")):
        request = Mock(side_effect=error)
        with pytest.raises(type(error)):
            transmission(state, Mock(), "third", request)
        assert request.call_count == 1


def test_literal_transport_interruptions_only() -> None:
    from .work import disconnected

    class WebSocketProtocolException(Exception):
        __module__ = "websocket._exceptions"

    assert disconnected(WebSocketProtocolException("Length not received"))
    assert disconnected(ConnectionResetError(104, "Connection reset by peer"))
    assert disconnected(OSError(101, "Network is unreachable"))
    for exc in (WebSocketProtocolException("Invalid close frame."), Exception("Length not received"),
                WebSocketProtocolException("Length not received. Permission denied"),
                ConnectionResetError(104, "Denied"), OSError(101, "Network is unreachable. Check access.")):
        assert not disconnected(exc)
