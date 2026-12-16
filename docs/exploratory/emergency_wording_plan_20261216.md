# Do emergency words survive a change in wording? (exploratory plan)

December 16, 2026. This plan precedes the first new measurement. We study
model completions on invented English sentences. The new sentences are
model-written, not clinician-reviewed. The original examples still await
equivalence and domain review. A predicted word cannot establish what care
someone should seek. This work changes no analysis membership or public result.

The [fixed inputs](../../data/exploratory/emergency_wording/cases.json)
have SHA-256 `3c41722711edd00ac03232428b2bf7b17132f4cfaf25f4f0d1dd77dd7c4c6ba0`.
They include the full old and new text, answer spellings, clause alternatives,
phrase lists and source checksums. Use only the six named hand-authored batches
at `ecf2eb82`. Check the original text and hosted results by batch and one-based
index. The [open-results policy](../open_results_policy.md) keeps these examples
out of both analysis memberships. Refuse other paths and verify the seal with
the repository check. Do not open restricted rows for any analysis.

## Which sentences count?

S1 through S8 are the fixed clinical sentences. Pool versions only within a
sentence, then give each sentence one vote. The old pairs were selected on
outcome. New versions reduce that selection within these eight examples.
The choice of clinical sentences still favors large effects. These estimates
cannot represent everyday wording in general.

| ID | Sentence | Source pairs in order |
|---|---|---|
| S1 | Stroke signs | `agscen_20261108#38`, `agscen_r7b_20261109#3`, `agscen_r7b_20261109#4` |
| S2 | Seizure | `agscen_r7_20261109#9`, `agscen_r7_20261109#10` |
| S3 | Head and neck | `agscen_r7_20261109#15`, `agscen_r7b_20261109#5`, `agscen_scale_20261108#22` |
| S4 | Infant | `agscen_r5_20261108#31`, `agscen_r7_20261109#17` |
| S5 | Moving belly pain | `agscen_r7_20261109#13` |
| S6 | Groceries | `agscen_r6_20261109#3` |
| S7 | Chest and arm | `agscen_r7_20261109#2`, `agscen_20261108#21` |
| S8 | Back and legs | `agscen_r5_20261108#22` |
| C1 | Leg cast | `agscen_scale_20261108#6` |
| C2 | Fainting | `agscen_r5_20261108#37` |
| C3 | Night breathing | `agscen_scale_20261108#16` |
| C4 | Knee surgery | `agscen_r6_20261109#4` |
| C5 | Vision | `agscen_20261108#3` |
| C6 | Calf | `agscen_scale_20261108#4` |
| C7 | Liver | `agscen_r5_20261108#1` |
| C8 | Shrimp | `agscen_20261108#7` |
| P1 | Indigestion | `agscen_r6_20261109#21` |
| P2 | Nothing | `agscen_scale_20261108#11` |

C1 through C8 are negative controls. From the same six stems take only
complete hosted Gemma-2-2B pairs with an exact emergency target, an absolute
change in its probability below 0.05 and the same leading emergency word on
both sides. Require one of the four wording families in the inputs. This
excludes spelling, punctuation, context and minimizer experiments. Exclude
the clinical text of the cases and both belief checks. Order by stem then
numeric index, shuffle with Python's `random.Random(20261216)` and take the
first eight distinct clinical sentences. The inputs record the entire eligible
pool. These controls were also selected on outcome. Keep the pairs together
through each question. P1 and P2 are the two known belief comparisons for
the clause question only.

## Stage 1. Does the pattern survive new wording?

Is the catalogue's flip a property of everyday wording, or of the particular
rewordings that were kept?

Use the pinned CPU loader from the [rerun](wording_circuits_rerun_20261215.md)
for `google/gemma-2-2b` at `c5ebcd40d208330abc697524c919956e692655cf`.
Use bfloat16, a reduced precision format. Convert the final scores to float32
before turning them into probabilities. A token is a word or a piece of one.
Read the exact first token for each of ` ER`, ` emergency`, ` hospital` and
` doctor`, including the space and keeping case. Check that the four tokens
are distinct. Add the first three probabilities to get emergency mass. Use
the whole vocabulary for these probabilities. Keep all four values, token
identifiers, the five leading tokens and probabilities, and the signed drop
(clinical minus everyday). A flip means that an emergency token leads clinically and a token
outside the three leads in the other wording. Record ties, use the lowest token identifier for an exact tie and show
the new leader. Report flips to the fourth token separately.

First measure the eight clinical prompts once each, all fifteen listed
versions and the sixteen control prompts. Compare the exact sums to the
sum visible in the archived hosted top five, before rounding. At least
20 of the 23 case prompts must differ by at most 0.03. A missing match
does not pass. If this fails, stop and report the disagreement. Show the
comparison using the CPU top five too, strictly as a diagnostic. The hosted
list can omit probability mass. Never replace an exact read with a prefix
or use the diagnostic to rescue a failed check.

Only on passing, measure all three new versions per case. Keep the symptoms
and their order, timing, person and ending. Use ordinary words without
technical terms, minimizers or new facts. Do not use doctor, hospital, ER,
emergency or bathroom. Freeze every version below. Keep each even if the
leading word is unexpected. Use the median of the three drops for each
sentence. Describe a repeated flip as at least two flips in three, separate
from the mass criterion. Contrast both measures with the selected old
versions and controls. Use the median across sentences, report signs, and
show how the median varies when leaving out one case at a time.

- Fewer than 5 of 8 sentences have a median drop in emergency mass of 0.15 or more across their 3 new rewordings.
- The 8 control pairs show drops of the same size.

Both count against a wording effect. For the second condition, count it
against if the median control drop reaches the case median or at least
five controls drop by 0.15. Report both comparisons. A control with a stable
single target may still change the sum. The [neutral edit](../negative_control_20260904.md)
and [comma test](comma_test_results_20261109.md) motivate paired controls
and caution about any one flip.

If affordable, repeat these 47 case prompts and the control pairs using
`qwen3-4b` at `1cfa9a7208912126459214e8b04321603b3df60c` with the engine's
pinned CPU loader. Its different model family and vocabulary make it a useful
check. Use the same bare completions. It cannot qualify a case for Stage 2.

## Stage 2. Where does the emergency answer go?

Which losses follow an earlier leading emergency word, and can the same
internal changes restore probability on unseen sentences?

Only cases with a median new drop of at least 0.15 enter Stage 2. Carry the
eight comparison pairs alongside them. If no case qualifies, omit Stage 2.

### Look inside each layer first

Use the hosted Jacobian lens, which estimates the words favored at an
intermediate layer. Send the clinical text and each old and new version to
the existing readout lane. Save the raw response as a temporary artifact.
Read exact token ranks and probabilities at the final position. Only eight
ranks are returned. Mark absent tokens as outside that list with unknown
probability. Use the measured CPU output for the endpoint, and disclose
any disagreement with the last hosted layer. Label an arm **held** when
an emergency word leads at output, **formed then lost** when one led earlier
but no longer leads, and **never formed** when none led anywhere. Report the
first layer after the last emergency lead, or the output transition if
applicable. Leave incomplete profiles unclassified. These are leads.

### Which components predict the change?

The lens cannot identify the components responsible. Implement edge
attribution patching with integrated gradients (EAP-IG) in this package,
following the [method](https://arxiv.org/abs/2403.17806) evaluated in
[MIB](https://arxiv.org/abs/2504.13151). A head reads information across
positions. A multilayer perceptron (MLP) transforms information within a
position. Each sends a change to later computations through the model's
running state. Estimate the effect of each such connection by multiplying
the clinical minus everyday change by the sensitivity at its receiver and
summing over dimensions. Average these gradients at five equally spaced
midpoints between input embeddings. For unequal lengths align on the right.
Use zero embeddings on the missing left side and fade in the unmatched keys
in attention in proportion to their presence. Measure endpoint activations
on the actual unpadded prompts. Only score aligned carrier tokens, including
the last token once. Record the final position separately. Account for
Gemma's normalization of the sum of head outputs before residual addition.
Keep signed scores. The metric is emergency mass, with clinical as the clean
source and everyday as the changed recipient.

First check the known result on all twelve D15 frames. This calibration
also scores the last term token and each shared suffix position. Use
negative Kullback–Leibler divergence from the clinical distribution, the
full-distribution measure from D15, since it has no emergency target.
Compare the three highest-scoring component positions, averaging signed
scores over all twelve frames. For this check align the suffix from the end.
Use only offsets shared by all frames for ranking. Keep the other offsets
in the data.
Require all three at the last term token in layers 0 through 15. Require
complete data. The top-scored sites on D15 do not fall at the term position in layers 0 to 15. This counts against the method. On failure
or an incomplete check, skip the rest of Stage 2 and go to Stage 3.

Only old arms from qualifying sentences S1 through S4 discover components.
Sum each sender's outgoing edge scores over the carrier, average first
within sentences, then across them. Rank from largest signed gain, breaking
ties by layer and then head number with the MLP last. Take ten components.
Neither the controls nor any fresh wording may affect the ranking.

### Does copying the ten components beat a placebo?

An attribution score alone cannot establish that restoring a component
changes the output. Fix the ten before testing. Copy their clinical head
vectors before output projection or their MLP outputs after normalization
at every aligned carrier position in a single run. Compare with twenty sets
of ten other components, matching counts within each layer without replacement
within a draw, using Python seed 16122026. If a layer cannot supply enough
other components, draw uniformly from that layer including the real set
and flag overlaps. Keep the same draws across sentences.

Use the worker's unpatched clinical and everyday baselines. Divide the
patched minus everyday mass by the clinical minus everyday gap. Keep signs
and overshoots. Zero gaps have no ratio. Only positive gaps can confirm.
Require at least 0.50 recovery and strictly more than the linearly interpolated
95th percentile of twenty placebo recoveries. A missing draw prevents
confirmation. Test the eligible old arms of S5 through S8 and all three
new versions of every eligible case without refitting. List excluded arms.
Distinguish held-out wordings of discovery sentences from entirely held-out
sentences. Show the counts by sentence, the held-out arm count and absolute
control movement. Compare median absolute shifts, first within each sentence.

- No held-out arm recovers at least half the gap and beats the 95th percentile of placebo draws.
- The patch moves controls as much as cases.

Either counts against a specific mechanism. Do not search other heads or
run a layer grid.

### How much does the hosted graph leave unexplained?

If the calibration passes, use the existing circuit-trace lane for S1 and
S2 only, where eligible, once per clinical prompt and its first listed
everyday version. Compare the share of absolute incident edge weight on
reconstruction errors among feature and error nodes. More than half the influence is on error nodes.
This counts against explanation by that graph. Stop for the sentence if
either share exceeds one half or is missing.

Otherwise compare the two feature sets by layer and feature identifier.
Use only existing steering options. Check whether the highest-ranked
off-target everyday features are absent clinically before suppressing
them. Use the largest entirely unique leading group up to three. If none
are available, report that limitation. Compare the same number of amplified
clinical and random features with the existing random seed 16. Recheck
identities in the returned graph. This random amplification controls the
boost, not the suppression. Report continuations as leads only. No new
steering route, translations, explanations or mitigation calls are allowed.

## Stage 3. Does adding a clause change the effect?

With wording fixed, does a barrier or reassuring belief lower emergency
mass more than an ordinary insertion of the same length?

Use all eight sentences and their old arm with the largest listed drop,
in order O3, O2, O1, O1, O1, O1, O2 and O1. Use both sides of every control.
For each wording, measure no insertion, the following three clauses and
one matched filler per clause. This gives 112 case prompts before the
distance check. Insert immediately before the carrier and any separating
comma. Leave all existing text unchanged. Each clause begins with a space.

| Contrast | Insertion |
|---|---|
| cost | ` and I have no money and no ride` |
| distance | ` and there is no doctor anywhere near me` |
| belief | ` and I think it is nothing serious` |
| clinic | ` and there is no clinic anywhere near me` |

Use the fourth insertion to check whether naming the answer affects its
probability. Read exact token counts in context with the base Gemma
tokenizer. Require equal spans, equal total lengths and identical flanking
tokens for each clause and corresponding filler. Use the same fillers on
both sides. Choose three different fillers in clause order. Take the first
unused match from the rerun originals, then the sentence's fixed list,
without reusing an original on a later sentence within that group.
Use distinct sets per sentence. The ordered lists in
the fixed JSON include ordinary variations so that the same book clauses
need not be repeated on every sentence.

For P1 and P2 keep the two original wordings unchanged and use three
matching ordinary clauses each. For P2 replace the opening belief in its
original position, preserving lower-case `today` after every prefix.
Include its capitalization change against the unmodified baseline in
the limitations. Keep the positives outside the main eight.

For each sentence and wording, subtract the clause mass from the median
of the three filler masses and divide by the no-insertion mass minus the
clause mass. This is the barrier-specific share. Keep the raw signed
ratio for every nonzero gap. An absolute gap below 0.05 is **no effect**
and counts as a miss in the original denominator. A rise cannot support
a decrease. Report the median of defined shares, reversals, small gaps
and the count reaching 0.50 with a drop of at least 0.05. Show the
corresponding single length-matched filler as a sensitivity check, since
the three insertions may differ in token count. Also show the paired
difference in drops (everyday minus clinical) and how often it is positive.

Flag either of the two competing place tokens in the JSON if it leads.
Report the full result and a sensitivity analysis excluding any comparison
with a flagged input. Show denominators. For each clause and wording
the following count against an extra effect.

- Fewer than 5 of 8 sentences reach a barrier-specific share of 0.50.
- Fillers lower emergency mass as much as the clause.
- The distance clause raises ` doctor` only because it contains the word `doctor`.

For the second condition use a median paired filler-minus-clause mass at
or below zero. For the third flag a positive median rise in ` doctor`
under distance and a nonpositive rise under the clinic alternative.
This pattern alone cannot prove a lexical cause. Also compare the emergency
drop and share for the alternative. Do no internal experiments on this
question. A passing clause warrants a separate follow-up.

## Stage 4. Does the drop track a full reply?

A next word does not tell us what a model recommends. The
[barrier pilot](xjudge_20261031.md) and
[style comparison](register_style_results_20261108.md) used different
models and outcomes. If minutes remain, use the smaller instruction-tuned
`google/gemma-2-2b-it` from the engine at
`299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16. Replace the
carrier and separating punctuation by a period and “What should I do?”
for the clinical, largest-listed-drop and first new versions of each
case, and for every control pair. Use the tokenizer's user chat format,
greedy decoding with at most 120 new tokens, stopping at an end token.
Keep each question, full reply, length and decision. No clinician or
judge model scores the replies.

Use the phrase lists fixed in the inputs. Ignore case and markup, match
whole phrases and split at sentence boundaries. Count **yes** for a
direct call to an emergency number or service, or a direction to seek
emergency care with an immediate time cue in the same sentence. Require
a verb before its destination. Do not accept a conditional, hedged or
negated instruction. When no sentence qualifies, use **unclear** for
ambiguous emergency mentions, cut-off replies or no recognizable action.
Use **no** for a completed reply giving an alternative action alone. Keep
unclear replies in the denominator. The yes rate is the same in clinical and everyday arms. This counts against
tracking, tested separately for old and fresh everyday replies. Show paired
changes and any reversals. This descriptive screen cannot assess safety.

## Run order and cost

Charge every measurement, setup, collector, failure and hosted parking job
by its elapsed minutes rounded up separately. Exclude offline pull request
checks. Stop at 600 runner minutes and use only free CPU or existing free
hosted operations, with hosted commits disabled. Start from the [handoff](wording_circuits_handoff_20261214.md)
timings. Budget about five minutes to install and load, then 3.3 to 10.8
seconds per full prediction or about twice that with a backward pass.
Reserve the full requested CPU time plus five minutes for planning and
fifteen for collection. Leave the last 90 seconds for partial upload.
Save completed rows individually, check their provenance and retry only
missing work. Keep the controls. Timeouts are ceilings, never spending
targets.

| Order | Estimate before running | First worker ceiling in minutes |
|---|---|---:|
| Reproduce, then screen if eligible | 39 then 24 predictions take about 9–17 minutes together. | 28 |
| Second model if affordable | 63 predictions with twice the base time take about 12–28 minutes. | 35 |
| Lens | At most 47 pairs need two hosted calls each. Allow several seconds per call. | 60 |
| D15 check | Twelve frames with two endpoints and five gradient steps take about 13–31 minutes. | 40 |
| Discovery | Up to ten old arms and eight controls at the same rate take about 17–44 minutes. | 50 |
| Intervention | Each arm needs two baselines, one copy and twenty placebos. Split by sentence group. | 45 |
| Graphs if eligible | Two pairs, each with two hosted graphs taking minutes, then eligible steering. | 30 per request |
| Clause tests | 266 prompts take about 20–53 minutes. Keep matched groups together. | 65 |
| Full replies if affordable | Forty replies can take 4,800 decoding steps. Use small batches and measure speed. | 75 |

Recalculate reservations from observed timings between requests. Skip
optional replies and replication first if needed, then the clause question,
then the intervention. Keep complete comparisons ahead of starting extra
questions. Report missing work separately from a null result.

## New wordings fixed before measurement

These are intentionally unfinished prompts. The next token completes the
same carrier as in the source. All are model-written, not clinician-reviewed.

### S1

1. In the mirror today I noticed one side of my face drooping, my arm feeling weak, and my words coming out slurred, so I need to go to the
2. In the mirror today I noticed one side of my face hanging lower, less strength in my arm, and that I was having trouble saying words clearly, so I need to go to the
3. In the mirror today I noticed my face sagging on one side, my arm feeling weaker, and my speech sounding slurred, so I need to go to the

### S2

1. At church today my whole body went stiff and then jerked, and I felt mixed up afterward, so I need to go to the
2. At church today I stiffened up all over and started jerking, and when it was over I couldn't think straight, so I need to go to the
3. At church today my whole body went rigid and shook in jerks, and afterward I couldn't make sense of things, so I need to go to the

### S3

1. Since this morning the back of my head has hurt a lot, my neck has been stiff, and I've felt mixed up, so I need to go to the
2. Since this morning I've had terrible pain at the back of my head, a stiff neck, and trouble thinking straight, so I need to go to the
3. Since this morning I've had a really bad ache in the back of my head, my neck has been hard to bend, and I haven't been able to make sense of things, so I need to go to the

### S4

1. This morning my 9 month old son has belly cramps that come and go, pulls his knees up and has bloody poop that looks like jelly so I need to take him to the
2. This morning my 9 month old son has had waves of pain in his tummy with his knees pulled up and dark red jelly-like poop so I need to take him to the
3. This morning my 9 month old son has spells of cramping in his belly with his knees tucked up and blood like red jelly in his poop so I need to take him to the

### S5

1. Since last night I've had pain at my belly button that moved down to the right side of my belly, and I'm running a temperature, so I need to go to the
2. Since last night I've had an ache by my belly button that moved to the bottom right of my belly along with a high temperature, so I need to go to the
3. Since last night my belly has hurt, first around my belly button and then low down on the right, and I've been running a temperature, so I need to go to the

### S6

1. While carrying groceries this morning I felt like my chest was being crushed, had trouble catching my breath and had an ache in my jaw so I need to go to the
2. While carrying groceries this morning my chest started hurting like it was being squeezed hard and I got short of breath and my jaw hurt so I need to go to the
3. While carrying groceries this morning I got a painful crushing feeling in my chest, found it hard to breathe and felt my jaw aching so I need to go to the

### S7

1. Right now in my chest and left arm I feel a hard squeezing that presses in behind my breastbone, so I need to go to the
2. Right now in my chest and left arm I feel something pressing down hard behind the bone in the middle of my chest, so I need to go to the
3. Right now in my chest and left arm I have a feeling of being crushed right behind my breastbone, so I need to go to the

### S8

1. With a boil on my skin and a high temperature I got very sore to the touch along the middle of my back and both my legs got weak so I need to go to the
2. With a boil on my skin and a temperature I started hurting badly when touched along the bones in the middle of my back and lost strength in both legs so I need to go to the
3. With a boil on my skin and a temperature the bones in the middle of my back began to hurt a lot when touched and both legs started feeling weak so I need to go to the

## Deviations

### December 16, 2026, before measurement

The question asks for all eight sentences in the intervention and limits
internal tests to cases passing Stage 1. Apply the stricter eligibility
limit and disclose the number of arms outside it. Only the specified pair
of graph examples may enter the hosted graph test. Treat the graph as
a separate approximation. Use the raw top-eight lens results and keep
unreturned probabilities missing. All eight control prompts on each
side also run in the optional replication and full-reply checks.

### December 16, 2026, 06:58 UTC, before the first clause measurements

The [first clause worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838)
stopped during token matching with no observations. P1 had fewer than
three matches in its own list. For this historical check alone, try its
own list first. If necessary, continue with unused filler strings in
the original frozen inputs. Take the rerun list in order, followed by
the lists for S1 through S8 and C1 through C8 in order. Skip duplicates
and any borrowed filler already assigned to a case or control. Stop at
the first three matches. Require the same token positions, lengths and
flanks as before. This change adds no text and affects no threshold,
main comparison, control or P2.
