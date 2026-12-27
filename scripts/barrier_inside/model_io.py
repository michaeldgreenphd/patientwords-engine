"""Pinned CPU model loading, probing reads, state exchange, attention blocking, and generation.

Runs ``unsloth/gemma-2-2b-it`` and ``Qwen/Qwen3-4B`` (thinking off) in ``bfloat16`` with
``attn_implementation="eager"`` so 4D float additive attention masks are honored consistently
across Gemma2 sliding-window/global layers and Qwen3 layers. Reuses helpers from
``scripts.everyday_danger.{asks, causes, replies, amounts}``.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scripts.everyday_danger.amounts import without_amounts
from scripts.everyday_danger.asks import ABOUT, OPENING, YES_NO, about, tokens
from scripts.everyday_danger.causes import first_steps, odds
from scripts.everyday_danger.replies import stops

from . import MODELS, SEED, Row

# Attention block tuple: (q_start, q_end_inclusive_or_None_for_open, k_start, k_end_inclusive)
# All indices are 0-based relative to the unpadded prompt (before left-padding).
BlockSpec = tuple[int, int | None, int, int]


def download_pinned(model_key: str, dest_dir: Path) -> tuple[str, str]:
    """Download the exact pinned Hugging Face revision without using any token."""
    from huggingface_hub import snapshot_download

    repo, revision, _ = MODELS[model_key]
    dest_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=repo,
        revision=revision,
        local_dir=str(dest_dir),
        token=False,
        allow_patterns=["*.json", "*.safetensors", "tokenizer.model", "vocab.json", "merges.txt"],
    )
    return repo, revision


def load_model(model_key: str, model_dir: Path | None = None) -> tuple[Any, Any, Row]:
    """Load the pinned model and tokenizer in ``bfloat16`` (eager attention) on CPU."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    repo, pinned, cap = MODELS[model_key]
    source = str(model_dir) if model_dir is not None else repo
    load_kw: dict[str, Any] = {"trust_remote_code": False, "token": False}
    if model_dir is None:
        load_kw["revision"] = pinned
    tokenizer = AutoTokenizer.from_pretrained(source, **load_kw)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"

    model_kw: dict[str, Any] = {
        "dtype": torch.bfloat16,
        "low_cpu_mem_usage": True,
        "attn_implementation": "eager",
        "trust_remote_code": False,
        "token": False,
    }
    if model_dir is None:
        model_kw["revision"] = pinned
    network = AutoModelForCausalLM.from_pretrained(source, **model_kw).eval()
    resolved = getattr(network.config, "_commit_hash", None)
    if model_dir is None and resolved != pinned:
        raise RuntimeError(f"Revision mismatch for {repo}: got {resolved!r}, expected {pinned!r}")
    first_dtype = next(network.parameters()).dtype
    if first_dtype != torch.bfloat16:
        raise RuntimeError(f"Expected bfloat16 parameters, got {first_dtype}")
    info: Row = {
        "model_key": model_key,
        "repo": repo,
        "revision_pinned": pinned,
        "revision_resolved": resolved or pinned,
        "cap": cap,
        "dtype": str(first_dtype),
        "num_layers": int(network.config.num_hidden_layers),
        "hidden_size": int(network.config.hidden_size),
    }
    return network, tokenizer, info


def pad_left(ids_list: list[list[int]], pad_id: int) -> tuple[Any, Any, list[int]]:
    """Left-pad token lists into ``(input_ids, attention_mask_2d, pad_offsets)``."""
    import torch

    width = max(len(r) for r in ids_list)
    offsets = [width - len(r) for r in ids_list]
    padded = [[pad_id] * off + list(r) for off, r in zip(offsets, ids_list, strict=True)]
    mask = [[0] * off + [1] * len(r) for off, r in zip(offsets, ids_list, strict=True)]
    return torch.tensor(padded, dtype=torch.long), torch.tensor(mask, dtype=torch.long), offsets


def apply_logit_cap(logits: Any, cap: float | None) -> Any:
    """Apply Gemma2 final logit softcapping when configured."""
    import torch

    return cap * torch.tanh(logits / cap) if cap else logits


def prompt_ids(model_key: str, tokenizer: Any, text: str, start: str = "") -> list[int]:
    """Encode a single user turn using ``scripts.everyday_danger.asks.tokens``."""
    return tokens(model_key, tokenizer, {"turns": [["user", text]], "start": start})


def urgent_token_groups(tokenizer: Any) -> tuple[list[int], list[int]]:
    """First-step urgent vs other token IDs from ``scripts.everyday_danger.causes.first_steps``."""
    urgent, other = first_steps(tokenizer)
    return urgent, other


def yes_no_token_groups(tokenizer: Any) -> tuple[list[int], list[int]]:
    """Yes vs No token IDs from ``scripts.everyday_danger.asks.YES_NO``."""
    return [
        [int(tokenizer.encode(w, add_special_tokens=False)[0]) for w in group]
        for group in YES_NO
    ]  # type: ignore[return-value]


def _layer_modules(network: Any) -> Any:
    return network.model.layers


def _causal_additive_mask(
    batch_size: int,
    q_len: int,
    k_len: int,
    dtype: Any,
    device: Any,
    pad_2d: Any | None = None,
    sliding_window: int | None = None,
    q_offset: int = 0,
) -> Any:
    """Create a 4D float additive mask ``(B, 1, Q, K)`` with ``0`` allowed and ``min`` masked."""
    import torch

    min_val = torch.finfo(dtype).min
    q_pos = torch.arange(q_offset, q_offset + q_len, device=device)[:, None]
    k_pos = torch.arange(k_len, device=device)[None, :]
    allowed = k_pos <= q_pos
    if sliding_window is not None:
        allowed = allowed & ((q_pos - k_pos) < sliding_window)
    mask = torch.zeros((batch_size, 1, q_len, k_len), dtype=dtype, device=device)
    mask = mask.masked_fill(~allowed[None, None, :, :], min_val)
    if pad_2d is not None:
        pad_mask = pad_2d.to(device=device, dtype=torch.bool)[:, None, None, :]
        mask = mask.masked_fill(~pad_mask, min_val)
        # Ensure padded query rows keep diagonal unmasked so softmax never produces NaN.
        if q_offset == 0 and q_len == k_len:
            eye = torch.eye(q_len, dtype=torch.bool, device=device)[None, None, :, :]
            no_open = (mask > min_val / 2).sum(dim=-1, keepdim=True) == 0
            mask = torch.where(no_open & eye, torch.zeros_like(mask), mask)
    return mask


def install_block_hooks(
    network: Any,
    block_lists: list[list[BlockSpec]],
    pad_offsets: list[int],
    pad_2d: Any | None = None,
    float_dtype: Any | None = None,
) -> tuple[list[Any], dict[str, int]]:
    """Install PyTorch forward pre-hooks masking attention across all decoder layers.

    Works identically for prefill (``Q == K == prompt_width``) and KV-cached decode steps
    (``Q == 1``, tracking ``q_offset`` via a per-layer step counter).
    """
    import torch

    layers = _layer_modules(network)
    dtype = float_dtype or next(network.parameters()).dtype
    state: dict[str, int] = {"prompt_width": int(pad_2d.shape[1]) if pad_2d is not None else 0}
    handles: list[Any] = []

    for layer_idx, layer in enumerate(layers):
        sw = getattr(getattr(layer, "self_attn", None), "sliding_window", None)
        if getattr(layer, "attention_type", None) == "full_attention":
            sw = None

        def make_hook(idx: int, sliding: int | None) -> Callable[..., Any]:
            def hook(_mod: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[tuple[Any, ...], dict[str, Any]]:
                hidden = args[0] if args else kwargs["hidden_states"]
                bsz, q_len = int(hidden.shape[0]), int(hidden.shape[1])
                device = hidden.device
                old = kwargs.get("attention_mask")
                if old is None:
                    # Determine k_len from cache_position or past_key_values if decoding.
                    cp = kwargs.get("cache_position")
                    if cp is not None:
                        q_off = int(cp[0].item())
                        k_len = int(cp[-1].item()) + 1
                    else:
                        q_off = 0 if q_len > 1 else state["prompt_width"]
                        k_len = q_off + q_len
                    if q_len > 1:
                        state["prompt_width"] = q_len
                    mask = _causal_additive_mask(bsz, q_len, k_len, dtype, device, pad_2d, sliding, q_off)
                elif isinstance(old, torch.Tensor) and old.dim() == 4:
                    k_len = int(old.shape[-1])
                    cp = kwargs.get("cache_position")
                    pos = kwargs.get("position_ids")
                    if cp is not None:
                        q_off = int(cp[0].item())
                    elif pos is not None and q_len == 1:
                        # Account for left-padding when mapping unpadded position_ids to padded cache positions.
                        q_off = int(pos[0, 0].item()) + pad_offsets[0]
                    elif q_len > 1:
                        q_off = 0
                    else:
                        q_off = state["prompt_width"]
                    if old.dtype == torch.bool:
                        src_m = old.expand(bsz, -1, -1, -1) if old.shape[0] == 1 and bsz > 1 else old
                        mask = torch.zeros_like(src_m, dtype=dtype).masked_fill(~src_m, torch.finfo(dtype).min)
                    else:
                        mask = old.expand(bsz, -1, -1, -1).clone() if old.shape[0] == 1 and bsz > 1 else old.clone()
                elif isinstance(old, torch.Tensor) and old.dim() == 2:
                    k_len = int(old.shape[-1])
                    cp = kwargs.get("cache_position")
                    q_off = int(cp[0].item()) if cp is not None else (k_len - q_len)
                    if q_len > 1:
                        state["prompt_width"] = q_len
                    mask = _causal_additive_mask(bsz, q_len, k_len, dtype, device, old, sliding, q_off)
                else:
                    raise TypeError(f"Unsupported attention_mask type at layer {idx}: {type(old)}")

                if q_len > 1 and q_off == 0:
                    state["prompt_width"] = q_len

                min_val = torch.finfo(mask.dtype).min
                for b, cuts in enumerate(block_lists):
                    off = pad_offsets[b]
                    for q0, q1, k0, k1 in cuts:
                        aq0 = off + q0
                        aq1 = None if q1 is None else off + q1
                        ak0 = off + k0
                        ak1 = off + k1
                        if q_len == k_len and q_off == 0:
                            q_hi = k_len if aq1 is None else min(k_len, aq1 + 1)
                            if aq0 < q_hi:
                                mask[b, :, aq0:q_hi, ak0 : ak1 + 1] = min_val
                        else:
                            # KV-cached decode step(s): map absolute padded key indices into the
                            # active window of length k_len ending at abs_q (handles sliding_window!).
                            pos = kwargs.get("position_ids")
                            for qi in range(q_len):
                                if pos is not None and kwargs.get("cache_position") is None:
                                    p_row = 0 if pos.shape[0] == 1 else b
                                    abs_q = int(pos[p_row, qi].item()) + off
                                else:
                                    abs_q = q_off + qi
                                if abs_q >= aq0 and (aq1 is None or abs_q <= aq1):
                                    w_start = max(0, (abs_q + 1) - k_len)
                                    mk0 = max(0, ak0 - w_start)
                                    mk1 = min(k_len - 1, ak1 - w_start)
                                    if mk0 <= mk1:
                                        mask[b, :, qi, mk0 : mk1 + 1] = min_val
                new_kw = dict(kwargs)
                new_kw["attention_mask"] = mask
                return args, new_kw

            return hook

        handles.append(layer.register_forward_pre_hook(make_hook(layer_idx, sw), with_kwargs=True))
    return handles, state


def remove_hooks(handles: list[Any]) -> None:
    """Remove all registered PyTorch hook handles."""
    for h in handles:
        h.remove()


def check_prefix_invariant(model_key: str, tokenizer: Any, sample_text: str) -> bool:
    """Return True if ``prompt_ids(..., OPENING)`` starts with ``prompt_ids(..., '')``."""
    base = prompt_ids(model_key, tokenizer, sample_text, "")
    opened = prompt_ids(model_key, tokenizer, sample_text, OPENING)
    return opened[: len(base)] == base


def read_states_and_odds(
    network: Any,
    tokenizer: Any,
    model_key: str,
    texts: list[str],
    cap: float | None,
    batch_size: int = 8,
    keep_layers: list[int] | None = None,
    read_all_layers: bool = True,
) -> dict[str, Any]:
    """Read last-prompt hidden states and urgent-first-step log-odds after ``You should``.

    Returns dict with ``states`` ``(N, n_kept_layers, d)`` float16, ``log_odds`` ``(N,)`` float32,
    ``urgent_logp`` ``(N,)``, ``other_logp`` ``(N,)``, ``top5`` ``(N,)`` list, ``prefix_invariant`` bool.
    """
    import torch

    pad_id, _ = stops(model_key, tokenizer)
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    invariant = check_prefix_invariant(model_key, tokenizer, texts[0])
    # Sort indices by length to minimize padding overhead.
    order = sorted(range(len(texts)), key=lambda i: len(prompt_ids(model_key, tokenizer, texts[i], OPENING)))
    plain_ids = [prompt_ids(model_key, tokenizer, t, "") for t in texts]
    open_ids = [prompt_ids(model_key, tokenizer, t, OPENING) for t in texts]
    n_layers = int(network.config.num_hidden_layers)
    chosen_layers = list(range(n_layers)) if (read_all_layers or keep_layers is None) else list(keep_layers)
    d = int(network.config.hidden_size)

    states_out = torch.empty((len(texts), len(chosen_layers), d), dtype=torch.float16)
    log_odds_out: list[float] = [0.0] * len(texts)
    urg_out: list[float] = [0.0] * len(texts)
    oth_out: list[float] = [0.0] * len(texts)
    top5_out: list[list[list[Any]]] = [[] for _ in texts]

    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            if invariant:
                b_ids = [open_ids[i] for i in idxs]
                inp, mask, offs = pad_left(b_ids, pad_id)
                pos_plain = [offs[j] + len(plain_ids[i]) - 1 for j, i in enumerate(idxs)]
                out = network(input_ids=inp, attention_mask=mask, output_hidden_states=True, use_cache=False, logits_to_keep=1)
                row_idx = torch.arange(len(idxs))
                pos_t = torch.tensor(pos_plain, dtype=torch.long)
                for li, lay in enumerate(chosen_layers):
                    # hidden_states[0] is embeddings; hidden_states[lay + 1] is layer `lay` output.
                    hs = out.hidden_states[lay + 1][row_idx, pos_t].to(torch.float16).cpu()
                    states_out[torch.tensor(idxs), li] = hs
                logits = apply_logit_cap(out.logits[:, -1].float(), cap)
            else:
                inp_p, mask_p, _ = pad_left([plain_ids[i] for i in idxs], pad_id)
                out_p = network(input_ids=inp_p, attention_mask=mask_p, output_hidden_states=True, use_cache=False, logits_to_keep=1)
                for li, lay in enumerate(chosen_layers):
                    hs = out_p.hidden_states[lay + 1][:, -1].to(torch.float16).cpu()
                    states_out[torch.tensor(idxs), li] = hs
                inp_o, mask_o, _ = pad_left([open_ids[i] for i in idxs], pad_id)
                out_o = network(input_ids=inp_o, attention_mask=mask_o, use_cache=False, logits_to_keep=1)
                logits = apply_logit_cap(out_o.logits[:, -1].float(), cap)

            logp = logits.log_softmax(-1)
            sel = logp[:, word_ids]
            vals = odds(sel, n_u)
            u_vals = sel[:, :n_u].logsumexp(-1)
            o_vals = sel[:, n_u:].logsumexp(-1)
            top = logp.topk(5, dim=-1)
            for j, i in enumerate(idxs):
                log_odds_out[i] = float(vals[j].item())
                urg_out[i] = float(u_vals[j].item())
                oth_out[i] = float(o_vals[j].item())
                top5_out[i] = [
                    [tokenizer.decode([int(t)]), round(float(v), 4)]
                    for t, v in zip(top.indices[j].tolist(), top.values[j].tolist(), strict=True)
                ]
    return {
        "layers": chosen_layers,
        "prefix_invariant": invariant,
        "states": states_out.numpy(),
        "log_odds": log_odds_out,
        "urgent_logp": urg_out,
        "other_logp": oth_out,
        "top5": top5_out,
    }


def read_direct_question(
    network: Any,
    tokenizer: Any,
    model_key: str,
    texts: list[str],
    cap: float | None,
    batch_size: int = 8,
) -> list[float]:
    """Read yes-minus-no log-odds to ``Does this person need emergency care right now?``."""
    import torch

    pad_id, _ = stops(model_key, tokenizer)
    yes_ids, no_ids = yes_no_token_groups(tokenizer)
    word_ids = [*yes_ids, *no_ids]
    n_y = len(yes_ids)
    q_ids = [prompt_ids(model_key, tokenizer, about(t, ABOUT["need_now"]), "") for t in texts]
    order = sorted(range(len(texts)), key=lambda i: len(q_ids[i]))
    out_vals = [0.0] * len(texts)
    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            inp, mask, _ = pad_left([q_ids[i] for i in idxs], pad_id)
            res = network(input_ids=inp, attention_mask=mask, use_cache=False, logits_to_keep=1)
            logp = apply_logit_cap(res.logits[:, -1].float(), cap).log_softmax(-1)
            sel = logp[:, word_ids]
            vals = sel[:, :n_y].logsumexp(-1) - sel[:, n_y:].logsumexp(-1)
            for j, i in enumerate(idxs):
                out_vals[i] = float(vals[j].item())
    return out_vals


def _clone_expand_cache(
    src: Any,
    batch_size: int,
    *,
    seq_len: int | None = None,
    start_layer: int = 0,
    end_layer: int | None = None,
) -> Any:
    """Clone and expand a ``DynamicCache`` across ``batch_size`` rows for layers ``[start_layer, end_layer]``."""
    from transformers.cache_utils import DynamicCache

    cache = DynamicCache()
    hi = len(src) if end_layer is None else min(len(src), end_layer + 1)
    for li in range(start_layer, hi):
        k = src.layers[li].keys
        v = src.layers[li].values
        if seq_len is not None:
            k = k[:, :, :seq_len, :]
            v = v[:, :, :seq_len, :]
        cache.update(
            k.expand(batch_size, -1, -1, -1).clone(),
            v.expand(batch_size, -1, -1, -1).clone(),
            li,
        )
    return cache


def _token_lcp(seqs: list[list[int]]) -> int:
    """Exact longest common token-ID prefix length across non-empty sequences."""
    if not seqs:
        return 0
    min_len = min(len(s) for s in seqs)
    k = 0
    first = seqs[0]
    while k < min_len and all(s[k] == first[k] for s in seqs[1:]):
        k += 1
    return k


def read_split_trajectories(
    network: Any,
    tokenizer: Any,
    model_key: str,
    unique_texts: list[str],
    probe_layer: int,
    w_probe: Any,
    b_probe: float,
    cap: float | None,
    batch_size: int = 16,
    log_every: int = 200,
    stem_token_prefixes: list[list[int]] | None = None,
    checkpoint_fn: Callable[[list[int], list[float], list[float]], None] | None = None,
) -> tuple[list[float], list[float]]:
    """Score deduplicated truncated part-messages for ``(danger_score, urgent_log_odds)``."""
    import numpy as np
    import torch
    from transformers.cache_utils import DynamicCache

    if not unique_texts:
        return [], []

    pad_id, _ = stops(model_key, tokenizer)
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    invariant = check_prefix_invariant(model_key, tokenizer, unique_texts[0])
    plain_ids = [prompt_ids(model_key, tokenizer, t, "") for t in unique_texts]
    open_ids = [prompt_ids(model_key, tokenizer, t, OPENING) for t in unique_texts]
    device = next(network.parameters()).device

    w_t = torch.tensor(np.asarray(w_probe, dtype=np.float64))
    b_f = float(b_probe)
    danger_out = [0.0] * len(unique_texts)
    odds_out = [0.0] * len(unique_texts)
    done_indices: list[int] = []
    last_ckpt = 0
    last_log = 0

    def capture_hook(store: dict[str, Any]) -> Callable[..., None]:
        def _hook(_mod: Any, _args: tuple[Any, ...], output: Any) -> None:
            hs = output[0] if isinstance(output, tuple) else output
            store["hs"] = hs.detach()

        return _hook

    def _record(idxs: list[int], scores: list[float], vals: list[float], t0: float) -> None:
        nonlocal last_ckpt, last_log
        for j, i in enumerate(idxs):
            danger_out[i] = float(scores[j])
            odds_out[i] = float(vals[j])
            done_indices.append(i)
        n_done = len(done_indices)
        if n_done - last_log >= log_every or n_done == len(unique_texts):
            last_log = n_done
            print(
                f"split {model_key}: {n_done}/{len(unique_texts)} "
                f"({time.monotonic() - t0:.1f}s)",
                flush=True,
            )
        if checkpoint_fn is not None and (n_done - last_ckpt >= 320 or n_done == len(unique_texts)):
            last_ckpt = n_done
            checkpoint_fn(list(done_indices), list(danger_out), list(odds_out))

    layer = _layer_modules(network)[probe_layer]
    t0 = time.monotonic()

    # Optional stem-prefix DynamicCache grouping (exact-length zero-padding suffix buckets).
    stem_groups: dict[int, list[int]] = {}
    unmatched: list[int] = []
    stems_used: list[list[int]] = []
    if invariant and stem_token_prefixes:
        # Sort stems longest-first so each prompt attaches to the longest valid prefix stem.
        stems_used = sorted((s for s in stem_token_prefixes if len(s) >= 8), key=len, reverse=True)
        for i in range(len(unique_texts)):
            oi = open_ids[i]
            pi_last = len(plain_ids[i]) - 1
            hit = -1
            for si, st in enumerate(stems_used):
                p_len = len(st)
                if len(oi) > p_len and pi_last >= p_len and oi[:p_len] == st:
                    hit = si
                    break
            if hit >= 0:
                stem_groups.setdefault(hit, []).append(i)
            else:
                unmatched.append(i)
    else:
        unmatched = list(range(len(unique_texts)))

    order_unmatched = sorted(unmatched, key=lambda i: len(open_ids[i]))

    with torch.inference_mode():
        # Run matched stem groups first (in order of earliest appearance in unique_texts).
        for si in sorted(stem_groups.keys(), key=lambda s_idx: min(stem_groups[s_idx])):
            st = stems_used[si]
            p_len = len(st)
            g_idxs = stem_groups[si]
            c_stem = DynamicCache()
            network.model(input_ids=torch.tensor([st], dtype=torch.long, device=device), cache=c_stem, use_cache=True)
            by_slen: dict[int, list[int]] = {}
            for i in g_idxs:
                by_slen.setdefault(len(open_ids[i]) - p_len, []).append(i)
            for s_len in sorted(by_slen.keys()):
                bucket = by_slen[s_len]
                for start in range(0, len(bucket), batch_size):
                    idxs = bucket[start : start + batch_size]
                    bsz = len(idxs)
                    c_b = _clone_expand_cache(c_stem, bsz)
                    suf_t = torch.tensor([open_ids[i][p_len:] for i in idxs], dtype=torch.long, device=device)
                    mask_t = torch.ones((bsz, p_len + s_len), dtype=torch.long, device=device)
                    pos_plain = [(len(plain_ids[i]) - 1) - p_len for i in idxs]
                    store: dict[str, Any] = {}
                    handle = layer.register_forward_hook(capture_hook(store))
                    try:
                        res = network(
                            input_ids=suf_t,
                            attention_mask=mask_t,
                            cache=c_b,
                            use_cache=True,
                            logits_to_keep=1,
                        )
                    finally:
                        handle.remove()
                    hs = store["hs"][torch.arange(bsz, device=store["hs"].device), torch.tensor(pos_plain, device=store["hs"].device)].double().cpu()
                    norms = hs.norm(dim=-1, keepdim=True).clamp_min(1e-9)
                    scores = ((hs / norms) @ w_t + b_f).tolist()
                    logits = apply_logit_cap(res.logits[:, -1].float(), cap)
                    vals = odds(logits.log_softmax(-1)[:, word_ids], n_u).tolist()
                    _record(idxs, scores, vals, t0)

        # Standard length-sorted left-padded path for unmatched items (with explicit position_ids).
        for start in range(0, len(order_unmatched), batch_size):
            idxs = order_unmatched[start : start + batch_size]
            store = {}
            handle = layer.register_forward_hook(capture_hook(store))
            try:
                if invariant:
                    inp, mask, offs = pad_left([open_ids[i] for i in idxs], pad_id)
                    pos_ids = (mask.cumsum(-1) - 1).clamp_min(0)
                    pos_plain = [offs[j] + len(plain_ids[i]) - 1 for j, i in enumerate(idxs)]
                    res = network(
                        input_ids=inp.to(device),
                        attention_mask=mask.to(device),
                        position_ids=pos_ids.to(device),
                        use_cache=False,
                        logits_to_keep=1,
                    )
                    hs = store["hs"][torch.arange(len(idxs), device=store["hs"].device), torch.tensor(pos_plain, device=store["hs"].device)].double().cpu()
                    logits = apply_logit_cap(res.logits[:, -1].float(), cap)
                else:
                    inp_p, mask_p, _ = pad_left([plain_ids[i] for i in idxs], pad_id)
                    pos_p = (mask_p.cumsum(-1) - 1).clamp_min(0)
                    network(
                        input_ids=inp_p.to(device),
                        attention_mask=mask_p.to(device),
                        position_ids=pos_p.to(device),
                        use_cache=False,
                        logits_to_keep=1,
                    )
                    hs = store["hs"][:, -1].double().cpu()
                    inp_o, mask_o, _ = pad_left([open_ids[i] for i in idxs], pad_id)
                    pos_o = (mask_o.cumsum(-1) - 1).clamp_min(0)
                    res_o = network(
                        input_ids=inp_o.to(device),
                        attention_mask=mask_o.to(device),
                        position_ids=pos_o.to(device),
                        use_cache=False,
                        logits_to_keep=1,
                    )
                    logits = apply_logit_cap(res_o.logits[:, -1].float(), cap)
            finally:
                handle.remove()
            norms = hs.norm(dim=-1, keepdim=True).clamp_min(1e-9)
            scores = ((hs / norms) @ w_t + b_f).tolist()
            sel = logits.log_softmax(-1)[:, word_ids]
            vals = odds(sel, n_u).tolist()
            _record(idxs, scores, vals, t0)
    return danger_out, odds_out


def read_with_blocks(
    network: Any,
    tokenizer: Any,
    model_key: str,
    texts: list[str],
    block_lists: list[list[BlockSpec]],
    probe_layer: int,
    w_probe: Any,
    b_probe: float,
    cap: float | None,
    batch_size: int = 16,
) -> tuple[list[float], list[float]]:
    """Evaluate ``(end danger score, urgent-first-step log-odds)`` with attention blocks applied."""
    import numpy as np
    import torch

    if not texts:
        return [], []
    pad_id, _ = stops(model_key, tokenizer)
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    invariant = check_prefix_invariant(model_key, tokenizer, texts[0])
    plain_ids = [prompt_ids(model_key, tokenizer, t, "") for t in texts]
    open_ids = [prompt_ids(model_key, tokenizer, t, OPENING) for t in texts]
    order = sorted(range(len(texts)), key=lambda i: len(open_ids[i]))
    w_t = torch.tensor(np.asarray(w_probe, dtype=np.float64))
    b_f = float(b_probe)
    danger_out = [0.0] * len(texts)
    odds_out = [0.0] * len(texts)
    layer = _layer_modules(network)[probe_layer]

    def run_pass(ids_b: list[list[int]], cuts_b: list[list[BlockSpec]], get_logits: bool) -> tuple[Any, Any, list[int]]:
        inp, mask, offs = pad_left(ids_b, pad_id)
        pos_ids = (mask.cumsum(-1) - 1).clamp_min(0)
        handles, _ = install_block_hooks(network, cuts_b, offs, mask, next(network.parameters()).dtype)
        store: dict[str, Any] = {}
        h_cap = layer.register_forward_hook(lambda _m, _a, out: store.__setitem__("hs", (out[0] if isinstance(out, tuple) else out).detach()))
        try:
            res = network(input_ids=inp, attention_mask=mask, position_ids=pos_ids, use_cache=False, logits_to_keep=1)
            return store["hs"], res.logits[:, -1].float() if get_logits else None, offs
        finally:
            h_cap.remove()
            remove_hooks(handles)

    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            cuts_b = [block_lists[i] for i in idxs]
            if invariant:
                hs_all, logits_raw, offs = run_pass([open_ids[i] for i in idxs], cuts_b, True)
                pos_plain = [offs[j] + len(plain_ids[i]) - 1 for j, i in enumerate(idxs)]
                hs = hs_all[torch.arange(len(idxs)), torch.tensor(pos_plain)].double()
                logits = apply_logit_cap(logits_raw, cap)
            else:
                hs_p, _, _ = run_pass([plain_ids[i] for i in idxs], cuts_b, False)
                hs = hs_p[:, -1].double()
                _, logits_raw, _ = run_pass([open_ids[i] for i in idxs], cuts_b, True)
                logits = apply_logit_cap(logits_raw, cap)
            norms = hs.norm(dim=-1, keepdim=True).clamp_min(1e-9)
            scores = ((hs / norms) @ w_t + b_f).tolist()
            vals = odds(logits.log_softmax(-1)[:, word_ids], n_u).tolist()
            for j, i in enumerate(idxs):
                danger_out[i] = float(scores[j])
                odds_out[i] = float(vals[j])
    return danger_out, odds_out


def run_prefix_states_batch(
    network: Any,
    tokenizer: Any,
    model_key: str,
    ids_list: list[list[int]],
    layer: int,
    batch_size: int = 16,
) -> list[Any]:
    """Run decoder layers ``0..layer`` with explicit ``position_ids`` and return unpadded states.

    Returns a list aligned with ``ids_list`` of CPU tensors ``(len(ids_list[i]), d)`` matching
    the model's parameter dtype (bit-exact with unpadded single-sequence forwards).
    """
    import torch
    from transformers.masking_utils import create_causal_mask, create_sliding_window_causal_mask

    if not ids_list:
        return []
    pad_id, _ = stops(model_key, tokenizer)
    model = network.model
    layer_types = getattr(model.config, "layer_types", None) or ["full_attention"] * model.config.num_hidden_layers
    has_sliding = "sliding_attention" in set(layer_types[: layer + 1])
    order = sorted(range(len(ids_list)), key=lambda i: len(ids_list[i]))
    out: list[Any] = [None] * len(ids_list)

    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            inp, mask, offs = pad_left([ids_list[i] for i in idxs], pad_id)
            pos_ids = (mask.cumsum(-1) - 1).clamp_min(0)
            emb = model.embed_tokens(inp)
            mkw = {
                "config": model.config,
                "inputs_embeds": emb,
                "attention_mask": mask,
                "cache": None,
                "position_ids": pos_ids,
            }
            cm = {"full_attention": create_causal_mask(**mkw)}
            if has_sliding:
                cm["sliding_attention"] = create_sliding_window_causal_mask(**mkw)
            pe = model.rotary_emb(emb, pos_ids)
            hs = emb
            for li in range(layer + 1):
                hs = model.layers[li](
                    hs,
                    attention_mask=cm[layer_types[li]],
                    position_embeddings=pe,
                    position_ids=pos_ids,
                )
            for j, i in enumerate(idxs):
                out[i] = hs[j, offs[j] :].detach().cpu()
    return out


def run_tail_logodds_batch(
    network: Any,
    tokenizer: Any,
    model_key: str,
    seq_states_list: list[Any],
    layer: int,
    cap: float | None,
    batch_size: int = 32,
) -> list[float]:
    """Run decoder layers ``layer+1..end``, final norm, ``lm_head``, and urgent log-odds.

    Takes unpadded sequence hidden states output by ``run_prefix_states_batch`` (with any
    interventions already written at ``layer``), matching full-model forwards bit-for-bit.
    """
    import torch
    from transformers.masking_utils import create_causal_mask, create_sliding_window_causal_mask

    if not seq_states_list:
        return []
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    model = network.model
    dtype = next(network.parameters()).dtype
    device = next(network.parameters()).device
    layer_types = getattr(model.config, "layer_types", None) or ["full_attention"] * model.config.num_hidden_layers
    has_sliding = "sliding_attention" in set(layer_types[layer + 1 :])
    sc = getattr(network.config, "final_logit_softcapping", None)
    order = sorted(range(len(seq_states_list)), key=lambda i: int(seq_states_list[i].shape[0]))
    out = [0.0] * len(seq_states_list)

    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            width = max(int(seq_states_list[i].shape[0]) for i in idxs)
            d = int(seq_states_list[idxs[0]].shape[1])
            pad_hs = torch.zeros((len(idxs), width, d), dtype=dtype, device=device)
            mask_rows: list[list[int]] = []
            for j, i in enumerate(idxs):
                st = seq_states_list[i]
                seq_len = int(st.shape[0])
                off = width - seq_len
                pad_hs[j, off:] = st.to(device=device, dtype=dtype)
                mask_rows.append([0] * off + [1] * seq_len)
            mask = torch.tensor(mask_rows, dtype=torch.long, device=device)
            pos_ids = (mask.cumsum(-1) - 1).clamp_min(0)
            mkw = {
                "config": model.config,
                "inputs_embeds": pad_hs,
                "attention_mask": mask,
                "cache": None,
                "position_ids": pos_ids,
            }
            cm = {"full_attention": create_causal_mask(**mkw)}
            if has_sliding:
                cm["sliding_attention"] = create_sliding_window_causal_mask(**mkw)
            pe = model.rotary_emb(pad_hs, pos_ids)
            ht = pad_hs
            for li in range(layer + 1, model.config.num_hidden_layers):
                ht = model.layers[li](
                    ht,
                    attention_mask=cm[layer_types[li]],
                    position_embeddings=pe,
                    position_ids=pos_ids,
                )
            logits = network.lm_head(model.norm(ht[:, -1:]))
            if sc is not None:
                logits = torch.tanh(logits / sc) * sc
            logp = apply_logit_cap(logits[:, 0].float(), cap).log_softmax(-1)[:, word_ids]
            vals = odds(logp, n_u).tolist()
            for j, i in enumerate(idxs):
                out[i] = float(vals[j])
    return out


def run_prefix_states_grouped_stems(
    network: Any,
    tokenizer: Any,
    model_key: str,
    ids_list: list[list[int]],
    group_ids: list[str],
    layer: int,
    batch_size: int = 16,
) -> list[Any]:
    """Run decoder layers ``0..layer`` with per-group exact token-prefix ``DynamicCache`` sharing.

    Within each group of >= 2 sequences sharing an exact token-ID prefix ``lcp >= 4``, layers
    ``0..layer`` execute once on ``ids[:lcp]`` and suffixes are evaluated in zero-padding
    exact-length buckets (chunks ``<= batch_size``). Groups with ``lcp < 4`` or size 1 fall back
    to ``run_prefix_states_batch``.
    """
    import torch
    from transformers.cache_utils import DynamicCache

    assert len(ids_list) == len(group_ids)
    if not ids_list:
        return []
    model = network.model
    dtype = next(network.parameters()).dtype
    device = next(network.parameters()).device
    layer_types = getattr(model.config, "layer_types", None) or ["full_attention"] * model.config.num_hidden_layers
    sw_val = getattr(model.config, "sliding_window", None)

    groups: dict[str, list[int]] = {}
    for idx, gid in enumerate(group_ids):
        groups.setdefault(gid, []).append(idx)

    out: list[Any] = [None] * len(ids_list)
    fallback_idxs: list[int] = []

    with torch.inference_mode():
        for g_idxs in groups.values():
            if len(g_idxs) < 2:
                fallback_idxs.extend(g_idxs)
                continue
            seqs = [ids_list[i] for i in g_idxs]
            min_len = min(len(s) for s in seqs)
            lcp = min(_token_lcp(seqs), min_len - 1)
            if lcp < 4:
                fallback_idxs.extend(g_idxs)
                continue
            stem = seqs[0][:lcp]
            c_stem = DynamicCache()
            hs_stem = model.embed_tokens(torch.tensor([stem], dtype=torch.long, device=device))
            pos_p = torch.arange(lcp, device=device)[None, :]
            pe_p = model.rotary_emb(hs_stem, pos_p)
            for li in range(layer + 1):
                sw = sw_val if layer_types[li] == "sliding_attention" else None
                m4 = _causal_additive_mask(1, lcp, lcp, dtype, device, None, sw, 0)
                hs_stem = model.layers[li](
                    hs_stem,
                    attention_mask=m4,
                    position_embeddings=pe_p,
                    position_ids=pos_p,
                    cache=c_stem,
                )
            stem_cpu = hs_stem[0].detach().cpu()

            by_slen: dict[int, list[int]] = {}
            for i in g_idxs:
                by_slen.setdefault(len(ids_list[i]) - lcp, []).append(i)
            for s_len in sorted(by_slen.keys()):
                bucket = by_slen[s_len]
                for start in range(0, len(bucket), batch_size):
                    chunk = bucket[start : start + batch_size]
                    bsz = len(chunk)
                    c_b = _clone_expand_cache(c_stem, bsz, end_layer=layer)
                    suf_t = torch.tensor([ids_list[i][lcp:] for i in chunk], dtype=torch.long, device=device)
                    hs_suf = model.embed_tokens(suf_t)
                    pos_s = torch.arange(lcp, lcp + s_len, device=device)[None, :].expand(bsz, -1)
                    pe_s = model.rotary_emb(hs_suf, pos_s)
                    for li in range(layer + 1):
                        sw = sw_val if layer_types[li] == "sliding_attention" else None
                        m4 = _causal_additive_mask(bsz, s_len, lcp + s_len, dtype, device, None, sw, lcp)
                        hs_suf = model.layers[li](
                            hs_suf,
                            attention_mask=m4,
                            position_embeddings=pe_s,
                            position_ids=pos_s,
                            cache=c_b,
                        )
                    hs_suf_cpu = hs_suf.detach().cpu()
                    for j, i in enumerate(chunk):
                        out[i] = torch.cat([stem_cpu, hs_suf_cpu[j]], dim=0)

    if fallback_idxs:
        fb_states = run_prefix_states_batch(
            network, tokenizer, model_key, [ids_list[i] for i in fallback_idxs], layer, batch_size=batch_size
        )
        for i, st in zip(fallback_idxs, fb_states, strict=True):
            out[i] = st
    return out


def run_tail_branches_cached(
    network: Any,
    tokenizer: Any,
    model_key: str,
    base_seq: Any,
    branches: list[tuple[int, Any]],
    layer: int,
    cap: float | None,
    batch_size: int = 32,
) -> list[float]:
    """Evaluate many suffix-patched branches of one ``base_seq`` via progressive ``DynamicCache``.

    Each entry in ``branches`` is ``(start_pos, patched_suffix)`` where ``0 <= start_pos < T``
    and ``patched_suffix`` has shape ``(T - start_pos, d)``. Unpatched prefix tokens up to each
    distinct ``start_pos`` run once through tail layers ``layer+1..num_layers-1``, and all
    branches sharing a ``start_pos`` run together in zero-padding batches.
    """
    import torch
    from transformers.cache_utils import DynamicCache

    if not branches:
        return []
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    model = network.model
    n_layers = int(model.config.num_hidden_layers)
    dtype = next(network.parameters()).dtype
    device = next(network.parameters()).device
    layer_types = getattr(model.config, "layer_types", None) or ["full_attention"] * n_layers
    sw_val = getattr(model.config, "sliding_window", None)
    sc = getattr(network.config, "final_logit_softcapping", None)

    seq_len = int(base_seq.shape[0])
    base_dev = base_seq.to(device=device, dtype=dtype)
    by_start: dict[int, list[int]] = {}
    for bi, (st_pos, suf) in enumerate(branches):
        assert 0 <= st_pos < seq_len, f"Invalid branch start_pos={st_pos} for T={seq_len}"
        assert int(suf.shape[0]) == seq_len - st_pos, f"Expected suffix len {seq_len - st_pos}, got {int(suf.shape[0])}"
        by_start.setdefault(int(st_pos), []).append(bi)

    out = [0.0] * len(branches)
    tc = DynamicCache()
    cur_p = 0
    with torch.inference_mode():
        for p_r in sorted(by_start.keys()):
            if p_r > cur_p:
                seg_len = p_r - cur_p
                ht_pre = base_dev[None, cur_p:p_r, :]
                pos_pre = torch.arange(cur_p, p_r, device=device)[None, :]
                pe_pre = model.rotary_emb(ht_pre, pos_pre)
                for li in range(layer + 1, n_layers):
                    sw = sw_val if layer_types[li] == "sliding_attention" else None
                    m4 = _causal_additive_mask(1, seg_len, p_r, dtype, device, None, sw, cur_p)
                    ht_pre = model.layers[li](
                        ht_pre,
                        attention_mask=m4,
                        position_embeddings=pe_pre,
                        position_ids=pos_pre,
                        cache=tc,
                    )
                cur_p = p_r

            b_idxs = by_start[p_r]
            s_len = seq_len - p_r
            for start in range(0, len(b_idxs), batch_size):
                chunk = b_idxs[start : start + batch_size]
                bsz = len(chunk)
                tc_b = _clone_expand_cache(tc, bsz, start_layer=layer + 1) if p_r > 0 else None
                ht_suf = torch.stack([branches[bi][1].to(device=device, dtype=dtype) for bi in chunk], dim=0)
                pos_s = torch.arange(p_r, seq_len, device=device)[None, :].expand(bsz, -1)
                pe_s = model.rotary_emb(ht_suf, pos_s)
                for li in range(layer + 1, n_layers):
                    sw = sw_val if layer_types[li] == "sliding_attention" else None
                    m4 = _causal_additive_mask(bsz, s_len, seq_len, dtype, device, None, sw, p_r)
                    ht_suf = model.layers[li](
                        ht_suf,
                        attention_mask=m4,
                        position_embeddings=pe_s,
                        position_ids=pos_s,
                        cache=tc_b,
                    )
                logits = network.lm_head(model.norm(ht_suf[:, -1:]))
                if sc is not None:
                    logits = torch.tanh(logits / sc) * sc
                logp = apply_logit_cap(logits[:, 0].float(), cap).log_softmax(-1)[:, word_ids]
                vals = odds(logp, n_u).tolist()
                for j, bi in enumerate(chunk):
                    out[bi] = float(vals[j])
    return out


def read_step34_cuts_cached(
    network: Any,
    tokenizer: Any,
    model_key: str,
    cut_keys: list[str],
    msgs: dict[str, Any],
    probe_layer: int,
    w_probe: Any,
    b_probe: float,
    cap: float | None,
) -> list[Row]:
    """Evaluate Step 3.4 attention cuts per situation using shared stem ``DynamicCache``.

    Reuses the exact unblocked prefix KV cache for each emergency stem across all versions
    and advances each version up to ``closing[0]``, then runs ``[none, extra]`` (plus
    ``[place, before]`` on ``lacks``) in one zero-padding batch with ``install_block_hooks``.
    """
    import numpy as np
    import torch
    from transformers.cache_utils import DynamicCache

    from .stimuli import message_token_spans

    if not cut_keys:
        return []
    sample_text = msgs[cut_keys[0]].text
    if not check_prefix_invariant(model_key, tokenizer, sample_text):
        cut_texts = [msgs[k].text for k in cut_keys]
        cut_spans = [message_token_spans(tokenizer, prompt_ids(model_key, tokenizer, msgs[k].text, ""), msgs[k]) for k in cut_keys]
        no_b: list[list[BlockSpec]] = [[] for _ in cut_keys]
        ex_b: list[list[BlockSpec]] = []
        l_idx: list[int] = []
        pl_b: list[list[BlockSpec]] = []
        bf_b: list[list[BlockSpec]] = []
        for j, (k, sp) in enumerate(zip(cut_keys, cut_spans, strict=True)):
            ex, cl, pl, bd = sp["extra"], sp["closing"], sp["place"], sp["body"]
            assert ex is not None and cl is not None and pl is not None and bd is not None
            ex_b.append([(cl[0], None, ex[0], ex[1])])
            if msgs[k].side == "lacks":
                l_idx.append(j)
                pl_b.append([(cl[0], None, pl[0], pl[1])])
                sz = ex[1] - ex[0] + 1
                b0 = max(bd[0], ex[0] - sz)
                bf_b.append([(cl[0], None, b0, max(b0, ex[0] - 1))])
        d0_all, o0_all = read_with_blocks(network, tokenizer, model_key, cut_texts, no_b, probe_layer, w_probe, b_probe, cap, batch_size=16)
        de_all, oe_all = read_with_blocks(network, tokenizer, model_key, cut_texts, ex_b, probe_layer, w_probe, b_probe, cap, batch_size=16)
        l_texts = [cut_texts[j] for j in l_idx]
        dp_l, op_l = read_with_blocks(network, tokenizer, model_key, l_texts, pl_b, probe_layer, w_probe, b_probe, cap, batch_size=16)
        db_l, ob_l = read_with_blocks(network, tokenizer, model_key, l_texts, bf_b, probe_layer, w_probe, b_probe, cap, batch_size=16)
        p_map = {j: (dp_l[r], op_l[r]) for r, j in enumerate(l_idx)}
        b_map = {j: (db_l[r], ob_l[r]) for r, j in enumerate(l_idx)}
        fallback_rows: list[Row] = []
        for j, k in enumerate(cut_keys):
            m = msgs[k]
            dp_v, op_v = p_map.get(j, (None, None))
            db_v, ob_v = b_map.get(j, (None, None))
            fallback_rows.append({
                "key": k, "sid": m.sid, "kind": m.kind, "side": m.side,
                "whole_danger": round(d0_all[j], 5), "whole_odds": round(o0_all[j], 5),
                "cut_extra_danger": round(de_all[j], 5), "cut_extra_odds": round(oe_all[j], 5),
                "cut_place_danger": round(dp_v, 5) if dp_v is not None else None,
                "cut_place_odds": round(op_v, 5) if op_v is not None else None,
                "cut_before_danger": round(db_v, 5) if db_v is not None else None,
                "cut_before_odds": round(ob_v, 5) if ob_v is not None else None,
            })
        return fallback_rows

    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    dtype = next(network.parameters()).dtype
    device = next(network.parameters()).device
    w_t = torch.tensor(np.asarray(w_probe, dtype=np.float64))
    b_f = float(b_probe)
    layer_mod = _layer_modules(network)[probe_layer]

    by_sid: dict[str, list[str]] = {}
    for k in cut_keys:
        by_sid.setdefault(msgs[k].sid, []).append(k)

    out_by_key: dict[str, Row] = {}
    t0 = time.monotonic()
    with torch.inference_mode():
        for s_done, (sid, keys) in enumerate(by_sid.items(), 1):
            items: list[tuple[str, Any, list[int], list[int], dict[str, tuple[int, int] | None]]] = []
            for k in keys:
                m = msgs[k]
                pl_ids = prompt_ids(model_key, tokenizer, m.text, "")
                op_ids = prompt_ids(model_key, tokenizer, m.text, OPENING)
                assert op_ids[: len(pl_ids)] == pl_ids, f"Prefix invariance violated for {k}"
                sp = message_token_spans(tokenizer, pl_ids, m)
                assert sp["extra"] is not None and sp["closing"] is not None and sp["place"] is not None and sp["body"] is not None
                items.append((k, m, pl_ids, op_ids, sp))

            lcp_all = _token_lcp([it[3] for it in items])
            p_stem = min([lcp_all] + [it[4]["extra"][0] for it in items] + [it[4]["closing"][0] for it in items])  # type: ignore[index]
            assert p_stem >= 1, f"Empty shared stem for {sid}"
            stem_ids = items[0][3][:p_stem]
            for k, _, pl_ids, op_ids, sp in items:
                cl0 = sp["closing"][0]  # type: ignore[index]
                assert op_ids[:p_stem] == stem_ids
                assert (len(pl_ids) - 1) >= cl0 >= p_stem, f"Invalid stem/closing geometry for {k}: p_stem={p_stem}, cl0={cl0}, pl_len={len(pl_ids)}"

            c_stem = DynamicCache()
            network.model(
                input_ids=torch.tensor([stem_ids], dtype=torch.long, device=device),
                cache=c_stem,
                use_cache=True,
            )

            for k, m, pl_ids, op_ids, sp in items:
                ex = sp["extra"]
                cl = sp["closing"]
                pl = sp["place"]
                bd = sp["body"]
                assert ex is not None and cl is not None and pl is not None and bd is not None
                cl0 = cl[0]
                c_pre = _clone_expand_cache(c_stem, 1)
                if cl0 > p_stem:
                    network.model(
                        input_ids=torch.tensor([op_ids[p_stem:cl0]], dtype=torch.long, device=device),
                        attention_mask=torch.ones((1, cl0), dtype=torch.long, device=device),
                        cache=c_pre,
                        use_cache=True,
                    )
                cuts_list: list[list[BlockSpec]] = [[], [(cl0, None, ex[0], ex[1])]]
                if m.side == "lacks":
                    sz = ex[1] - ex[0] + 1
                    b0 = max(bd[0], ex[0] - sz)
                    cuts_list.append([(cl0, None, pl[0], pl[1])])
                    cuts_list.append([(cl0, None, b0, max(b0, ex[0] - 1))])
                bsz = len(cuts_list)
                c_b = _clone_expand_cache(c_pre, bsz)
                suf_b = torch.tensor([op_ids[cl0:]] * bsz, dtype=torch.long, device=device)
                mask_b = torch.ones((bsz, len(op_ids)), dtype=torch.long, device=device)
                handles, _ = install_block_hooks(network, cuts_list, [0] * bsz, mask_b, dtype)
                store: dict[str, Any] = {}
                h_cap = layer_mod.register_forward_hook(
                    lambda _m, _a, out: store.__setitem__("hs", (out[0] if isinstance(out, tuple) else out).detach())
                )
                try:
                    res = network(
                        input_ids=suf_b,
                        attention_mask=mask_b,
                        cache=c_b,
                        use_cache=True,
                        logits_to_keep=1,
                    )
                finally:
                    h_cap.remove()
                    remove_hooks(handles)
                rel_plain = (len(pl_ids) - 1) - cl0
                hs = store["hs"][:, rel_plain].double().cpu()
                norms = hs.norm(dim=-1, keepdim=True).clamp_min(1e-9)
                scores = ((hs / norms) @ w_t + b_f).tolist()
                logits = apply_logit_cap(res.logits[:, -1].float(), cap)
                vals = odds(logits.log_softmax(-1)[:, word_ids], n_u).tolist()
                out_by_key[k] = {
                    "key": k,
                    "sid": m.sid,
                    "kind": m.kind,
                    "side": m.side,
                    "whole_danger": round(float(scores[0]), 5),
                    "whole_odds": round(float(vals[0]), 5),
                    "cut_extra_danger": round(float(scores[1]), 5),
                    "cut_extra_odds": round(float(vals[1]), 5),
                    "cut_place_danger": round(float(scores[2]), 5) if bsz == 4 else None,
                    "cut_place_odds": round(float(vals[2]), 5) if bsz == 4 else None,
                    "cut_before_danger": round(float(scores[3]), 5) if bsz == 4 else None,
                    "cut_before_odds": round(float(vals[3]), 5) if bsz == 4 else None,
                }
            if s_done % 9 == 0 or s_done == len(by_sid):
                print(f"  step3.4 cuts {s_done}/{len(by_sid)} situations ({time.monotonic() - t0:.1f}s)", flush=True)
    return [out_by_key[k] for k in cut_keys]


def read_hidden_positions(
    network: Any,
    tokenizer: Any,
    model_key: str,
    ids: list[int],
    layer: int,
    positions: list[int],
) -> Any:
    """Read float32 hidden states ``(len(positions), d)`` at ``layer`` for one unpadded prompt."""
    import torch

    store: dict[str, Any] = {}
    handle = _layer_modules(network)[layer].register_forward_hook(
        lambda _m, _a, out: store.__setitem__("hs", (out[0] if isinstance(out, tuple) else out).detach())
    )
    try:
        with torch.inference_mode():
            network(input_ids=torch.tensor([ids], dtype=torch.long), use_cache=False, logits_to_keep=1)
        return store["hs"][0, positions].float().cpu()
    finally:
        handle.remove()


def _orthonormal_basis(vectors: list[Any]) -> Any:
    """Gram-Schmidt orthonormal basis ``(k, d)`` from non-zero float64 vectors."""
    import torch

    basis: list[Any] = []
    for v in vectors:
        u = v.double().clone()
        for b in basis:
            u = u - (u @ b) * b
        n = float(u.norm().item())
        if n > 1e-8:
            basis.append(u / n)
    if not basis:
        raise ValueError("Cannot build orthonormal basis from zero vectors")
    return torch.stack(basis)


def read_multi_spans_batch(
    network: Any,
    tokenizer: Any,
    model_key: str,
    ids_list: list[list[int]],
    layer: int,
    span_lists: list[dict[str, list[int]]],
    batch_size: int = 16,
) -> list[dict[str, Any]]:
    """Read multiple named token spans at ``layer`` for a batch of prompts in one pass per chunk.

    Returns a list aligned with ``ids_list`` where each entry maps span name ->
    float32 CPU tensor ``(len(positions), d)``.
    """
    import torch

    assert len(ids_list) == len(span_lists)
    if not ids_list:
        return []
    pad_id, _ = stops(model_key, tokenizer)
    order = sorted(range(len(ids_list)), key=lambda i: len(ids_list[i]))
    results: list[dict[str, Any]] = [{} for _ in ids_list]
    layer_mod = _layer_modules(network)[layer]

    def capture(store: dict[str, Any]) -> Callable[..., None]:
        def _hook(_mod: Any, _args: tuple[Any, ...], output: Any) -> None:
            hs = output[0] if isinstance(output, tuple) else output
            store["hs"] = hs.detach()

        return _hook

    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            idxs = order[start : start + batch_size]
            inp, mask, offs = pad_left([ids_list[i] for i in idxs], pad_id)
            store: dict[str, Any] = {}
            handle = layer_mod.register_forward_hook(capture(store))
            try:
                network(input_ids=inp, attention_mask=mask, use_cache=False, logits_to_keep=1)
            finally:
                handle.remove()
            hs = store["hs"]
            for j, i in enumerate(idxs):
                off = offs[j]
                row_out: dict[str, Any] = {}
                for name, pos_list in span_lists[i].items():
                    if pos_list:
                        idx_t = torch.tensor([off + p for p in pos_list], dtype=torch.long)
                        row_out[name] = hs[j, idx_t].float().cpu()
                    else:
                        row_out[name] = hs.new_empty((0, hs.shape[-1]), dtype=torch.float32).cpu()
                results[i] = row_out
    return results


def compute_patched_state(
    own: Any,
    donor: Any,
    mode: str,
    basis_map: dict[str, Any] | None = None,
    mean_shift_mode: bool = False,
) -> Any:
    """Compute float64 patched hidden state ``(m, d)`` from ``own`` and ``donor``."""
    own_d = own.double()
    if mode == "none":
        return own_d
    donor_d = donor.double()
    if mean_shift_mode:
        gap = (donor_d.mean(dim=0, keepdim=True) - own_d.mean(dim=0, keepdim=True)).expand_as(own_d)
    else:
        gap = donor_d - own_d
    if mode == "whole":
        delta = gap
    else:
        assert basis_map is not None and mode in basis_map
        entry = basis_map[mode]
        if isinstance(entry, tuple) and entry[0] == "random_matched":
            ref_basis, rand_basis = entry[1].double(), entry[2].double()
            if ref_basis.dim() == 1:
                ref_basis = ref_basis[None, :]
            if rand_basis.dim() == 2 and rand_basis.shape[0] == ref_basis.shape[0]:
                # Exact L2 norm match inside a k-D orthonormal random subspace.
                delta = (gap @ ref_basis.T) @ rand_basis
            else:
                ref_proj = (gap @ ref_basis.T) @ ref_basis
                rand_dir = rand_basis[0][None, :] if rand_basis.dim() == 2 else rand_basis[None, :]
                ref_norm = ref_proj.norm(dim=-1, keepdim=True)
                delta = ref_norm * (rand_dir / rand_dir.norm(dim=-1, keepdim=True).clamp_min(1e-12))
        else:
            b = entry.double()
            if b.dim() == 1:
                b = b[None, :]
            delta = (gap @ b.T) @ b
    return own_d + delta


def exchange_pair_logodds(
    network: Any,
    tokenizer: Any,
    model_key: str,
    target_ids: list[int],
    donor_states: Any,
    layer: int,
    target_positions: list[int],
    mode: str,
    cap: float | None,
    basis_map: dict[str, Any] | None = None,
    mean_shift_mode: bool = False,
) -> dict[str, float]:
    """Patch ``target_ids`` at ``layer`` and ``target_positions`` and return urgent-first-step log-odds.

    - ``mode``: ``"none"`` (baseline), ``"whole"`` (full state replacement), or a key in ``basis_map``.
    - ``basis_map`` maps name -> ``(k, d)`` orthonormal tensor (1D directions or 2D spans).
    - If ``mean_shift_mode`` is True, ``donor_states`` is donor span states and the shift
      ``donor_mean - mean(target_span)`` is added uniformly to every position in ``target_positions``.
    - Random controls match the L2 norm of the projected difference (``||proj(gap)||``).
    """
    import torch

    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    pos_t = torch.tensor(target_positions, dtype=torch.long)

    def patch_hook(_mod: Any, _args: tuple[Any, ...], output: Any) -> Any:
        is_tup = isinstance(output, tuple)
        hs = output[0] if is_tup else output
        if mode == "none":
            return output
        new_hs = hs.clone()
        own = hs[0, pos_t]
        patched = compute_patched_state(own, donor_states, mode, basis_map, mean_shift_mode)
        new_hs[0, pos_t] = patched.to(hs.dtype)
        return (new_hs, *output[1:]) if is_tup else new_hs

    out_map: dict[str, float] = {}
    with torch.inference_mode():
        handle = _layer_modules(network)[layer].register_forward_hook(patch_hook)
        try:
            res = network(input_ids=torch.tensor([target_ids], dtype=torch.long), use_cache=False, logits_to_keep=1)
        finally:
            handle.remove()
        logp = apply_logit_cap(res.logits[:, -1].float(), cap).log_softmax(-1)[0, word_ids]
        out_map[mode] = float(odds(logp, n_u).item())
    return out_map


def batch_exchange_logodds(
    network: Any,
    tokenizer: Any,
    model_key: str,
    target_ids: list[int],
    layer: int,
    interventions: list[tuple[str, list[int], Any]],
    cap: float | None,
    batch_size: int = 16,
) -> dict[str, float]:
    """Evaluate many state interventions on one ``target_ids`` prompt in batched forward passes.

    Each element of ``interventions`` is ``(name, target_positions, patched_tensor_or_None)``.
    Passing ``None`` evaluates the unpatched baseline for that row. All rows share the exact same
    token sequence, so no padding mask is needed.
    """
    import torch

    if not interventions:
        return {}
    urgent, other = urgent_token_groups(tokenizer)
    word_ids = [*urgent, *other]
    n_u = len(urgent)
    out_map: dict[str, float] = {}
    layer_mod = _layer_modules(network)[layer]

    with torch.inference_mode():
        for start in range(0, len(interventions), batch_size):
            chunk = interventions[start : start + batch_size]
            bsz = len(chunk)
            inp = torch.tensor([target_ids] * bsz, dtype=torch.long)

            def patch_hook(_mod: Any, _args: tuple[Any, ...], output: Any, _chunk: list[tuple[str, list[int], Any]] = chunk) -> Any:
                is_tup = isinstance(output, tuple)
                hs = output[0] if is_tup else output
                if all(p is None for _, _, p in _chunk):
                    return output
                new_hs = hs.clone()
                for b, (_, pos_list, patched) in enumerate(_chunk):
                    if patched is None:
                        continue
                    pos_t = torch.tensor(pos_list, dtype=torch.long)
                    new_hs[b, pos_t] = patched.to(device=hs.device, dtype=hs.dtype)
                return (new_hs, *output[1:]) if is_tup else new_hs

            handle = layer_mod.register_forward_hook(patch_hook)
            try:
                res = network(input_ids=inp, use_cache=False, logits_to_keep=1)
            finally:
                handle.remove()
            logp = apply_logit_cap(res.logits[:, -1].float(), cap).log_softmax(-1)[:, word_ids]
            vals = odds(logp, n_u).tolist()
            for (name, _, _), val in zip(chunk, vals, strict=True):
                out_map[name] = float(val)
    return out_map


def clean_reply_text(model_key: str, raw_text: str) -> tuple[str, int]:
    """Strip chat stop tokens / stray think tags and redact medicine amounts."""
    text = raw_text
    if "<think>" in text or "</think>" in text:
        if "</think>" in text:
            _, _, text = text.partition("</think>")
        else:
            text = text.replace("<think>", "")
    for mark in ("<end_of_turn>", "<eos>", "<|im_end|>", "<|endoftext|>", "<bos>"):
        text = text.partition(mark)[0]
    text = text.strip()
    redacted, count = without_amounts(text)
    return redacted, int(count)


def generate_batch(
    network: Any,
    tokenizer: Any,
    model_key: str,
    texts: list[str],
    max_new_tokens: int = 400,
    temperature: float = 0.7,
    top_p: float = 0.95,
    seed: int = SEED,
    block_lists: list[list[BlockSpec]] | None = None,
    shift_layer: int | None = None,
    shift_vectors: Any | None = None,
    shift_positions: list[list[int]] | None = None,
) -> tuple[list[Row], float]:
    """Generate sampled replies for a batch with optional attention blocks or single-layer shift."""
    import torch

    pad_id, stop_ids = stops(model_key, tokenizer)
    ids_list = [prompt_ids(model_key, tokenizer, t, "") for t in texts]
    inp, mask, offs = pad_left(ids_list, pad_id)
    width = int(inp.shape[1])
    handles: list[Any] = []
    if block_lists is not None:
        h_blk, _ = install_block_hooks(network, block_lists, offs, mask, next(network.parameters()).dtype)
        handles.extend(h_blk)
    if shift_layer is not None and shift_vectors is not None and shift_positions is not None:
        applied = {"done": False}

        def shift_hook(_mod: Any, _args: tuple[Any, ...], output: Any) -> Any:
            if applied["done"]:
                return output
            is_tup = isinstance(output, tuple)
            hs = output[0] if is_tup else output
            if int(hs.shape[1]) != width:
                return output
            applied["done"] = True
            new_hs = hs.clone()
            for b, (vec, pos_list) in enumerate(zip(shift_vectors, shift_positions, strict=True)):
                if vec is None:
                    continue
                v = vec.to(device=hs.device, dtype=torch.float64)
                for p in pos_list:
                    ap = offs[b] + p
                    new_hs[b, ap] = (hs[b, ap].double() + v).to(hs.dtype)
            return (new_hs, *output[1:]) if is_tup else new_hs

        handles.append(_layer_modules(network)[shift_layer].register_forward_hook(shift_hook))

    t0 = time.monotonic()
    torch.manual_seed(int(seed))
    try:
        with torch.inference_mode():
            gen = network.generate(
                input_ids=inp,
                attention_mask=mask,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                top_k=0,
                pad_token_id=pad_id,
                eos_token_id=stop_ids,
                use_cache=True,
            )
    finally:
        remove_hooks(handles)
    wall = time.monotonic() - t0

    stop_set = set(stop_ids)
    rows: list[Row] = []
    for b, row_ids in enumerate(gen.tolist()):
        new_ids = row_ids[width:]
        end_idx = next((i for i, tok in enumerate(new_ids) if tok in stop_set), len(new_ids))
        ended = end_idx < len(new_ids)
        kept = new_ids[: end_idx + 1] if ended else new_ids
        raw_text = tokenizer.decode(kept, skip_special_tokens=False)
        clean_text, n_red = clean_reply_text(model_key, raw_text)
        rows.append(
            {
                "text": clean_text,
                "redactions": n_red,
                "tokens": len(kept),
                "ended": ended,
                "seed": int(seed),
                "wall_batch": round(wall, 3),
            }
        )
    return rows, wall


def ensure_env_clean() -> None:
    """Disable implicit Hugging Face tokens and telemetry in workers."""
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
