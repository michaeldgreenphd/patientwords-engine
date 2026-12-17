# 05. Which change could have caused the result? (exploratory)

Based on [Stanford CS 221M, Lecture 5 · Causal methods for interpretability](https://cs221m.github.io/week/3/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

Nobody has isolated a change in perceived urgency in these descriptions. A causal diagram names the steps that might connect an input to an output. Each arrow predicts what should happen when we change its starting point. A control makes a similar change while leaving out the part we suspect matters. When the control also moves the answer, we need a narrower claim.

## B2 (one case, illustration only)

B2 adds information about distance from care. This changes access, length and the presence of a word the model might repeat. On frame 1, Gemma assigned probability 0.780 to a token beginning with `doctor` before the insertion and 0.218 after it. After equally long ordinary insertions the middle probability was 0.810.

The original drop was 0.562. Subtracting the barrier probability from the ordinary-insertion value and dividing by that drop gives 1.054. This exceeds one because the ordinary text moved the probability up. The result depends on the choice of comparison. It cannot by itself identify the model’s reason.

## How the wording changes the answer

### The proposed diagram

Each line is a proposed arrow. “Measured” gives the intervention or observation. “Failed” means a planned check did not pass. “Untested” means we lack an independent measure or did not run the test.

![The B2 text and prediction changed. The proposed urgency reading and the effect on care remain untested.](../../../data/exploratory/cs221m/figures/pathways.svg)

The upper route shows what we changed and what we read back. It does not say the extra tokens alone caused the drop. The lower route through a judgment of urgency could give the same result. The middle line asks a separate question about copying the model’s state at the last prompt position. That test required the copy to close the gap and to beat a paired comparison from another frame, as [Lesson 7](lesson_07_mediation.md) explains.

| From → to | Status | What the arrow can support |
|---|---|---|
| Intended situation → unchanged clinical meaning | Untested | No clinician reviewed the pairings. |
| Wording or extra facts → token sequence | Measured | The saved lengths and positions show where the text differs. |
| Ordinary added words → next-token probability | Measured | The filler prompts hold the inserted token count fixed. |
| Barrier information → probability beyond ordinary words | Measured | The difference depends on what the fillers say. |
| Direct attention to the insertion → next-token probability | Measured | Blocking the final position’s direct read still leaves indirect routes. |
| Copy of the final state → barrier-specific recovery | Failed on complete layers | The paired donor comparison missed its rule. Missing layers remain untested. |
| State at the end of a swapped term → next-token distribution | Measured | D15 transferred across selected donors. Its everyday wording can omit the diagnosis. |
| Large component score → known term site | Failed | The [ranking test](lesson_10_automation.md) missed the earlier site. |
| Wording → a particular urgency judgment | Untested | Neither a changed word nor a copied state reveals the judgment itself. |
| Next word → quality of the complete recommendation | Untested | The next word and reply studies used different tasks and checkpoints. |
| Recommendation → patient outcome | Untested | No one received care in this experiment. |

## How consistently it changes

B1 adds cost and transport constraints. For both cases only 2 original fillers matched the token count. A shortened option brought the count to 3. The middle column below describes the share of the original drop remaining after ordinary additions. The next two count shares of at least 0.50 with all matched fillers or only the original matches. The last uses all matched fillers but excludes gaps smaller than 0.05 in magnitude.

| Case | Target fell / tied / rose | Median share | All fillers | Original matches | Excluding small gaps |
|---|---|---:|---:|---:|---:|
| B2 | 11 / 0 / 1 | 0.985 | 10/12 | 9/12 | 10/10 |
| B1 | 11 / 0 / 1 | 0.821 | 8/12 | 7/12 | 6/9 |

B2 reversed on frame 10 and B1 on 2. Near zero, a tiny change can move a ratio across the line. Treat the direction as more informative than the exact share.

Attention lets one position read another. We blocked the last position from reading the added words, then blocked the first matching filler in the same way. Both used the original barrier gap as denominator. The greatest remaining attention to a blocked word was 0 in 48 B2 tests and 0 in 48 B1 tests. The paired column takes the difference within each frame first. It need not equal the difference between the displayed medians.

| Case | Layers blocked | Usable | Barrier | Filler | Paired | Paired above zero |
|---|---|---:|---:|---:|---:|---:|
| B2 | 0–25 | 10/12 | 0.442 | 0.055 | 0.374 | 10/10 |
| B2 | 0–8 | 10/12 | 0.037 | -0.011 | 0.037 | 7/10 |
| B2 | 9–17 | 10/12 | 0.291 | 0.031 | 0.258 | 9/10 |
| B2 | 18–25 | 10/12 | 0.132 | 0.001 | 0.125 | 8/10 |
| B1 | 0–25 | 9/12 | 0.265 | 0.124 | 0.178 | 6/9 |
| B1 | 0–8 | 9/12 | 0.081 | 0.021 | 0.062 | 7/9 |
| B1 | 9–17 | 9/12 | 0.118 | 0.110 | 0.012 | 6/9 |
| B1 | 18–25 | 9/12 | 0.003 | 0.045 | -0.036 | 4/9 |

![Observed direct attention contrasts after the matched insertion check](../../../data/exploratory/cs221m/figures/blocked.svg)

The separate emergency study asked about a group of destinations. Neither barrier produced a qualifying drop, with cost at 0/8 and distance at 0/8 on the selected older everyday versions, against 0/8 and 0/8 controls. Probability rose in 7/8 and 8/8 cases respectively. Only Gemma had the blocking experiment. The unmodified wording comparison repeated group exits for 7/8 situations on Gemma and 1/8 on Qwen.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

An intervention inside a model can test whether a route matters. Blocking the insertion partly restored the original word in some frames. Blocking the filler also changed it, and the late B1 contrast reversed sign. Removing a real access barrier from a patient message would discard information a clinician needs. The practical test would keep that information and ask separately about urgency and feasible access. Nobody measured the effect of that question on controls.

## What failed or was never measured

A final-state copy passed on 0/26 complete B2 layers and 0/11 complete B1 layers. For B1, layers 0–13 lack data and layer 14 has only 2/12 frames. Blocking direct attention also redistributes attention among the remaining words. The experiment cannot isolate a single pathway or tell us whether the original destination was appropriate.

## Sources

[Rerun](../../../data/exploratory/wording_circuits/rerun_stage2.csv) gives `case`, `frame`, `site`, `layer`, `gap`, `ref_mass`, `changed_mass`, `ref_starts`, `ref_length`, `changed_length`, `masked_starts`, `matches`, `fillers`, `filler_median`, `barrier_share`, `original_share`, `mask_max`, `filler_mask_max`, `removed`, `filler_removed`, `difference`, `recovery` and `specific`. [Clause test](../../../data/exploratory/emergency_wording/stage3.csv) gives `case`, `arm`, `variant`, `mass`, `drop`, `flagged`, `token_count` and `matched`. [Paired calculation](../../../scripts/wording_circuits/emergency/added.py) uses the median of the fillers. The context keys are `clause_floor` and `share_cut`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. The context table gives `ratio_gate` and `ratio_floor`.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
