"""The only secret-bearing step. No client logs, error bodies or credentials in outputs."""

from __future__ import annotations

import json
import os
import platform
import re
from importlib.metadata import version
from pathlib import Path
from typing import Any

from . import DATA, REQUEST, Row, digest, place, read
from .generate import ordinary, screen
from .replies import advice
from .request import runtime, validate
from .sweep import run as copy_run
from .written import run as written_run


def failure_class(error: BaseException) -> str:
    """Closed list. Never copy arbitrary exception attributes, diagnostics or response bodies."""
    for name in (
        "RuntimeError", "RemoteException", "RemoteError", "ValueError", "TypeError", "AttributeError",
        "KeyError", "IndexError", "KeyboardInterrupt", "ConnectionError", "TimeoutError", "AssertionError",
        "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError", "SSLError", "SSLEOFError",
        "HTTPStatusError", "ReadError", "WriteError", "ReadTimeout", "WriteTimeout", "ConnectTimeout",
        "ConnectError", "RemoteProtocolError", "WebSocketException", "WebSocketBadStatusException",
        "WebSocketTimeoutException", "WebSocketConnectionClosedException", "WebSocketProtocolException",
        "WebSocketPayloadException", "WebSocketProxyException", "WebSocketAddressException",
        "gaierror", "OSError", "BlockingIOError", "ProtocolError", "IncompleteRead", "EOFError",
    ):
        if type(error).__name__ == name:
            return name
    return "other"


def reason(error: BaseException) -> str:
    """Categorical failures only. Never copy exception details to logs or the artifact."""
    message = (type(error).__name__ + " " + str(error)).lower()
    for label, phrases in (
        ("trusted_access_required", ("trusted access", "trusted user", "trusted tier", "requires trust")),
        ("sandbox_refusal", ("untrusted", "not allowed", "not permitted", "sandbox", "disallowed", "forbidden opcode")),
        ("authentication", ("401", "invalid api key", "unauthorized", "unauthenticated", "authentication")),
        ("permission", ("403", "forbidden", "permission denied")),
        ("quota", ("quota", "limit exceeded", "429", "rate limit")),
        ("unavailable", ("503", "502", "not deployed", "not hosted", "not running", "no deployment", "unavailable")),
        ("python_version", ("python version", "python-version")),
        ("tokenization", ("token roundtrip", "prompt ids")),
        ("generation_length", ("unexpected output length",)),
        ("generation_argmax", ("first token differs from raw argmax",)),
        ("max_batch", ("batch size", "batch_size", "batch limit")),
        ("max_tokens", ("too many tokens", "token limit")),
        ("keyword", ("unexpected keyword", "not used by the model")),
        ("cuda", ("cuda error",)),
        ("refused_operation", ("unsupported operation", "not supported")),
        ("version", ("version", "incompatible", "mismatch")),
        ("missing_dependency", ("importerror", "modulenotfound", "requires the", "requires you to install")),
        ("out_of_memory", ("out of memory", "outofmemory")),
        ("timeout", ("timeout", "timed out", "keyboardinterrupt")),
        ("network", ("connection", "socket", "connecterror", "network")),
        ("serialization", ("pickle", "serialization", "deserializ")),
        ("meta_load", ("meta tensor", "from_pretrained", "cannot load", "can't load")),
        ("attribute", ("attributeerror", "has no attribute")),
        ("index", ("indexerror", "out of bounds", "out of range")),
        ("shape", ("size of tensor", "expected shape", "dimension", "invalid shape")),
        ("remote", ("remoteerror", "remote exception")),
        ("value", ("valueerror",)),
        ("type", ("typeerror",)),
    ):
        if any(p in message for p in phrases):
            return label
    return "other"


def delta(first: Any, second: Any) -> Row:
    a, b = first.float(), second.float()
    if a.ndim != 1 or a.shape != b.shape or not (a.isfinite().all() and b.isfinite().all()):
        raise ValueError("Bad logit vector")
    diff = (a.softmax(-1) - b.softmax(-1)).abs()
    return {"max_abs_logit": (a - b).abs().max().item(), "max_abs_p": diff.max().item(),
            "total_variation": diff.sum().item() / 2, "top_changed": a.argmax().item() != b.argmax().item()}


def measure(model: Any, text: str) -> tuple[list[Any], Any]:
    """All 48 last-position active blocks. Keep vectors only in memory."""
    import nnsight

    layers = model.model.language_model.layers
    with model.trace(text, remote=True) as tracer:
        states = nnsight.save([])
        for i in range(6):
            states.append(layers[i].output[0, -1].clone())
        for _ in tracer.iter[:3]:
            for i in range(6, 18):
                states.append(layers[i].output[0, -1].clone())
        for i in range(18, 24):
            states.append(layers[i].output[0, -1].clone())
        scores = model.output.logits[0, -1].save()
    if len(states) != 48:
        raise ValueError("Unexpected visit count")
    return states, scores


def copy_active(model: Any, text: str, donor: Any) -> Any:
    """Basic state substitution at physical layer 15 on pass 2 (visit 27)."""
    layer = model.model.language_model.layers[15]
    with model.trace(text, remote=True) as tracer:
        for _ in tracer.iter[1]:
            target = layer.output
            target[0, -1] = donor.to(target)
        copied = model.output.logits[0, -1].save()
    return copied


def probe(model: Any, prompts: list[str], out: Row, save: Any) -> None:
    out["phase"] = "trace"
    save()
    states, scores = measure(model, prompts[0])
    out.update(visits=[dict(visit=i, phase=place(i)[0], layer=place(i)[1], dtype=str(t.dtype),
                            width=t.numel(), norm=t.float().norm().item()) for i, t in enumerate(states)],
               logits_dtype=str(scores.dtype), top_id=scores.argmax().item(), phase="repeat")
    save()
    repeat_states, repeat = measure(model, prompts[0])
    out.update(repeat=delta(scores, repeat), phase="self", patch_visit=27,
               repeat_state_max_abs=[(s.float() - r.float()).abs().max().item()
                                     for s, r in zip(states, repeat_states, strict=True)])
    save()
    self_copy = copy_active(model, prompts[0], states[27])
    out["self"] = delta(scores, self_copy)
    if out["self"]["max_abs_logit"] != 0:
        out["outcome"] = "self_changed"
        save()
        return
    out["phase"] = "donor"
    save()
    donor, other = measure(model, prompts[1])
    out.update(donor_top_id=other.argmax().item(), phase="cross")
    save()
    cross = copy_active(model, prompts[0], donor[27])
    out.update(cross=delta(scores, cross), cross_top_id=cross.argmax().item(), phase="complete", outcome="complete")
    save()


def load_model(config: Row, out: Row) -> Any:
    import nnsight
    from huggingface_hub import HfApi
    from nnsight import TransformersModel

    # NDIF dispatches by the deployment's published routing key. Record separately
    # the exact Hub revision resolved for the client's metadata and tokenizer.
    deployments = nnsight.status(raw=True).get("deployments", {})
    entries = [d for d in deployments.values() if str(d.get("repo_id")).casefold() == config["model"].casefold()]
    revs = {d.get("revision") for d in entries}
    published = next(iter(revs)) if len(revs) == 1 else None
    revision = published if isinstance(published, str) and re.fullmatch("[0-9a-f]{40}", published) else None
    out.update(model=config["model"], server_revision=revision, listed_deployments=len(entries))
    try:
        info = nnsight.ndif.get_remote_env()["packages"]
        out["server_packages"] = {k: (info.get(k) if re.fullmatch(r"[a-zA-Z0-9.+_-]{1,40}", str(info.get(k))) else None)
                                  for k in ("nnsight", "torch", "transformers")}
    except Exception:
        out["server_packages"] = None
    kwargs = {"revision": revision} if revision else {}
    # Repo IDs on the service are canonicalized, sometimes with mixed case.
    info = HfApi().model_info(config["model"], **kwargs)
    if info.sha != config["hub_revision"]:
        raise ValueError("Hub version mismatch")
    out.update(hub_revision=info.sha, deployment_branch="main" if entries and not published else None)
    model = TransformersModel(config["model"], task="image-text-to-text", **kwargs)
    sha = getattr(model.config, "_commit_hash", None)
    out["client_revision"] = sha if isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha) else None
    if sha and sha != config["hub_revision"]:
        raise ValueError("Revision mismatch")
    return model


def checkpoint(out: Row, key: str) -> bytes:
    """Compact large matched grids. Reject a credential even if JSON would escape it."""
    payload = json.dumps(out, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if key and (key.encode() in payload or json.dumps(key, ensure_ascii=False)[1:-1].encode() in payload):
        raise ValueError("Unsafe checkpoint")
    return payload


def main() -> int:
    runtime()
    request = read(REQUEST)
    op, _ = validate(request, read(DATA / "runs.json"))
    if op not in ("probe", "ordinary", "screen", "advice", "copy", "written"):
        raise ValueError("No NDIF operation")
    key = os.environ.pop("NDIF_API_KEY", "").strip()
    presence = "present" if key else "absent"
    print(presence, flush=True)
    # Silence even native-library diagnostics and Python's uncaught exception handler.
    with open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    path = Path(os.environ["RUNNER_TEMP"]) / "loop-measurements.json"
    out: Row = dict(status="exploratory", run=int(os.environ["GITHUB_RUN_ID"]), commit=os.environ["GITHUB_SHA"],
                    request_sha256=digest(REQUEST), operation=op, access=presence, phase="start", outcome="incomplete",
                    python=platform.python_version(), client={k: version(k) for k in ("torch", "nnsight", "transformers")})

    def save() -> None:
        payload = checkpoint(out, key)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(payload)
        tmp.replace(path)

    if not key:
        out.update(phase="presence", outcome="absent")
        save()
        return 0
    try:
        out["phase"] = "import"
        save()
        import nnsight

        nnsight.CONFIG.APP.REMOTE_LOGGING = False
        nnsight.CONFIG.APP.DEBUG = False
        if nnsight.CONFIG.API.HOST != "https://api.ndif.us":
            raise ValueError("Unexpected NDIF destination")
        # Never call set_default_api_key (it would write a persistent config file).
        nnsight.CONFIG.API.APIKEY = key
        out["phase"] = "metadata"
        save()
        config = read(DATA / "protocol.json")
        model = load_model(config, out)
        if op == "probe":
            probe(model, config["probe"], out, save)
        elif op == "ordinary":
            ordinary(model, out, save)
        elif op == "screen":
            screen(model, out, save)
        elif op == "advice":
            advice(model, out, save)
        elif op == "copy":
            copy_run(model, out, save)
        elif op == "written":
            written_run(model, out, save)
        else:
            raise ValueError("Unexpected operation")
    except (Exception, KeyboardInterrupt) as error:
        out["outcome"] = reason(error)
        out["exception"] = failure_class(error)
        save()
        return 1
    return int(out["outcome"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
