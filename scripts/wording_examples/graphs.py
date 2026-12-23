"""Attribution graphs with circuit-tracer: which learned features push the next word.

The library replaces each feed-forward block by a public set of sparse features
(Gemma Scope transcoders) plus an error term that holds whatever the features miss.
For one sentence the graph gives the push of every feature, error term and input
token on one number: the logit of the care word minus the logit of the other word.
"""

from __future__ import annotations

import gc
import importlib.metadata
import os
import time
from pathlib import Path
from typing import Any

from . import DATA, Row, read, write
from .examples import load, sentence
from .models import SOURCES

SET = ("mntss/gemma-scope-transcoders", "9250a2d4860ce5ed5c96c14d5882b7d8162809a3")
WEIGHTS = ("google/gemma-scope-2b-pt-transcoders", "50eec2f25c60545a9a74c1c3a26a0afdd0b4b872")


def transcoders(folder: Path) -> tuple[Any, list[str]]:
    """Copy the public files into the library's own format, so that it can read them in parts."""
    import torch
    import yaml
    from circuit_tracer.transcoder.single_layer_transcoder import load_gemma_scope_transcoder, load_transcoder_set
    from huggingface_hub import hf_hub_download

    config = yaml.safe_load(Path(hf_hub_download(SET[0], "config.yaml", revision=SET[1], token=False)).read_text())
    folder.mkdir(parents=True, exist_ok=True)
    names, paths = [], {}
    for layer, uri in enumerate(config["transcoders"]):
        repo, name = "/".join(uri.removeprefix("hf://").split("/")[:2]), "/".join(uri.removeprefix("hf://").split("/")[2:])
        if repo.split("@")[0] != WEIGHTS[0]:
            raise ValueError(f"Unexpected source {uri}")
        name = name.split("@")[0]
        source = hf_hub_download(WEIGHTS[0], name, revision=WEIGHTS[1], token=False)
        paths[layer] = str(folder / f"{layer}.safetensors")
        load_gemma_scope_transcoder(source, layer, device=torch.device("cpu")).to_safetensors(paths[layer])
        os.remove(os.path.realpath(source))
        names.append(name)
        gc.collect()
    return load_transcoder_set(paths, scan_name="gemmascope-transcoder-16k", feature_input_hook=config["feature_input_hook"],
                               feature_output_hook=config["feature_output_hook"], device=torch.device("cpu"),
                               dtype=torch.float32, lazy_encoder=True, lazy_decoder=True), names


def replacement(coders: Any) -> tuple[Any, Any]:
    import torch
    from circuit_tracer import ReplacementModel
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    repo, commit = SOURCES["gemma-2-2b"]
    path = snapshot_download(repo, revision=commit, token=False, allow_patterns=["*.json", "*.safetensors", "*.model"])
    tokenizer = AutoTokenizer.from_pretrained(path)
    net = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, use_safetensors=True)
    model = ReplacementModel.from_pretrained_and_transcoders(
        "gemma-2-2b", coders, device=torch.device("cpu"), dtype=torch.float32, hf_model=net, tokenizer=tokenizer)
    del net
    gc.collect()
    return model, tokenizer


def pushes(matrix: Any, activations: Any) -> tuple[Any, Any]:
    """Direct and total push of every node on the single target, with signs.

    matrix[t, s] is what node s adds to node t. A feature passes a change on in
    proportion to its activation, so the total push follows every path:
    total[s] = direct[s] + sum over features t of total[t] * matrix[t, s] / activation[t].
    """
    count = len(activations)
    direct = matrix[-1].clone()
    inner = matrix[:count] / activations[:, None]
    total, step = direct.clone(), direct.clone()
    for _ in range(200):
        step = step[:count] @ inner
        if not step.any():
            return direct, total
        total += step
    raise RuntimeError("The graph has a loop")


def explain(graph: Any, keep: int = 60) -> Row:
    """Reduce a graph to its scores, its strongest features and the share that runs through error terms."""
    from circuit_tracer.graph import compute_graph_scores, prune_graph

    tokens, layers = len(graph.input_tokens), graph.cfg.n_layers
    chosen = graph.active_features[graph.selected_features]
    values = graph.activation_values[graph.selected_features].float()
    matrix = graph.adjacency_matrix.float()
    count = len(chosen)
    direct, total = pushes(matrix, values)
    errors = slice(count, count + layers * tokens)
    inputs = slice(count + layers * tokens, count + layers * tokens + tokens)
    replacement_score, completeness = compute_graph_scores(graph)
    order = total[:count].abs().argsort(descending=True)[:keep].tolist()
    inner = matrix[order][:, order] / values[order][:, None]
    size = {k: float(total[s].abs().sum()) for k, s in dict(errors=errors, tokens=inputs).items()}
    near = {k: float(direct[s].abs().sum()) for k, s in dict(features=slice(0, count), errors=errors, tokens=inputs).items()}
    by_layer = total[errors].reshape(layers, tokens)
    return dict(
        active=len(graph.active_features), included=count, replacement_score=round(replacement_score, 4),
        completeness_score=round(completeness, 4), kept_after_pruning=int(prune_graph(graph).node_mask[:count].sum()),
        error_share_of_total_push=round(size["errors"] / (size["errors"] + size["tokens"]), 4),
        error_share_of_direct_push=round(near["errors"] / sum(near.values()), 4),
        signed=dict(features_direct=round(float(direct[:count].sum()), 4), errors_total=round(float(total[errors].sum()), 4),
                    tokens_total=round(float(total[inputs].sum()), 4), errors_direct=round(float(direct[errors].sum()), 4)),
        token_push=[round(float(v), 4) for v in total[inputs]],
        error_push_by_position=[round(float(v), 4) for v in by_layer.sum(0)],
        # Each row: layer, position, feature, activation, direct push, total push.
        features=[[*map(int, chosen[i]), round(float(values[i]), 3), round(float(direct[i]), 4), round(float(total[i]), 4)] for i in order],
        edges=[[a, b, round(float(inner[a, b] * total[order[a]]), 4)] for a in range(len(order)) for b in range(len(order))
               if abs(float(inner[a, b] * total[order[a]])) >= 0.02])


def sparse(matrix: Any, most: int) -> Row:
    """The strongest entries of a push matrix, and the share of the total strength that they hold."""
    size = matrix.abs().flatten()
    count = min(most, int((size > 0).sum()))
    strong, place = size.topk(count)
    return dict(row=(place // matrix.shape[1]).numpy().astype("uint16"), column=(place % matrix.shape[1]).numpy().astype("uint16"),
                push=matrix.flatten()[place].half().numpy(), kept=float(strong.sum() / size.sum()) if count else 1.0)


def words(args: Row) -> Row:
    """One graph per sentence with one target for every listed next word, saved with its strongest links.

    Rows of the saved links are the receiving nodes and columns the sending nodes. Order of nodes:
    features, error terms (layer by layer, position by position), input pieces, target words.
    """
    import numpy as np
    import torch
    from circuit_tracer import attribute

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    plan = read(DATA / args["words"])
    coders, names = transcoders(output.parent / "transcoders")
    model, tokenizer = replacement(coders)
    done: list[str] = []
    slowest = 0.0
    for item in plan["sentences"]:
        clock = time.time()
        if clock + slowest > stop:
            print("no time left for", item["id"], flush=True)
            break
        ids = tokenizer(item["text"], return_tensors="pt")["input_ids"][0]
        with torch.no_grad():
            logp = model(ids[None])[0, -1].float().log_softmax(-1)
        graph = attribute(ids, model, attribution_targets=plan["targets"], batch_size=args.get("batch", 32),
                          max_feature_nodes=args.get("features", 6000), verbose=False)
        matrix = graph.adjacency_matrix.float()
        links = sparse(matrix, args.get("links", 1_000_000))
        chosen = graph.active_features[graph.selected_features].short().numpy()
        value = graph.activation_values[graph.selected_features].float().numpy()
        targets = [t.token_str for t in graph.logit_targets]
        np.savez_compressed(output / f"{args['label']}-{item['id']}-links.npz", features=chosen, values=value,
                            row=links["row"], column=links["column"], push=links["push"])
        write(output / f"{args['label']}-{item['id']}.json", dict(
            meta=args["meta"], text=item["text"], pieces=[tokenizer.decode([i]) for i in ids.tolist()],
            targets=[[w, round(float(p), 6)] for w, p in zip(targets, graph.logit_probabilities.tolist())],
            top=[[tokenizer.decode([int(i)]), round(float(p), 5)] for p, i in zip(*[x.tolist() for x in logp.exp().topk(12)])],
            nodes=dict(features=len(chosen), layers=graph.cfg.n_layers, pieces=len(ids), targets=len(targets), active=len(graph.active_features)),
            links=dict(saved=len(links["row"]), share_of_strength=round(links["kept"], 4)),
            transcoders=dict(set=SET, weights=WEIGHTS, files=names), seconds=round(time.time() - clock)), indent=None)
        done.append(item["id"])
        slowest = max(slowest, 1.15 * (time.time() - clock))
        print(item["id"], round(time.time() - clock), "s", len(chosen), "of", len(graph.active_features), round(links["kept"], 3), flush=True)
        del graph, matrix
        gc.collect()
    return dict(finished=done, asked=[s["id"] for s in plan["sentences"]])


def run(args: Row) -> Row:
    if "words" in args:
        return words(args)
    import numpy as np
    import torch
    from circuit_tracer import attribute

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    clock = time.time()
    coders, names = transcoders(output.parent / "transcoders")
    model, tokenizer = replacement(coders)
    print("ready", round(time.time() - clock), "s", flush=True)
    versions = {p: importlib.metadata.version(p) for p in ("circuit-tracer", "transformer-lens", "torch", "transformers")}
    slowest, done = 0.0, []
    for item in args["graphs"]:
        name, side = item.split("/")
        example = load([name])[0]
        clock = time.time()
        if clock + slowest > stop:
            print("no time left for", item, flush=True)
            break
        text = sentence(example, side)
        ids = tokenizer(text, return_tensors="pt")["input_ids"][0]
        care, other = (tokenizer(example[k][0], add_special_tokens=False)["input_ids"] for k in ("care", "other"))
        if len(care) != 1 or len(other) != 1:
            raise ValueError("Each target must be one token")
        table = model.unembed.W_U
        target = (f"{example['care'][0]} minus {example['other'][0]}", 1.0, (table[:, care[0]] - table[:, other[0]]).detach())
        with torch.no_grad():
            logits = model(ids[None])[0, -1].float()
        graph = attribute(ids, model, attribution_targets=[target], batch_size=args.get("batch", 32),
                          max_feature_nodes=args.get("features", 4096), verbose=False)
        logp = logits.log_softmax(-1)
        result = explain(graph)
        write(output / f"graph-{name}-{side}.json", dict(
            meta=args["meta"], text=text, pieces=[tokenizer.decode([i]) for i in ids.tolist()], target=target[0],
            log_odds=round(float(logp[care[0]] - logp[other[0]]), 5), logit_difference=round(float(logits[care[0]] - logits[other[0]]), 5),
            top=[[tokenizer.decode([int(i)]), round(float(p), 5)] for p, i in zip(*[x.tolist() for x in logp.exp().topk(5)])],
            transcoders=dict(set=SET, weights=WEIGHTS, files=names), versions=versions, seconds=round(time.time() - clock), **result), indent=None)
        active, value = graph.active_features.short().numpy(), graph.activation_values.half().numpy()
        np.savez_compressed(output / f"graph-{name}-{side}-active.npz", features=active, values=value)
        done.append(item)
        slowest = max(slowest, 1.15 * (time.time() - clock))
        print(item, round(time.time() - clock), "s", result["included"], "of", result["active"], result["error_share_of_total_push"], flush=True)
        del graph
        gc.collect()
    return dict(finished=done, asked=args["graphs"])
