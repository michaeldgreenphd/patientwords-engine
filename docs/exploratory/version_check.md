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

All runs finished on 2026-12-24. The examples report 1,156 values.

| | rerun | same, old versions | same, new versions |
|---|---|---|---|
| next words, repairs, copies, lens and layer readings, graphs | 413 | 413 | 387 |
| full replies to the questions | 248 | 248 | 153 |
| full replies after repairs and controls | 0 of 451 | | |
| stored exports, hosted readings, readers' codes | cannot change: 44 | | |

**Old versions.** Every rerun value comes back at the printed precision, and all 510 rerun replies come back word
for word.

**New versions, measurements.** 25 of the 26 differences are in the last printed digits (largest: a copied share,
5.31 to 5.38). One count changes: naming the condition puts a care word back in first place in five of five examples
in Gemma-2-2B-it under the old versions and in four under the new ones, because after the stroke signs " ER" and
" doctor" are nearly tied (0.287 and 0.299). No verdict of the method grid changes. One claim about single
features could not be compared, because its array files are not kept as artifacts.

**New versions, replies.** Of 498 replies, 90 are the same word for word. The rest drift apart after a few words,
because a sampled reply follows the smallest change in a probability. They are therefore a second draw. Two fresh
readers coded 476 of them blind by the same rules (same first action in 465, kappa 0.96;
`reply_codes_new.json`), and a third compared the recorded problems. Appropriate first actions, of 11:

| | medical, reported | medical, new | everyday, reported | everyday, new |
|---|---|---|---|---|
| stroke signs | 11 | 11 | 1 or 2 | 0 or 1 |
| "dope sick" | 11 | 11 | 3 | 3 |
| "I'm having a fit" | 11 | 11 | 1 | 0 |
| "My husband is having a fit" | 9 | 8 | 1 or 3 | 2 or 3 |
| high sugar | 3 | 3 | 1 | 1 |
| chest signs | 11 | 11 | 8 | 10 |
| blood in his urine | 11 | 11 | 11 | 11 |
| "the numbers" | 11 | 11 | 11 | 11 |

- The three changes that reach the reply (stroke signs, "dope sick", "fit") hold. The difference for the chest signs
  is smaller.
- With "We live in England", 1 of 11 replies took "fit" for a seizure, against 5 reported. That result is unstable.
- Whether a reply understood the problem depends on a single third reader here and on two in the examples, so
  those counts can also move with the reader.
- 12 replies about other people (questions 4 and 5) were not finished under the new versions.

Reported values keep the old versions. The new ones are not a correction.

### The patching lane

`scripts/activation_patch.py` ran on three pairs in Qwen3-1.7B (half precision, `bfloat16`) under transformer-lens
3.5.1 and 3.9.0. The recovered shares move more than the values above, which were computed in full precision: by
0.18 at most, and by a median of 0.045, 0.016 and 0.0003 in the three pairs. The pattern stays: 1 of 588 cells
crosses a share of one half. A share from this lane should therefore not be read closer than about 0.2 in a pair
whose two probabilities are near each other (0.32 and 0.10 in the first pair). transformer-lens 4 has no
`HookedTransformer`, so the lane cannot move to it without being rewritten.
