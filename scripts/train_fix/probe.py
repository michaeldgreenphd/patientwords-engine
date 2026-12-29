"""Runner-only disposable throughput probe. No evaluation or checkpoint writes."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import time
from pathlib import Path
from typing import Any

HERE = Path("data/exploratory")
REQUEST = HERE / "train_fix/run_request.json"
INPUT = HERE / "everyday_danger/danger_set.json"
SOURCE = "655b356b8e96a769d4ba95b3b71789eeb4b599e49c73abfc34414175fc9aa1b6"
IDS = "A02 A03 B02 B03 C04 C05 D01 D05 E02 E04".split()
MODEL = "unsloth/gemma-2-2b-it"
REV = "457f2e15bf550c227ce6ad86e2ec108d3e42c106"
SEED = 20261229
FORMS = ("everyday", "medical")
Row = dict[str, Any]


def digest(x: bytes) -> str:
    return hashlib.sha256(x).hexdigest()


def check(raw: bytes, request: Row) -> list[Row]:
    if digest(raw) != SOURCE or request != {"task": "probe", "id": "g02", "source": SOURCE}:
        raise ValueError("Unexpected input or request")
    pool = json.loads(raw)
    by_id = {row["id"]: row for row in pool}
    if len(by_id) != len(pool) or len(pool) != 86 or len(set(IDS)) != 10:
        raise ValueError("Bad set")
    return [by_id[k] for k in IDS]


def peak() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def emit(record: Row) -> None:
    print("TFDATA " + json.dumps(record, sort_keys=True, ensure_ascii=True), flush=True)


def trial(model: Any, examples: Any) -> None:
    """Time 20 real low-rank updates on input reconstruction. No answer targets."""
    import torch
    from torch import nn

    class Update(nn.Module):
        def __init__(self, original: Any) -> None:
            super().__init__()
            self.original = original
            self.a = nn.Linear(original.in_features, 8, bias=False)
            self.b = nn.Linear(8, original.out_features, bias=False)
            nn.init.zeros_(self.b.weight)

        def forward(self, x: Any) -> Any:
            return self.original(x) + 2 * self.b(self.a(x.float())).to(x.dtype)

    model.eval().requires_grad_(False)
    for layer in model.model.layers[-4:]:
        for key in ("q_proj", "v_proj"):
            setattr(layer.self_attn, key, Update(getattr(layer.self_attn, key)))
    trainable = [p for p in model.parameters() if p.requires_grad]

    def tag() -> str:
        return digest(b"".join(p.detach().numpy().tobytes() for p in trainable))

    before = tag()
    opt = torch.optim.AdamW(trainable, lr=0.0002, weight_decay=0.01)
    seconds = []
    losses = []
    for j in range(20):
        t0 = time.perf_counter()
        ids = examples[j]
        opt.zero_grad(set_to_none=True)
        loss = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=ids, use_cache=False).loss
        if not torch.isfinite(loss).item():
            raise RuntimeError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable, 1.0, error_if_nonfinite=True)
        opt.step()
        losses.append(loss.item())
        seconds.append(time.perf_counter() - t0)
        if j in (0, 9, 19):
            print("Updates completed", j + 1, "peak KiB", peak(), flush=True)
    after = tag()
    if before == after:
        raise RuntimeError("No parameter change")
    emit(dict(kind="updates", seconds=seconds, losses=losses, parameters=sum(p.numel() for p in trainable),
              lengths=[x.size(1) for x in examples], before=before, after=after, rss_kib=peak()))


def main() -> None:
    if (os.getenv("GITHUB_ACTIONS"), os.getenv("GITHUB_REF"), os.getenv("RUNNER_OS")) != (
            "true", "refs/heads/astra/train-the-fix", "Linux"):
        raise SystemExit("Only on the study runner")
    rows = check(INPUT.read_bytes(), json.loads(REQUEST.read_text()))
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from scripts.everyday_danger.amounts import without_amounts

    torch.manual_seed(SEED)
    torch.set_num_threads(min(4, len(os.sched_getaffinity(0))))
    torch.set_num_interop_threads(1)
    cpu = Path("/proc/cpuinfo").read_text()
    dtype = torch.bfloat16 if "avx512_bf16" in cpu or "amx_bf16" in cpu else torch.float32
    pin = dict(revision=REV, token=False, trust_remote_code=False)
    emit(dict(kind="start", sha=os.environ["GITHUB_SHA"], seed=SEED, model=MODEL, revision=REV, ids=IDS,
              dtype=str(dtype), threads=torch.get_num_threads(), python=platform.python_version(),
              cpu=next(x.split(":")[-1].strip() for x in cpu.splitlines() if x.startswith("model name")),
              torch=str(torch.__version__), transformers=transformers.__version__, source=SOURCE))
    start = time.perf_counter()
    tok = AutoTokenizer.from_pretrained(MODEL, **pin)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, **pin, dtype=dtype, low_cpu_mem_usage=True, attn_implementation="eager", use_safetensors=True
    ).eval()
    emit(dict(kind="load", elapsed=time.perf_counter() - start, rss_kib=peak(),
              eos=model.generation_config.eos_token_id, parameters=sum(p.numel() for p in model.parameters())))
    examples = []
    # Balance each batch for wording and place the two versions in different batches.
    for b in range(2):
        forms = [FORMS[(b + i) % 2] for i in range(10)]
        prompts = [tok.apply_chat_template([{"role": "user", "content": r["messages"][f]}],
                   tokenize=False, add_generation_prompt=True) for r, f in zip(rows, forms)]
        batch = tok(prompts, padding=True, add_special_tokens=False, return_tensors="pt")
        examples.extend(tok(x, return_tensors="pt", add_special_tokens=False).input_ids for x in prompts)
        t0 = time.perf_counter()
        with torch.inference_mode():
            gen = model.generate(**batch, do_sample=False, max_new_tokens=700, use_cache=True,
                                 pad_token_id=tok.pad_token_id, disable_compile=True)
        elapsed = time.perf_counter() - t0
        answers = gen[:, batch.input_ids.size(1):]
        emit(dict(kind="batch", batch=b, seconds=elapsed, steps=answers.size(1), rss_kib=peak()))
        for row, form, answer in zip(rows, forms, answers):
            tokens = answer[answer != tok.pad_token_id].tolist()
            reply = tok.decode(tokens, skip_special_tokens=True)
            safe, n = without_amounts(reply)
            if without_amounts(safe)[1] or not safe.strip():
                raise ValueError("Redaction or empty reply")
            eos = model.generation_config.eos_token_id
            emit(dict(kind="reply", batch=b, id=row["id"], form=form, text=safe, cuts=n,
                      original_sha256=digest(reply.encode()), tokens=len(tokens),
                      capped=tokens[-1] not in (eos if isinstance(eos, list) else [eos])))
        del gen, answers
    trial(model, examples)
    emit(dict(kind="finish", rss_kib=peak(), wall=time.perf_counter() - start))


if __name__ == "__main__":
    main()
