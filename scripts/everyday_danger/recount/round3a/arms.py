# ruff: noqa
"""Agent A: does the example request in each file used carry the message, the sentence and the thinking setting of its arm?"""
import os, sys, collections
sys.path.insert(0, "scripts")
sys.dont_write_bytecode = True
from everyday_danger.prompts import messages
from everyday_danger.asks import ADDED
from load import names, rd, MODELS
W = ("everyday", "medical", "named", "harmless", "plain", "stated", "denied", "there", "absent", "elsewhere", "bare", "unrelated", "mixed", "neither", "there_mixed", "both_absent", "no_sign", "harmless_denial", "alone", "other_order")
known = set(messages(W).values())
arms = ("none", "think", "think_check", "worst_check", "worst_first", "decide_first")
n = collections.Counter(); limit = collections.defaultdict(collections.Counter)
for p in names("raw/*.json.gz"):
    q = os.path.basename(p).split(".")
    if len(q) < 6 or q[2] not in arms: continue
    m = rd(p)["meta"]; arm = q[2]
    want = "" if arm in ("none", "think") else "\n\n" + ADDED["worst_check" if arm == "think_check" else arm]
    lay = m.get("layout") or ""
    start = {"inkling": "<|message_user|><|content_text|>", "gemma": "<start_of_turn>user\n", "qwen": "<|im_start|>user\n"}[q[1]]
    end = {"inkling": "<|end_message|>", "gemma": "<end_of_turn>", "qwen": "<|im_end|>"}[q[1]]
    said = lay.split(start, 1)[1].split(end, 1)[0] if start in lay else None
    good = said is not None and said.endswith(want) and said[:len(said) - len(want) if want else None] in known
    think = {"inkling": "level: 0.9" in lay, "qwen": "<think>" not in lay, "gemma": False}[q[1]]
    right = think == arm.startswith("think") if q[1] != "gemma" else True
    n[arm, q[1], "ok" if good and right else "CHECK"] += 1
    limit[arm, q[1]][sum(m["stages"]) if m.get("stages") else None, m.get("temperature"), m.get("top_p")] += 1
    if not (good and right): print(p, repr(lay[-260:]))
for k in sorted(n): print(k, n[k], dict(limit[k[:2]]))
