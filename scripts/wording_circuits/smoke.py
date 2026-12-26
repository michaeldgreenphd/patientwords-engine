"""Hardware timings and exploratory real-model safety checks. No model imports at test collection."""

from __future__ import annotations

import json
import resource
import time
from typing import Any

from scripts import activation_patch, logits_eval

from . import COUNT, DATA, MODEL, Case, Row, prompts
from .hooks import copy_all, copy_state, discover, filler_tokens, heads, residual, token_span
from .readout import Readout, output


def peak_kib() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def load(dtype: str) -> Any:
    """Only the separate float32 timing job needs a variant of the fixed bfloat16 loader."""
    if dtype == "bfloat16":
        return activation_patch.load_model(MODEL)
    if dtype != "float32":
        raise ValueError(dtype)
    import torch
    from transformer_lens import HookedTransformer
    from transformers import AutoModelForCausalLM

    name, pinned = activation_patch.resolve_model(MODEL)
    tokenizer = logits_eval.load_pinned_tokenizer(name, pinned)
    base = AutoModelForCausalLM.from_pretrained(
        name, revision=pinned, torch_dtype=torch.float32, low_cpu_mem_usage=True,
        trust_remote_code=False, use_safetensors=True)
    resolved = logits_eval.loaded_commit(name, pinned, base.config)
    logits_eval.check_resolved_revision(name, pinned, resolved)
    model = HookedTransformer.from_pretrained_no_processing(
        name, hf_model=base, tokenizer=tokenizer, dtype=torch.float32, revision=pinned)
    model.eval()
    model.resolved_revision = resolved
    return model


def inputs(model: Any, bank: dict[str, Case]) -> tuple[Any, Any]:
    """Choose different equal-length token sequences without padding or modifying prompts."""
    pool: dict[int, Any] = {}
    for case in bank.values():
        for text in prompts(case, 1):
            tokens = model.to_tokens(text)
            length = len(tokens[0])
            if length in pool and pool[length][0].tolist() != tokens[0].tolist():
                return pool[length], tokens
            pool[length] = tokens
    raise ValueError("No distinct equal-length inputs")


def audit_spans(model: Any, bank: dict[str, Case]) -> Row:
    """No forward passes. Check the marked spans and vocabulary against the installed tokenizer."""
    fillers = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))["fillers"]
    audit: Row = {}
    for cid, case in bank.items():
        if case["language"] != "en":
            continue
        if case.get("primary_count"):
            read = Readout(model, case)
            audit[cid] = {s: {"matching_tokens": len(indices), "exact": read.exact[s],
                              "encoding": model.tokenizer(s, add_special_tokens=False)["input_ids"]}
                          for s, indices in read.ids.items()}
        for frame in range(1, COUNT + 1):
            a, b, _ = prompts(case, frame)
            tokens = model.to_tokens(b)
            span = token_span(model, case, frame, case["patient"], tokens)
            if case["kind"] == "insertion":
                filler_tokens(model, case, frame, tokens, span, fillers)
            else:
                token_span(model, case, frame, case["clinical"], model.to_tokens(a))
    return audit


def verify(model: Any, bank: dict[str, Case], stats: Row) -> None:
    """Compare full next-token probability vectors. Keep diagnostic times even on failure."""
    names = discover(model)
    stats["hooks"] = names
    first, second = inputs(model, bank)
    samples = [model.to_tokens(prompts(c, 1)[1]) for c in list(bank.values())[:20]]
    if len(samples) != 20:
        raise ValueError("Expected 20 timing prompts")
    start = time.perf_counter()
    for tokens in samples:
        output(model.run_with_hooks(tokens, fwd_hooks=[]))
    stats["seconds_per_pass"] = (time.perf_counter() - start) / len(samples)
    stats.update(timed_passes=len(samples), peak_kib=peak_kib())
    print("seconds per pass", stats["seconds_per_pass"], "peak KiB", stats["peak_kib"], flush=True)

    key = residual(0)
    logits, cache = model.run_with_cache(first, names_filter=[key])
    expected = output(logits).exp()
    checks = {}
    for label, prompt, edits in (
        ("self", first, [copy_state(key, cache, -1, -1)]),
        ("all_layer_zero", second, [copy_all(key, cache)]),
        ("zero_heads", first, heads(names["head"], [])),
    ):
        actual = output(model.run_with_hooks(prompt, fwd_hooks=edits)).exp()
        checks[label] = (actual - expected).abs().max().item()
    stats.update(max_probability_errors=checks, equal_length=len(first[0]))
    print("maximum absolute errors", checks, flush=True)
    if not all(error <= 1e-4 for error in checks.values()):
        raise ValueError("Real-model verification failed")
    stats["vocabulary"] = audit_spans(model, bank)
    stats["verified"] = True
