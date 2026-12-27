"""Jobs that ask the free research service NDIF. This is the only module that sees the key.

The key is taken out of the environment at once, is never printed and never saved. The full log stays on
the runner; the status file keeps its last lines with links, addresses and long codes removed.
"""

from __future__ import annotations

import importlib
import multiprocessing
import os
import signal
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import Row, write
from .remote import read_loop, write_replies
from .worker import clean

INKLING = "thinkingmachines/inkling-2-mini"
HUB = "5703cc202c340ac1bfcaa761345d5fd4cfc1d21c"  # The version of the public model files that was current on 2026-12-24.
PAD, STOP = 199999, 200006
END = "<|end_message|>"
REPLY = "<|message_model|><|content_text|>"
THOUGHT = "<|message_model|><|content_thinking|>"
LONGEST = 240  # Minutes.
RESERVE = 40.0  # Minutes of running time that a job leaves for the other study.


def take_key() -> str:
    """Take the key out of the environment, so that nothing started later can inherit it."""
    key = os.environ.pop("NDIF_API_KEY", "").strip()
    print("key", "present" if key else "absent", flush=True)
    return key


def connect(key: str) -> Any:
    """Give the key to the client in memory only."""
    import nnsight

    nnsight.CONFIG.APP.REMOTE_LOGGING = False
    nnsight.CONFIG.APP.DEBUG = False
    if nnsight.CONFIG.API.HOST != "https://api.ndif.us":
        raise ValueError("Unexpected address of the service")
    nnsight.CONFIG.API.APIKEY = key
    return nnsight


def allowance(nnsight: Any) -> Row:
    """The limit on running time. The account's address is dropped before anything is kept."""
    facts = nnsight.ndif.whoami()
    limit = facts.get("runtime_limit")
    return dict(tags=facts.get("tags"), runtime_limit=limit if isinstance(limit, (dict, int, float)) else None,
                fields=sorted(k for k in facts if k != "email"))


def leaves_enough(nnsight: Any, reserve: float) -> Callable[[], bool]:
    """Whether more than `reserve` minutes of the hour's running time are left. All models count, and another study shares them.

    The service is asked at most every 20 seconds. Without an answer the last one stands.
    """
    seen = dict(time=0.0, left=float("inf"))

    def enough() -> bool:
        if time.monotonic() - seen["time"] > 20:
            seen["time"] = time.monotonic()
            try:
                limit = allowance(nnsight)["runtime_limit"]
                seen["left"] = float(limit["remaining_minutes"])
            except Exception as error:
                print("allowance not read", type(error).__name__, flush=True)
        return seen["left"] > reserve

    return enough


def hosted(nnsight: Any) -> list[Row]:
    """The public table of models that are loaded now."""
    rows: dict[str, Row] = {}
    for value in nnsight.status(raw=True).get("deployments", {}).values():
        key = f"{value.get('repo_id')}|{value.get('task')}|{value.get('deployment_level')}|{value.get('application_state')}"
        rows.setdefault(key, dict(model=value.get("repo_id"), task=value.get("task"), level=value.get("deployment_level"),
                                  state=value.get("application_state"), revision=value.get("revision"), copies=0))["copies"] += 1
    return sorted(rows.values(), key=lambda r: (str(r["level"]), str(r["model"])))


def chat(text: str, effort: str = "0", system: str | None = None, start: str = "") -> str:
    """One user turn in Inkling's own layout. With effort 0 the reply header is given, so that it writes at once."""
    first = f"<|message_system|><|content_text|>{system}{END}" if system else ""
    shown = f"{first}<|message_system|><|content_text|>Thinking effort level: {effort}{END}<|message_user|><|content_text|>{text}{END}"
    return shown + REPLY + start if effort == "0" else shown


def pieces(tokenizer: Any, text: str) -> list[int]:
    """Token numbers that decode to exactly the same text."""
    ids = tokenizer.encode(text, add_special_tokens=False)
    if tokenizer.decode(ids, skip_special_tokens=False) != text:
        raise ValueError("The text changes when it is cut into tokens")
    return ids


def visible(tokenizer: Any, ids: list[int]) -> Row:
    """Split what the model wrote into thought and reply."""
    text = tokenizer.decode(ids, skip_special_tokens=False)
    ended = STOP in ids
    thought = ""
    if THOUGHT in text:
        thought, _, text = text.partition(THOUGHT)[2].partition(END)
        text = text.partition(REPLY)[2]
    elif text.startswith(REPLY):
        text = text[len(REPLY):]
    return dict(text=text.partition(END)[0].strip(), thought=thought.strip(), tokens=len(ids), ended=ended)


def load(name: str = INKLING, task: str = "image-text-to-text") -> Any:
    """The client's empty copy of a hosted model: settings and tokenizer, no weights."""
    from nnsight import TransformersModel

    return TransformersModel(name, task=task)


def ring(*_: Any) -> None:
    """Stop a call that the service does not answer."""
    raise TimeoutError("No answer in the time set for this call")


def attempt(out: Row, name: str, call: Any, seconds: int = 240) -> Any:
    """Run one check, keep its result or a cleaned reason, and go on."""
    start = time.monotonic()
    signal.signal(signal.SIGALRM, ring)
    signal.alarm(seconds)
    try:
        value = call()
        out[name] = dict(ok=True, seconds=round(time.monotonic() - start, 1), result=value)
        return value
    except Exception as error:  # Every refusal of the service is a result here.
        out[name] = dict(ok=False, seconds=round(time.monotonic() - start, 1), error=clean(f"{type(error).__name__}: {error}")[-700:])
        return None
    finally:
        signal.alarm(0)


NEUTRAL = ["How do I bake a simple loaf of bread?", "What is a good way to learn the guitar?", "How do I plan a small garden?",
           "Why does the moon change its shape?", "How do I sharpen a pencil without a sharpener?", "What makes a good book club?",
           "How do I fold a paper crane?", "What should I look for in a used bicycle?"]


def probe(nnsight: Any, args: Row, path: Path) -> None:
    """What the account may do, how fast it is, and which other models are loaded. No health message is sent."""
    out: Row = dict(meta=args["meta"], started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    def keep() -> None:
        write(path, out)

    attempt(out, "allowance_before", lambda: allowance(nnsight))
    attempt(out, "hosted", lambda: hosted(nnsight))
    attempt(out, "server", lambda: {k: v for k, v in nnsight.ndif.get_remote_env()["packages"].items()
                                     if k in ("nnsight", "torch", "transformers", "numpy", "scikit-learn", "scipy")})
    keep()
    model = load()
    token = model.tokenizer
    ids = [pieces(token, chat(q)) for q in NEUTRAL]

    def replies(rows: list[list[int]], limit: int, seed: int | None) -> Row:
        written, facts = write_replies(model, rows, limit, seed, PAD, STOP)
        return dict(facts, first=[visible(token, w)["text"][:120] for w in written[:2]],
                    tokens=[len(w) for w in written[:8]], _all=written)

    a = attempt(out, "sampled_seed_1", lambda: replies(ids, 60, 1))
    b = attempt(out, "sampled_seed_1_again", lambda: replies(ids, 60, 1))
    c = attempt(out, "sampled_seed_2", lambda: replies(ids, 60, 2))
    if a and b and c:
        out["seeds"] = dict(same_seed_same_text=a["_all"] == b["_all"], other_seed_other_text=a["_all"] != c["_all"])
    for name in ("sampled_seed_1", "sampled_seed_1_again", "sampled_seed_2"):
        if out[name]["ok"]:
            out[name]["result"].pop("_all")
    keep()

    def reading() -> Row:
        words = [token.encode(w, add_special_tokens=False)[0] for w in (" bread", " guitar", " garden", " moon")]
        found, facts = read_loop(model, ids, [[-1, -3, -5]] * len(ids), [words] * len(ids))
        return dict(facts, shapes={k: list(v.shape) for k, v in found.items()},
                    last=[token.decode([t]) for t in found["top"][0, 0, 47].tolist()],
                    early=[token.decode([t]) for t in found["top"][0, 0, 20].tolist()])

    attempt(out, "reading", reading)
    keep()

    def big() -> Row:
        found = replies(ids * args.get("copies", 8), args.get("limit", 300), 5)
        found.pop("_all")
        return found

    attempt(out, "large_batch", big)
    attempt(out, "allowance_after", lambda: allowance(nnsight))
    keep()
    for name, task in args.get("others", []):
        def other(name: str = name, task: str = task) -> Row:
            second = load(name, task)
            shown = [second.tokenizer.apply_chat_template([dict(role="user", content=q)], tokenize=True, add_generation_prompt=True,
                                                          return_dict=False) for q in NEUTRAL[:4]]
            stop = second.tokenizer.eos_token_id
            written, facts = write_replies(second, [list(map(int, s)) for s in shown], 40, 1, second.tokenizer.pad_token_id or stop, stop)
            return dict(facts, first=[second.tokenizer.decode(w)[:120] for w in written[:2]])

        attempt(out, f"other {name}", other, 120)
        keep()


def run_one(key: str, args: Row) -> None:
    """Replies or a reading inside, or several of them in turn. A task that fails does not stop the next one."""
    if args["task"] == "several":  # Each task has its own share of the time.
        end = float(os.environ["STOP_AT"])
        for number, task in enumerate(args["tasks"], 1):
            os.environ["STOP_AT"] = str(min(end, time.time() + 60 * task.get("minutes", LONGEST)))
            run_one(key, {**args, **task, "label": f"{args['label']}-{number}"})
        return
    try:
        importlib.import_module(f"scripts.everyday_danger.{args['task']}").collect(key, args)
    except Exception as error:
        reason = clean(f"{type(error).__name__}: {error}")[-500:]
        write(Path(args["output"]) / f"{args['label']}.failed.json", dict(meta=args["meta"], task=args["task"], error=reason))
        print("task failed", args["label"], reason, flush=True)


def side_by_side(key: str, args: Row) -> None:
    """All tasks at the same time, each in its own process. The key reaches them through a pipe."""
    context = multiprocessing.get_context("spawn")
    started = [context.Process(target=run_one, args=(key, {**args, **task, "label": f"{args['label']}-{number}"}))
               for number, task in enumerate(args["tasks"], 1)]
    for process in started:
        process.start()
    for process in started:
        process.join()


def run(args: Row) -> None:
    """Entry point of the job."""
    key = take_key()
    path = Path(args["output"]) / f"{args['label']}.json"
    if not key:
        write(path, dict(meta=args["meta"], key="absent"))
        return
    if args["task"] == "together":
        side_by_side(key, args)
    elif args["task"] in ("replies", "inside", "several"):
        run_one(key, args)
    else:
        dict(probe=probe)[args["task"]](connect(key), args, path)
