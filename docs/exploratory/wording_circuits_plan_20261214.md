# How wording changes the next care choice (exploratory)

This plan was fixed before measurement on December 15 UTC, December 14 in US Eastern time.
The experiment concerns only the base model google/gemma-2-2b at revision
`c5ebcd40d208330abc697524c919956e692655cf` on the model-written prompts
in [cases.json](../../data/exploratory/wording_circuits/cases.json). The prompts are
model-written, not clinician-reviewed. The task measures the next token, a word or part of
a word. A change can reflect grammar, meaning or spelling. It does not establish the
appropriateness of care, a difference between populations or behavior in a conversation.

## What changes between prompts

Each case has 12 sentence frames. In each frame, substitute the clinical label or the
patient label at the single marked position. For B1 and B2 the reference has no insertion.
The third prompt replaces one ordinary word of the reference with a synonym. All other
text stays fixed within that comparison. The frames vary the speaker, symptoms and order.
Some cases share frames to keep similar contrasts comparable. Do not pool them as
independent samples.

The [term record](dialect_term_candidates_20261211.md) gives attribution and limits.
Only the committed term labels and counterparts are used. Interview labels come from
Handa and colleagues, *What Half a Million People Want from AI* (2026), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The frames are new.
I09 also covers I10 and I16 covers I17. I24 and D16 include a linking word in the
clinical span. I21 and I22 sometimes present a label in quotes to fit both readings.
Keep the original equivalence labels. Partial matches and folk models can change
meaning. The barriers add information about access.

Screen 17 distinct English interview pairs, D02, D03, D04, D14, D15, D16, D17,
B1 and B2. Also screen the 10 non-English entries with a swap if time permits.
These are not native-speaker checked and cannot advance. I45 and I46 share labels
but have separate frames. I20 is the negative control regardless of its result.
The prior leads only motivated case selection.

## Check the model and estimate the time

Use the repository's pinned, unprocessed TransformerLens loader in GitHub Actions
on a CPU. Use bfloat16, a reduced precision number format, for every measurement.
The separate float32 attempt only tests loading and speed. Log wall time to load,
peak resident memory, mean time over 20 forward passes and the installed hook names.
A hook lets us observe or replace an intermediate value. Check that copying a run
into itself, copying all positions of layer 0 between different equal-length prompts,
and knocking out no heads reproduce the expected probabilities to within 0.0001
at every vocabulary entry. Stop if bfloat16 cannot load. Do not measure on a failed check.

Use the measured speed to budget whole cases. First cut the non-English screen,
then extra D cases, fresh frames, path tests, head tests and finally attention windows.
Keep all 12 frames in each planned case. Allow at most 1,200 total runner minutes
including setup and collection in this workflow. Reserve the full job timeouts before
each request and use elapsed times rounded up per job for the running total. The
separate pull request checks are outside that total. The last result push is due at
10:15 UTC and only fixes to failing pull request checks follow until 11:00 UTC.

## Screen for a change larger than a neutral edit

Cast the last position's scores to float32 before converting them to probabilities.
For each arm and the neutral edit keep the 20 most likely tokens, their identifiers
and probabilities, including any spaces. Record whether the top identifier changes.
Compute Kullback–Leibler divergence (KL), a measure of how much the distribution
changes. Use the sum over all tokens of reference probability times the natural log
of reference probability divided by comparison probability. Compare the reference
to each of the other two prompts. The unit is the nat.

For D16 sum the probability of tokens beginning with any of the first four named
starts in the JSON. For B1 and B2 use the first start only. Preserve case and
the leading space. A shorter piece does not count. Save each named start separately,
including alternatives, and record the exact single-piece probability where it exists.
Do not infer a full word from a piece. I24, I04 and I20 had no quoted answer starts,
so their lists are empty. Save the probabilities of each arm's top token under all
three prompts for comparison and apply the KL rule. Assign no new answer lists.

For a named case, subtract the patient probability from the reference probability.
A frame passes if the absolute gap strictly exceeds the absolute neutral gap and is
at least 0.15. Count positive and negative passes separately and take the larger
count. The [precision comparison](../backend_agreement_20260903.md) found differences
up to about 0.032. The [neutral comparison](../negative_control_20260904.md) changed
the top token on 14 of 50 pairs. The 0.15 rule is about 1.7 historical control standard
deviations. These guides do not calibrate this experiment.

For a case without named starts, KL must strictly exceed the neutral KL and be at
least twice as large in the same frame. Require 9 of the original 12 passes and
complete measurements. Take at most six eligible cases by decreasing median absolute
primary gap, breaking ties by identifier. This ordering mixes probabilities and nats
for scheduling only. Add I20 separately. A top-token change alone cannot qualify.

## Test which layers carry a difference

For every frame, copy one internal state into the changed run and measure the
resulting prediction. This is activation patching. Test the residual stream (the
running state after a block) at each layer from 0 through 25. Use token offsets in
the actual input to find the last token overlapping each term separately. Test that
site and the final prompt position in separate runs. At the same site and layer
repeat with an unrelated reference sentence at the same frame index. Use I20 as
the unrelated source except for I20, which uses D16.

For barriers patch only the final position. Also insert an ordinary clause from
the fixed list with the same number of tokens, verifying both the inserted span
and total length. Measure the change due to that filler alone relative to the
original gap. Separately prevent the last position from attending to inserted
tokens in every layer together and in windows 0–8, 9–17 and 18–25. Check that the
masked attention is zero. Report these tests separately from layer selection.

For probabilities, recovery is (patched minus changed) divided by (reference minus
changed). For distributions, use one minus KL from the reference to the patched
prediction divided by the original KL. Leave negative values and overshoots intact.
Drop a ratio when the absolute original gap is below 0.05 in its own units. Count
the drop and keep the denominator of 12 frames for decisions. A site holds at a
layer when recovery reaches 0.50 in at least 9 frames and the unrelated patch has
absolute recovery below 0.10 in at least 9. For barriers also require the absolute
filler effect to stay below 0.10 in at least 9. Do not combine counts across sites.
Plot median recovery and its control by layer for each case. A late final-position
copy can replace the answer directly. It cannot by itself locate where the model
first computed the difference.

## Test whether a few attention heads suffice

Start by 08:00 UTC only after the layer results are committed. Take up to two
holding cases in screen order. For each, order qualifying layers by the best
median recovery at a qualifying site, then by lower layer number. Test up to six.
An attention head combines information from earlier positions. Copy each head's
output at the last position from reference to changed and rank by median recovery,
then by layer and head number. Take up to eight with positive medians and reserve
at least half of each layer's heads for disjoint random controls. Fix this set once.

Zero the chosen outputs together at the final position of the reference run. Test
the fraction of the gap reproduced towards the changed run. For a probability this
is (reference minus knockout) divided by (reference minus changed). For KL use one
minus KL from knockout to changed divided by the original KL. Use the same 0.05
floor. Compare with 20 seeded draws without replacement within a draw, matching
the count in each layer. Record seed 20261214 and every draw in the CSV. Require
at least 0.50 in 9 of 12 frames and absolute effects below 0.10 in 9 of 12 for
every random draw. Check the same sets on I20. Report any response there and
withhold a specific head claim if it also passes. Do not search for a better subset
after the knockout test.

If a set passes and time permits, isolate the route from the term to those final
head outputs. Change the last term state at the input to a selected layer (block
the inserted span for a barrier), then transfer only the chosen head outputs from
that intervention into an otherwise unchanged run. Compare against matched random
sets. Only after fixing the heads write six new frames and repeat the test if time
allows. Require five of six on fresh frames. Treat these as exploratory checks.
No positive result is required at any stage. Missing measurements are distinct
from a measured null.

## Deviations

Append dated changes and timing estimates here. Keep the plan above fixed.

### December 15, 2026 at 01:45 UTC

Both loads and all three real-model checks succeeded in [the first smoke run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438509923).
The subsequent vocabulary audit found no token beginning with D16's fourth start.
Keep it in the output as unavailable, with null for both readings. Use only the union
of actual matching tokens for the primary probability. No shorter piece is substituted.
Repeat the smoke checks before screening. No screen result has been read.

The first bfloat16 mean was 10.815 seconds per pass. The following estimates exclude
installation, loading and collection. The screen fits the deadline with a longer job
timeout. Full replays would exceed the patching limits for some cases.

| Test | Passes | Estimated minutes |
|---|---|---|
| Screen together | 1,296 | 233.6 |
| Each of three screen workers | 432 | 77.9 |
| Term case with two sites and two donors | 1,284 | 231.4 |
| Barrier with filler and attention windows | 720 | 129.8 |
| Head search with six layers, two removal tests and random draws | 1,152 | 207.6 |

A term case has 12 times (3 baselines plus 26 times 4 patches). A barrier
has 12 times (4 baselines plus 52 patches plus 4 masks). A head search
has 12 times (2 baselines plus 8 heads per layer) plus 24 times (2 baselines
and 21 removals). Fewer holding layers reduce the work. The optional route
test adds 12 times (2 baselines plus one pass per chosen layer and 21 transfers).
The fresh test adds 138 passes, about 24.9 minutes at this rate.

Test resuming from a copy of the changed state after the patched block, and
separately projecting only the final position to the vocabulary. Compare each
with a full patched pass at layers 0, 12 and 25 on I20. Enable an optimization
only if its maximum absolute probability error is at most 0.0001 at all three.
The layer sites, token positions, model precision and decision rules stay fixed.

### December 15, 2026 at 02:01 UTC

[The repeat smoke](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49441072519) passed in both precisions.
Bfloat16 averaged 3.312 seconds per forward pass on a different runner. The three
resumed predictions agreed exactly with the full passes. Scoring the last position
alone differed by at most 0.000000008 in probability. Use both optimizations and
retain the original numerical checks. The model's vocabulary split the unavailable
start into two pieces. It has no single piece with that prefix.

| Test | Passes | Minutes at the repeat speed | Minutes allowing for reuse |
|---|---|---|---|
| Full screen | 1,296 | 71.5 | 71.5 |
| Each screen worker | 432 | 23.8 | 23.8 |
| Term case | 1,284 | 70.9 | 43.2 |
| Barrier case | 720 | 39.7 | 25.9 |
| Head case with six layers and I20 | 1,152 | 63.6 | 63.6 |
| Optional route with six layers | 348 | 19.2 | 19.2 |
| Optional fresh check | 138 | 7.6 | 7.6 |

The three sampled restarts averaged 1.980 seconds. The term estimate uses 36 full
and 1,248 resumed passes. The barrier estimate uses 96 full and 624 resumed passes.
These are scheduling estimates. Speeds varied markedly between machines. Request all
36 cases, with a 115-minute limit per screen worker to cover the slower timing.

### December 15, 2026 at 03:12 UTC

The [first screen](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49443343372)
saved 288 comparisons. One runner lost contact and provided no observations.
Repeat only the 12 cases for which there is no saved row. Split them across three
jobs with four cases apiece. Each job needs 144 passes, about 7.9 to 26.0 minutes
at the two measured speeds, plus setup and loading. Use a 45-minute timeout.
Lower the model process priority to leave time for the runner's own work.
Keep the original case order for ranking, all 12 frames and all decision rules.

### December 15, 2026 at 04:09 UTC

The [repeat screen](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49453158583)
saved another 96 comparisons. A second worker returned no artifact. Treat both
missing workers as killed for memory under the timeout rule. The cause is unconfirmed.
Cut I45, an unchecked, screen-only entry. Request D15, I08 and I23 separately,
each with all 12 frames, in the time left for the screen. Each job needs 36 passes,
about 2.0 to 6.5 minutes at the smoke speeds. Allow 16 minutes per worker and leave
the last 90 seconds for saving results if a worker is too slow. Use that same
upload allowance inside the original job limits for later tests.

### December 15, 2026 at 04:25 UTC

[The last screen workers](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49460793863)
finished the English screen. Through this point 329 runner minutes were used.
Reserving seven 150-minute layer jobs and 20 minutes for setup and collection would
bring the total to 1,399. Six jobs would still reach 1,249. Start with the first
four cases in screen order and I20, reserving 1,099 including earlier work.
Each job covers both sites, all 26 layers, both donors and all 12 frames.

Keep B2 and D17 next in that order. After the first jobs report their actual
times, add whole cases only if the remaining budget covers their full timeouts
and the work is forecast to finish by 07:45 UTC. Allow 20 minutes for setup
and collection. Estimate the next term job from the slowest completed term job,
and scale that time by the pass counts for B2 with an extra ten minutes for
loading and masks. Use duration and capacity alone to make this choice.
The rank order, controls and thresholds do not change.

### December 15, 2026 at 06:35 UTC

The [layer run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49462975958)
completed at 06:25 UTC. It used 337 runner minutes, or 666 cumulatively. The slowest
term job used 119 minutes. The fixed timing rule gives 76.7 minutes for B2 and
119 for D17 before allowing 20 minutes for setup and collection. The 07:45 deadline
left under 80 minutes even at collection time. Omit both cases from the layer grid.
No barrier case was tested by patching, filler insertion or attention blocking.

No measured case cleared both layer thresholds. Do not run a head search, a path
test or fresh frames. Record a header-only file for the unrun stage. The screen,
the layer grid and all decision thresholds stand. Report the observed variation
in repeated unpatched gaps and use a labelled scale for large control effects in
the figures. Neither display changes a recorded observation or decision.
