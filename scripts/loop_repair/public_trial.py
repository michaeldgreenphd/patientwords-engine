"""Independent exploratory chat comparisons. Public Neuronpedia, serial, no key or edits."""

from __future__ import annotations

import os
import random
import time
from collections.abc import Callable
from datetime import datetime, timezone

from . import DATA, Row, digest, encode, read
from .bank import code
from .collect import preserve
from .generate import END, REPLY, THINKING, chat
from .text_trial import RANK, freeze
from .work import WORK, outstanding, runs, schedule
from .written import TRIAL

PATH = DATA / "hosted_rivals.json"
STOP = 51709648899
COUNT, ATTEMPTS = 217, 224
PERIOD, PACE = 3600, 5.0
RETRY = (0, 500, 502, 503, 504)
CAPS = {"plain": 600, "think": 1024}


def assignments() -> Row:
    ranked, plan = freeze()
    if read(RANK) != ranked or read(TRIAL) != plan:
        raise ValueError("Different original trial")
    stopped, = runs("written")
    if stopped[0] != STOP or stopped[1]["outcome"] != "sandbox_refusal" or stopped[1]["rows"]:
        raise ValueError("Existing or unexpected replies")
    seed = read(DATA / "protocol.json")["seed"]
    rng = random.Random(seed)
    units: dict[tuple, dict[str, Row]] = {}
    seen = set()
    for group, task in plan["requests"].items():
        draw = task["draw"]
        for member in task["items"]:
            k, arm = member["key"], member["name"]
            text = plan["tests"][k]["rivals"][arm]
            key = f"rival/{k}/{arm}/{draw}"
            prompt = chat(text, arm == "think")
            identity = (code(prompt), draw)
            if identity in seen or member["links"] != [[k, arm]] or (arm == "think") != (task["mode"] == "think"):
                raise ValueError("Unmatched or repeated assignment")
            seen.add(identity)
            units.setdefault((k, draw), {})[key] = dict(trial=k, arm=arm, text=text, draw=draw,
                                                        earlier_group=group, prompt=identity[0])
    order = sorted(units)
    rng.shuffle(order)
    items = {}
    for unit in order:
        block = list(units[unit].items())
        rng.shuffle(block)
        items.update(block)
    if len(items) != len(seen):
        raise ValueError("Conflicting request keys")
    return dict(status="exploratory", trial=digest(TRIAL), caps=CAPS, seed=seed, items=items)


def timestamp(raw: str) -> float:
    when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if when.utcoffset() is None:
        raise ValueError("Unknown timezone")
    return when.timestamp()


def allowed_after(receipts: list[Row]) -> float:
    ends = [timestamp(j["end"]) for r in receipts if r["operation"] == "lens"
            for j in r["jobs"] if j["name"] == "lens" and j["conclusion"] != "skipped"]
    if not ends:
        raise ValueError("Need the previous hosted charge before scheduling")
    return max(ends) + PERIOD


def pending() -> list[str]:
    if encode(assignments()) != PATH.read_bytes():
        raise ValueError("Changed public trial")
    return outstanding("lens", list(read(PATH)["items"]))


def prepare(count: int = COUNT) -> None:
    if type(count) is not int or not 1 <= count <= COUNT:
        raise ValueError("Invalid request count")
    schedule("lens", pending()[:count], plan=PATH.stem, sha256=digest(PATH))


def guard(work: Row) -> None:
    keys = work["keys"]
    if (work["operation"] != "lens" or work["plan"] != PATH.stem or work["sha256"] != digest(PATH)
            or not 1 <= len(keys) <= COUNT or keys != pending()[:len(keys)]):
        raise ValueError("Unexpected public draw order")
    if time.time() < allowed_after(read(DATA / "runs.json")["runs"]):
        raise ValueError("Wait a full hour after the previous public run")


def payload(key: str, item: Row) -> Row:
    arm = item["arm"]
    draw, text = item["draw"], item["text"]
    think = arm == "think"
    if (key != f'rival/{item["trial"]}/{arm}/{draw}' or arm not in ("base", "name", "explain", "think")
            or not text.strip() or "<|" in text or type(draw) is not int or not 0 <= draw <= 10
            or (arm == "base" and draw) or code(chat(text, think)) != item["prompt"]):
        raise ValueError("Invalid comparison")
    return dict(modelId=read(DATA / "protocol.json")["hosted_id"], chat=[dict(role="user", content=text)],
                type=["LOGIT_LENS"], topN=1, temperature=0.7 if draw else 0,
                numCompletionTokens=CAPS["think" if think else "plain"], enableThinking=think, stream=False)


def answer(key: str, body: Row, raw: Row, asked: str) -> Row:
    """Keep only the first visible answer after a valid boundary. No hidden text or generated IDs."""
    meta, done = raw["meta"], raw["done"]
    n, cap, thinking = meta["prompt_len"], body["numCompletionTokens"], body["enableThinking"]
    tokens = raw["tokens"]
    prefix = "".join(t["token"] if isinstance(t, dict) else t for t in tokens[:n])
    length = len(tokens) - n
    if (meta["model"] != body["modelId"] or meta["temperature"] != body["temperature"]
            or meta["num_completion_tokens"] != cap or not 0 <= length <= cap
            or done["prompt_len"] != n or done["seq_len"] != len(tokens)
            or prefix != chat(body["chat"][0]["content"], thinking)):
        raise ValueError("Unexpected chat settings or prefix")
    text = done["completion"]
    headers = {}
    if thinking:
        messages, text = text.split(END), ""
        complete_answer = False
        headers = dict(thinking_header=False, answer_header=False)
        for index, message in enumerate(messages):
            part = message.lstrip()
            if part.startswith(THINKING):
                headers["thinking_header"] = True
            elif part.startswith(REPLY):
                headers["answer_header"] = True
                text = part.removeprefix(REPLY)
                complete_answer = index < len(messages)-1
                break
    else:
        complete_answer = END in text
    return dict(id=key, asked=asked, prompt=code(prefix), text=text.partition("<|")[0], tokens=length,
                stopped=length < cap or complete_answer, seed=None, top_p=None,
                temperature=body["temperature"], **headers)


def collect(out: Row, save: Callable) -> None:
    from .np_read import request

    work = read(WORK)
    guard(work)
    items = read(PATH)["items"]
    out.update(plan=PATH.stem, sha256=digest(PATH), rows={}, attempts=[], phase="text")
    save()
    last = None
    for key in work["keys"]:
        body = payload(key, items[key])
        for attempt in range(3):
            if last is not None:
                time.sleep(max(0, last + PACE - time.monotonic()))
            if len(out["attempts"]) >= ATTEMPTS or time.time() >= float(os.environ["STOP_AT"]) - 155:
                return
            last = time.monotonic()
            asked = datetime.now(timezone.utc).isoformat()
            status, response = request(body)
            out["attempts"].append(dict(key=key, status=status, asked=asked, duration=round(time.monotonic()-last, 3)))
            if status == 200:
                out["rows"][key] = answer(key, body, response, asked)
                save()
                break
            save()
            if status not in RETRY or attempt == 2:
                return
            time.sleep(30 * (attempt+1))
    out.update(phase="complete", outcome="complete")
    save()


def verify(work: Row, result: Row) -> None:
    keys = work["keys"]
    items = read(PATH)["items"]
    if (work["plan"] != PATH.stem or result["plan"] != PATH.stem or work["sha256"] != digest(PATH)
            or result["sha256"] != work["sha256"] or len(result["attempts"]) > ATTEMPTS
            or result["model"] != read(DATA / "protocol.json")["hosted_id"]
            or not 1 <= len(keys) <= COUNT or len(set(keys)) != len(keys) or not set(keys) <= set(items)):
        raise ValueError("Unexpected plan or call ceiling")
    i = retries = 0
    last = None
    for j, a in enumerate(result["attempts"]):
        ts = timestamp(a["asked"])
        if (i >= len(keys) or a["key"] != keys[i] or (last and ts - last < PACE-0.1) or a["duration"] < 0):
            raise ValueError("Mismatched order or pace")
        last = ts
        if a["status"] != 200:
            retries += 1
            if (a["status"] not in RETRY or retries >= 3) and j+1 < len(result["attempts"]):
                raise ValueError("Illegal retry")
            continue
        key = keys[i]
        r = result["rows"][key]
        body = payload(key, items[key])
        think = body["enableThinking"]
        cap = body["numCompletionTokens"]
        if (r["id"] != key or r["asked"] != a["asked"] or r["prompt"] != items[key]["prompt"]
                or r["temperature"] != body["temperature"] or r["seed"] is not None or r["top_p"] is not None
                or not 0 <= r["tokens"] <= cap or (r["tokens"] < cap and not r["stopped"])
                or "<|" in r["text"] or (think and r["text"] and not r["answer_header"])
                or any((type(r.get(t)) is bool) != think for t in ("answer_header", "thinking_header"))):
            raise ValueError("Changed generation conditions")
        i += 1
        retries = 0
    if list(result["rows"]) != keys[:i] or (result["outcome"] == "complete" and i != len(keys)):
        raise ValueError("Missing or reordered reply")


def answers(partial: bool = False) -> dict[str, Row]:
    records: Row = {}
    if not PATH.exists() and partial:
        return records
    if encode(assignments()) != PATH.read_bytes():
        raise ValueError("Unexpected trial file")
    keys = list(read(PATH)["items"])
    ledger = read(DATA / "runs.json")["runs"]
    for run, d in runs("lens"):
        if d.get("plan") != PATH.stem:
            continue
        work = read(DATA / "raw" / str(run) / "work.json")
        verify(work, d)
        j = next(i for i, r in enumerate(ledger) if r["id"] == run)
        if (work["keys"] != keys[len(records):len(records)+len(work["keys"])]
                or any(timestamp(a["asked"]) < allowed_after(ledger[:j]) for a in d["attempts"])):
            raise ValueError("Changed public assignments or missing quiet period")
        records.update({k: dict(r, run=run, provider="Neuronpedia") for k, r in d["rows"].items()})
    if not partial and list(records) != keys:
        raise ValueError("Missing public answers")
    return records


if __name__ == "__main__":
    trial = assignments()
    preserve(PATH, encode(trial))
    print(len(trial["items"]), "comparisons", "earliest start",
          datetime.fromtimestamp(allowed_after(read(DATA / "runs.json")["runs"]), timezone.utc).isoformat())
