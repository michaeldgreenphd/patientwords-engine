# How many directions close the wording gap? · Exploratory plan 2

Commit this plan before requesting the base model. Use the [frozen split](../../../data/exploratory/cs221m/cases.json) at SHA-256 `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851` on `google/gemma-2-2b` at `c5ebcd40d208330abc697524c919956e692655cf` in bfloat16 on a hosted CPU. The invented, model-written prompts have no clinician review. This measures the next token, which can be part of a word. The earlier tests already used these situations, so this is exploratory.

I chose the [standard four-core Linux Arm runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-public-repositories) for this worker. Its pinned CPU package has Arm bfloat16 support. The [first worker](../../../data/exploratory/cs221m_bridge/status/50316352451-cs-timing.json) and the [reply worker](../../../data/exploratory/cs221m_bridge/status/50320449063-cs-replies.json) ran on standard x64 Linux. Their first 12 term checks took about 161 and 332 seconds respectively after loading. That leaves little time for the larger study on another x64 worker. Arm performance here is unknown.

The [earlier midpoint worker](../../../data/exploratory/cs221m_followups/jobs.csv) took 12 minutes 46 seconds for a single fit. I allowed for eight fits and chose the native loader for budgets under 17 minutes. Use the repository’s pinned [native loader](../../../scripts/logits_eval.py) for the same base model. This avoids the conversion into TransformerLens. Use the direct attention calculation in Transformers 5.14.1 so that Gemma’s limit on attention scores applies. Keep the same memory limits and skip the extra swap file for conversion. Use the base tokenizer with its usual start token and no chat template. Record the backend. Small numerical differences from the earlier software are possible. Use only new measurements from this worker in each comparison.

For D15 and I20, ask the model to compute vocabulary scores only at the final token. For training, record the original output of block 17 and skip the unused later blocks. For a batch, keep the attention keys and values strictly before the last token. Run the 177 last-position states through the original final eight decoder blocks, ending with the model’s own output calculation. Verify their mask order and original cache indices. The full-prompt checks run through the original 26 blocks. For individual replay, rerun the whole sequence from its saved state after layer 17.

## Which directions will change?

Read the last prompt position after layer 17. Fit only on S1, S6, S7 and S8. Subtract each of their three everyday states from its own clinical reference. For `k` equal to 1, 2, 4 and 8, use the first `k` right singular vectors of the matrix with those 12 differences as rows. These are perpendicular unit directions capturing as much squared wording difference as possible. Use the origin, where the two wordings agree. Subtracting the average difference would discard any push the situations share.

For every size fit two kinds of comparisons.

- Draw eight independent normal vectors for each of 20 CPU seeds from 20261218 to 20261237. Turn each ordered set into perpendicular unit vectors by a QR decomposition. Keep the first `k`, so the smaller sets lie inside the larger ones.
- Use [Lesson 4](../cs221m/lesson_04_probes.md)'s fixed arbitrary labels from seed 20261217. S6 and S8 have label one. S1 and S7 have label zero. Within each of the four matching wording slots, subtract every zero-label state from every one-label state. Use the same principal-direction calculation on the 16 resulting contrasts. This gives a comparison at every size without creating extra labels.

For each basis `U` with these directions as columns, project the mean clinical state and the mean everyday state of the training prompts onto them. Take the midpoint `m` of those two projections. Replace the chosen part of each state `x` with that midpoint using `x′ = x + U(m − Uᵀx)`. Compute in float32 and write back in bfloat16. This extends the [one-direction calculation](../cs221m_followups/plan_2.md).

At size four only, repeat four times, leaving out a different training situation each time. Refit on the remaining nine wording differences, rebuild the arbitrary contrasts with the same labels and recalculate all midpoints. Keep the same random bases. Never fit on a control or a held-out situation.

## Which pairs count?

Use both wordings of every test pair and control. Twelve everyday versions of S2 through S5 share four clinical references. That makes 16 distinct held-out prompts, plus both wordings of eight controls. These 12 pairs are dependent.

Convert the final scores to float32 and sum the probabilities of the first tokens of ER, emergency and hospital. The gap is that sum on the clinical wording minus that sum on its everyday partner. Compute the fraction closed as the original gap minus the edited gap, divided by the original gap. A reversal may exceed 100%. Omit a ratio if its original gap is below 0.05. Show the omitted count and average only defined ratios. Keep 12 as the decision denominator.

A pair must close at least half its gap **and** close at least 0.25 more of that gap than every one of the 20 random comparisons at this size. Count the intersection on the very same pairs. The arbitrary labels are a separate description. Check for a leading token leaving the group or a fall of at least 0.05 on any of the 16 control wordings after the fitted change. Either blocks that size. I apply this conservatively to every fitted change at that size, including all four refits at size four.

Name the smallest full fit with at least 9/12 qualifying pairs and no control warning. If no tested size qualifies, report “not low-rank at this site” and stop. The four refits test sensitivity to the training sample. Their pair counts cannot rescue a miss or override the full fit. Do not change the site, seeds or decision rule.

## How will we check the run?

Repeat the [D15 and I20 check](plan_1.md#how-do-we-check-the-measurements) and require fresh baselines on this worker. Follow [the exact replay rule](../cs221m_followups/retry_2.md). Check every probability for zero change. Compare the first and last changes on the first prompt against separate full runs. If any batch differs, discard the entire batch. Repeat every replacement individually through all remaining layers, then require exact agreement on the unchanged run and both end changes against ordinary full runs. Stop on a further mismatch. No incomplete attempt contributes to a decision. If the worker stops early, describe only complete, checked pairs from that worker. Keep unmeasured pairs and controls visible as unavailable. Do not infer a miss from them.

Allow 72 term passes, 16 training passes capturing layer 17, 32 ordinary prompts, 32 batches of 177 final positions and two full checks. Each discarded batch costs 177 individual passes through the last eight layers and two more full checks. The 176 changes are eight fits with 22 choices each. I estimate 5–16 worker minutes on the native path. A slow CPU or an individual replay could exhaust the shorter limit. Leave 45 seconds for the worker to upload its files, then collect them in the separate job. After the reply work, 124/151 minutes were charged and 27 remained. Reserve 5 for planning, 7 for the worker and 15 for collection, or 27 in all. The balance lowers the worker cap from 45 minutes.
