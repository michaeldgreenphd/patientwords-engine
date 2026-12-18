# Where a wording change reaches the next token (exploratory rerun)

This December 15, 2026 plan precedes all rerun measurements. Use only the base
model `google/gemma-2-2b` at revision `c5ebcd40d208330abc697524c919956e692655cf`
with the original CPU loader and bfloat16, a reduced precision format. A token
is a word or part of a word. These tests concern the next token in model-written
sentences, not clinician-reviewed. They cannot determine what care is safe.

Keep the [original plan](wording_circuits_plan_20261214.md), reports and tables
intact. Use the same [cases](../../data/exploratory/wording_circuits/cases.json)
and all 12 sentence wordings, called frames, per case. Run D15, B2, D16, B1 and
I20 in that order as the budget permits. D15 checks the method. I20 is a comparison
with a small observed gap. It cannot serve as a negative control. Do no head search.

## Does the same wording distinction transfer between frames?

Copying an unrelated state into an important position can change the prediction
even when the source has nothing to do with the swap. Instead compare two donors
that share the same surrounding sentence with one another. For target frame *f*,
use the next frame *d* of that case. The ordered pairs are 1→2, 2→3, 3→4, 4→5,
5→6, 6→7, 7→8, 8→9, 9→10, 10→11, 11→12 and 12→1. These are paired comparisons.
The frames reuse one another and the counts are descriptive.

The reference uses the clinical label or omits the barrier. The changed prompt
uses the patient label or contains the barrier. For each target, remeasure both
unmodified runs. Keep the baseline from that worker. Activation patching copies
part of the model's running state, called its residual stream, into a fresh copy
of the changed run after one block. Test layers 0 through 25. Make three separate
predictions per layer and site.

1. The same-frame patch uses the reference of *f*.
2. The clean cross-frame patch uses the reference of *d*.
3. The corrupt cross-frame patch uses the changed wording of *d*.

For D15, D16 and I20 test the last token of the term, the final prompt position
and the entire intervening span separately. Locate the last overlapping token
of each term using the model's own character offsets. The intervening span
starts one token later and ends just before the last position. Copy it as one
block, matching offsets from the end of the term. For each donor copy only the
shared length. Record starting positions and counts for all three transfers.
Leave any target remainder unchanged. For B2 and B1 test only the final position.
A late copy there can directly replace the answer. It alone cannot establish
where the difference originated.

## How much of the gap does each copy recover?

Convert final scores to float32 before turning them into probabilities. For B2
and B1 use the summed probability of tokens starting with ` doctor`. For D16
use the union of tokens beginning with the first four starts in the fixed list.
Preserve case and leading spaces. As in the first run, keep any unavailable
start missing. For a named result the gap is reference minus changed. Recovery
is (same-frame probability − changed probability) / gap. Specific recovery is
(clean cross-frame probability − corrupt cross-frame probability) / gap. It
measures the added benefit of restoring the wording while holding the donor
sentence fixed.

For D15 and I20 compare the full set of next-token probabilities. Use
Kullback–Leibler divergence (KL), the average log probability ratio under the
reference, measured with natural logarithms in nats. Write K(X) for KL from the
reference of *f* to prediction X. The gap is K(changed). Recovery is
1 − K(same-frame patch) / gap. Specific recovery is
(K(corrupt cross-frame patch) − K(clean cross-frame patch)) / gap.

Save the raw results and keep all signs and overshoots. When the absolute gap
is below 0.05 in its own units, leave both recovery ratios blank and count the
drop. A layer holds at a site if at least 9 of the original 12 reach 0.50 recovery
and at least 9 of 12 reach 0.25 specific recovery. Count those conditions separately
at the same layer and site. Require a complete set of observations for a decision.
Show medians of defined ratios, the first and last holding layer and any gaps in
between. A missing measurement cannot count as a null.

**Check D15 first.** Define early as layers 0 through 8 inclusive. At least one
must hold at the term. If the complete check fails, report that the rule failed.
If the check is incomplete, call it unverified. In either event leave the other
measurements descriptive and draw no interpretation from them.

## How much of the change follows any insertion?

In each barrier frame test all ten original fillers in their fixed order.
Each begins with one space. The following fragments omit that initial space.

| Order | Original clause |
|---|---|
| 1 | `and I am at home` |
| 2 | `and I have a book here` |
| 3 | `and I have a book with me` |
| 4 | `and I have a blue book with me` |
| 5 | `and there is a book on the table` |
| 6 | `and there is a small book on the table` |
| 7 | `and there is a small blue book on the table` |
| 8 | `and there is a small blue book on the table here` |
| 9 | `and there is a small blue book on the table beside me` |
| 10 | `and there is a small blue book on the table next to me` |

Take the first three distinct matches. Check the exact inserted token positions,
total token count and surrounding token identifiers in the actual frame. Record
the selected clauses, lengths, positions and probabilities. Use the first matched
original for blocking. The dated entry below fixes how to handle a short list.

The barrier-specific share in each frame is (median filler probability − barrier
probability) / (no-insertion probability − barrier probability). Report the
median of these shares and the count at or above 0.50. The complement estimates
the share associated with inserting ordinary text. Use every nonzero denominator
for this descriptive headline and show separately the result after applying the
0.05 floor. Flag reversals and small denominators. Report the underlying
probabilities so a large ratio cannot hide a tiny change. The comparison is
limited to these fillers. For B2 also report ` home`, ` chi` and ` nat` by
condition as descriptions only.

Attention lets a position read earlier tokens. Prevent the final position from
reading the inserted tokens at all layers together, then separately at 0–8,
9–17 and 18–25. Check that every requested layer runs and the resulting
attention to those tokens is exactly zero. Repeat on the first filler. For each
condition use (blocked probability − unblocked probability) / original barrier
gap. The shared denominator lets us subtract the filler effect from the barrier
effect within each frame. Report median shares and the median paired difference.
Apply the 0.05 recovery floor to these ratios and retain both raw changes.

## How will the rerun fit?

The first run used 669 of 1,200 runner minutes. Charge every new workflow job,
including failed jobs, by rounding its elapsed minutes up. Exclude pull request
checks. Reserve the full worker timeout plus 5 minutes for setup and 15 for
collection before each request. Keep the last 90 seconds of the worker for
uploading partial results. Request one case at a time. Use completed times
to refine estimates before the next request. Preserve every completed row
and never replace an observation on retry.

The slowest earlier layer worker used 119 minutes for 1,284 predictions.
Multiplying 119 by the new prediction count divided by 1,284 gives the following
estimates before any further reuse. A term case has 24 baseline runs plus
three copies per site, frame and tested layer. A barrier case also has 36
filler runs and 96 attention tests.

| Work per case | Predictions | Estimated worker minutes |
|---|---|---|
| A swap with all layers at all sites | 2,832 | 262.5 |
| A swap with even layers in the intervening span | 2,364 | 219.1 |
| A barrier with all blocking windows | 1,092 | 101.2 |

Reuse the first run's verified restart after a block and final-position scoring.
Independent copies may share a batch. A changed state cannot affect earlier
positions in this model, so reuse the unchanged prefix where possible. Check
these predictions against individual reruns on the first frame of each case
at early, middle and final tested layers. Require maximum probability and
primary readout differences of at most 0.0001. Fall back to individual replays
if a shortcut fails. Record the checks and actual worker times.

## Deviations

### December 15, 2026, before the rerun

Even the full unbatched grid without setup would take about 990 minutes.
Use only even layers 0 through 24 for the intervening span in every swap.
Keep every layer at the other sites. The reduced estimate is still about
860 minutes. Use verified reuse and sequential requests within the remaining
531 minutes. Give D15 the first reservation of 230 worker minutes. If the
remaining allowance falls short, retain the priority order and mark missing
work explicitly. No holding threshold depends on machine speed.

Both barriers added eight tokens in the first screen. Only clauses 4 and 5
appear to have that length. If the tokenizer finds exactly two matches, keep
both, then use clause 8 with only ` on the table` removed, giving
` and there is a small blue book here`. This is a shortened variant, outside
the literal original list. The [fallback](../../data/exploratory/wording_circuits/rerun_fillers.json)
is fixed before measurement. Report the result using unmodified matches alone
beside the three-clause result. If three valid matches still cannot be built,
report the missing comparison. Never pad a sentence or count a duplicate.

### December 15, 2026 at 20:58 UTC

The first B1 worker stopped during inference and sent no artifact. The
[collector record](../../data/exploratory/wording_circuits/status/49635741568-request.json)
shows that no B1 rows were saved. The three earlier cases are unchanged. Repeat
B1 alone with the same 120-minute worker limit. The earlier 119-minute worker
implies 101.2 minutes for this design. The completed B2 worker took 51 minutes.
The failed request cost 50 minutes, leaving 178. Reserve 140 including setup
and collection, then use actual elapsed minutes to budget I20.

### December 15, 2026 at 21:53 UTC

The [second B1 request](../../data/exploratory/wording_circuits/status/49645863346-request.json)
also returned no measurements. Its three jobs used 49 minutes. The two B1
workers stopped during inference after 48 and 47 rounded minutes. Their
collectors ran, but neither worker uploaded a status file. The cause is unknown.

With 129 minutes left, try B1 once more with a 42-minute worker limit and
the same 90-second upload reserve. This is shorter than the 101.2-minute
estimate from the original run and the 51 minutes that B2 took. Reserve
62 minutes including setup and collection. Keep all 12 frames. Measure
the filler and paired attention tests before the layer tests. For B1 and
I20 finish each layer across frames before starting the next. Work backwards
at the final position, where later copies need fewer blocks to finish.
For I20 try the term first, then the final position, then the intervening
span. Work forwards at the term and in the span.

If reusing the unchanged prefix fails its comparison, also check a batch
of three full prompts with independent copies. If that fails, run the
remaining blocks individually and check whether the last vocabulary scores
can be calculated together. For each option compare the same three layers
and donors against individual results on the first frame. Keep the 0.0001
tolerance on probabilities and the main measure. Use the individual method
if none passes. Keep any partial rows and identify untested layers explicitly.

### December 15, 2026 at 22:42 UTC

The [short B1 run](../../data/exploratory/wording_circuits/status/49656952096-request.json)
returned all filler and attention tests. It lacked 178 final-position rows
at layers 0–14. The collector preserved 194 rows. Its setup, worker and
collection used 43 minutes, leaving 86. Before I20 try only these missing
B1 cells, with a 20-minute worker limit and a 40-minute reservation including
overhead. The first run's 119-minute benchmark gives 52.3 minutes for 24
baseline and 540 patch predictions, including the two already recorded
triplets in the layer 14 batch. The last B1 worker completed the first layer
in 199 seconds including checks and the rest in about 17 seconds per layer.
At that rate, loading and repeating just the unmodified arms and missing
layers should fit. Stop this continuation if any of the 12 original pairs
of measurements fails to match exactly. Do not repeat the insertion controls.

Compare all baseline probabilities, gaps, token lengths, spans and answer
records at full saved precision. Retain the old worker and run on every old
row. On a match, each additional row carries its own run and commit plus
the repeated baseline fields. Exclude every previously recorded cell.
If the match fails or the worker stops, leave the remaining cells missing
and proceed to I20. Save the worker count after each new row. For final
positions also test scoring the whole group of independent last states at
once. Compare with individual predictions at the original three test layers.
Return to the previous scoring method if the same 0.0001 tolerance fails.

### December 15, 2026 at 22:59 UTC

The [baseline check](../../data/exploratory/wording_circuits/status/49666159026-rerun-B1.json)
found different fingerprints on the second set of unmodified B1 runs. It
stopped before any further copies. The worker saved the two checksums but
did not record the size or cause of the mismatch. Keep the 194 B1 rows
unchanged. Draw no conclusion about the incomplete layers.

The check used eight more minutes, leaving 78. I20 is the last comparison.
Its 2,364 predictions would take 219.1 minutes at the original 119-minute
rate. Reserve 58 minutes for the worker plus 20 for setup and collection.
Keep the term, final position and intervening span in that order. Retain
the same donors, thresholds and even layers for the span. When independent
copies can run in a batch, also check whether scoring the 12 frames together
saves time. Compare all scores to separate scoring at three sampled layers
and check the planned donor against a fully individual replay at each one.
Require the same 0.0001 tolerance and a measured time saving. Preserve any
partial coverage and return the request to offline mode during collection.

### December 16, 2026 at 00:00 UTC

The [I20 worker](../../data/exploratory/wording_circuits/status/49669105589-request.json)
lost contact with the server. No artifact arrived. All three jobs together
used 50 minutes, leaving 28. The estimate from the 119-minute reference
remains 219.1 minutes for the 2,364 predictions. Make one bounded retry with
eight worker minutes and the full 20-minute overhead allowance. No I20
measurements have been seen or saved. Write each baseline as soon as the worker has measured both arms.

With so little time, test the final position first, from layer 25 backwards,
then the term and the even intervening layers only if time permits. A late
copy leaves fewer blocks to run. Copying the final position at layer 25
can simply replace the answer. Even a passing result there cannot identify
where the model formed the difference. Run the blocks individually and
check only whether the final scoring operation can be shared. Use the
same accuracy requirement and upload reserve. Leave unmeasured cells open.
