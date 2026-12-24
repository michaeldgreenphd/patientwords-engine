# Do the worked examples depend on the package versions?

Exploratory robustness check, 2026-12-24. The measurement code of the worked examples (commit `e7c8ea90`) and
of the condition test (commit `19b242f1`) runs again on free GitHub runners under two sets of versions. Nothing
in `trace_out/` or in the published files changes, and the pins of the repository stay as they are.

| | transformers | torch | numpy | circuit-tracer | transformer-lens (graphs) |
|---|---|---|---|---|---|
| old: the pins used for the examples | 5.14.1 | 2.13.0 | 2.4.6 | 0.5.5 | 3.5.1 |
| new: the newest releases on 2026-12-24 | 5.27.1 | 2.16.0 | 2.5.5 | 0.5.5 | 3.9.0 |

circuit-tracer 0.5.5 does not accept transformer-lens 4, so 3.9.0 is the newest that a graph can use.

**One file is replaced in the new environment.** transformers 5.27.1 records no commit on a loaded model, and
`load_pinned` then refused every load. This branch's `scripts/logits_eval.py` reads the commit from the cached
snapshot path instead and still refuses any other commit. The rest of the measured code is untouched.

**How it is compared.** `python -m scripts.version_check.compare PAPER_CHECKOUT WORK_DIR` puts the rerun files in
the place of the committed ones, reduces them with the examples' own code, and compares every value. Without a
rerun it gives the committed files back exactly. `data/exploratory/version_check/comparison.json` holds the result.

## Result

Interim, 2026-12-24: full replies and two graph pairs are still running. Counts are over the 413 reported values
that come from a rerun measurement (next words, repairs, copies between sentences, lens and layer readings, graphs).

| | old versions | new versions |
|---|---|---|
| same as reported, at the printed precision | 413 | 387 |
| different | 0 | 26 |

- 25 of the 26 differences are in the last printed digits (largest: a copied share, 5.31 to 5.38).
- One count changes. Naming the condition puts a care word back in first place in five of five examples in
  Gemma-2-2B-it under the old versions and in four under the new ones. After the stroke signs " ER" and " doctor"
  are nearly tied (0.287 and 0.299 under the new versions).
- No verdict of the method grid changes in either environment.
- One claim about single features could not be compared, because its array files are not kept as artifacts.
- Values from stored exports, hosted readings and readers' codes cannot change with these packages.

The 26 are small changes in CPU arithmetic between library releases, not a correction: neither column is more
right than the other. Reported values keep the old versions.

### The patching lane

`scripts/activation_patch.py` ran on three pairs in Qwen3-1.7B (half precision, `bfloat16`) under transformer-lens
3.5.1 and 3.9.0. The recovered shares move more than the values above, which were computed in full precision: by
0.18 at most, and by a median of 0.045, 0.016 and 0.0003 in the three pairs. The pattern stays: 1 of 588 cells
crosses a share of one half. A share from this lane should therefore not be read closer than about 0.2 in a pair
whose two probabilities are near each other (0.32 and 0.10 in the first pair). transformer-lens 4 has no
`HookedTransformer`, so the lane cannot move to it without being rewritten.
