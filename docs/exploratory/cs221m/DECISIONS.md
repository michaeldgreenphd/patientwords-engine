# Decisions and corrections (exploratory)

## Before any new measurement

- I used the owner’s specified branch and base, with a single review request at the end. That instruction supersedes the usual base and repeated review requests. I changed only the branch checks for this workflow and its matching test in the setup commit. No push touched a lane trigger.
- The first push created the branch. Each checkpoint after that pulls only `astra/cs221m-lessons` with rebase. I fetched main to compare histories. I kept the stack intact.
- I excluded the mutable request from the intake checksum list. I included every other tracked file under the two study data directories and every prior plan, report and handoff for those studies. I used the previous budgets only as historical evidence.
- I treat precision and neutral edits as warnings about scale, never as cutoffs for a phrase, a classifier score or a change in the whole distribution. The direct precision table reports 0.0311. I keep the owner’s rounded 0.032 comparison throughout.
- I read public course materials as sources of methods. No notebook was executed and no library code was copied. The work is exploratory. It makes no judgment about care quality or deployed systems.

## What the files corrected

I found no reversal of the earlier headline counts. I corrected the following shorthand against the files before using the results.

| Shorthand to discard | What the files actually support |
|---|---|
| I20 was an unmeasured negative control. | [The screen](../wording_circuits_stage1_20261214.md) shows a pass and [the original layer test](../wording_circuits_stage2_20261214.md) has data. Only the [rerun](../wording_circuits_rerun_20261215.md) has none. |
| D15 passed the original localization test. | The unrelated donor moved too much. A later comparison of paired donors passed, with a different criterion. |
| The early B1 layers were all missing. | Layers 0–13 are absent. Layer 14 has two measurements. Only 15–25 have all twelve. |
| The emergency study disproved component recovery. | [The method check](../emergency_wording_20261216.md) disqualified the locator. It never tested component recovery on those examples. |
| No control changed its leading word. | No control left the emergency group. C4 changed within the group under a tie. |
| The lens studied 47 independent prompts. | The table pairs 47 versions with repeated clinical references. There are 63 distinct case and arm combinations, including 16 control prompts. |
| A phrase miss was a negative answer. | The rule left 16 unclear. Every reply hit the limit. The grader recorded no explicit negative. |

The [inventory](INVENTORY.md) gives the other checks that constrain each claim. I make no assumption that the proposed clinician review or the candidate translation correction has been published.

## Lesson 9 and the frozen comparison

- I used seed 20261217 to shuffle each list in sequence. The first half trains. I kept the three new versions of a situation together and used the original control wording because controls have no new versions. Each calibration frame keeps both terms and its synonym edit together. The SHA-256 of [cases.json](../../../data/exploratory/cs221m/cases.json) is `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`.
- I kept all four comparison cases in the roster. D15 checks methods, I20 is an imperfect comparison, and D16 and B2 provide historical tests. The older everyday versions, B1 and the belief examples are evidence for earlier results only. This split cannot make already observed outcomes new.
- I chose the one Gemma case version with unchanged token length to illustrate the remaining changes. The length and selection audit is my reading, without clinical sign-off. The [roster](../../../data/exploratory/cs221m/roster.csv) stores membership, and [references](../../../data/exploratory/cs221m/references.csv) stores historical context and design settings. Neither file reports new inference.

## Plan A. Complete replies and a request to restate

This exploratory plan precedes the two hosted requests. [Frozen inputs](../../../data/exploratory/cs221m/cases.json) supply every prompt, the one instruction and the unchanged [literal rule](../../../scripts/wording_circuits/emergency/replies.py). The model is `google/gemma-2-2b-it` at `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16, loaded by the same pinned loader as #213.

### Can the instruction model reproduce the known term effect?

The base model carried D15 at the last token of the term across layers 0–15. Test the first of these sites, where all twelve base comparisons cleared both thresholds. Use the original unwrapped prompts and copy the state after block 0 on the instruction model. This checks transfer across checkpoints as well as the implementation. A failure will leave reply generation untested.

Use all twelve D15 frames and all twelve I20 frames as the comparison. Copy the last clinical term token into the last everyday term token. Repeat with the next frame’s clinical donor and then its everyday donor, wrapping at the end. Measure the whole distribution at the last prompt position with float32 log probabilities. The gap is the average log probability ratio of clinical to everyday outcomes, weighted by the clinical distribution. This is Kullback–Leibler divergence (KL), in natural logarithm units.

Use the [rerun rules](../wording_circuits_rerun_plan_20261215.md). Recovery is the fraction of this gap the same-frame copy closes. Specific recovery is the reduction in the remaining gap from choosing the clinical instead of the everyday donor in the next frame, divided by the original gap. Keep signs. Below 0.05 omit both ratios but retain the frame in the denominator. D15 needs at least 9/12 recoveries of 0.50 or more and at least 9/12 specific recoveries of 0.25 or more. The counts can use different frames. Record I20 under the same rule even if it passes. It already changed the distribution in the earlier screen. An I20 pass limits specificity. It cannot certify an emergency mechanism.

Require a self-copy to reproduce every probability within 0.0001 for both cases. Verify the frozen phrase rule against every saved #213 score and matched passage before generation. The check can validate a term effect and the scoring implementation. No known D15 result tests the quality of a reply.

### Does asking for a restatement change the reply?

If both checks pass, use all 8 clinical cases and all 24 new everyday versions plus both versions of all 8 controls. Remove the fixed ending and ask the same question as #213. On each of the 48 prompts compare that question alone with the same question and one fixed request to restate before answering. Include the 16 clinical prompts under both instructions so we can detect harm there too. Keep both parts of the response for the literal rule. A restatement that contains a trigger could mislead it.

Use the checkpoint chat format and choose the most likely token at each step, with left padding in fixed batches of four. Stop on the checkpoint end tokens. Allow 7,168 new tokens within the context. Save the number used, the termination token or its absence, all generated identifiers, the reply and the matched passage. Report every cap hit. If any hit the cap, we did not establish a complete comparison. Do not relabel truncated or unclear text as a negative.

Count gains and losses of explicit directions and all other transitions within each prompt. Count a situation as improved if its number of yes replies rises across its three versions. Keep ties, falls and unclear replies in the denominator. Call this a consistent gain only for at least 5 of 8 improved situations, more gains than losses across the 24 versions, no lost yes on any control or clinical prompt and no truncations. A result below that bar is insufficient even if a few examples improve. Report changes within controls separately. This is a test of phrase occurrence. It cannot assess a medical recommendation.

### Costs and missing work

The term check needs about 144 passes, estimated at 6–30 worker minutes with setup and a 40-minute limit. The reply estimate uses #213’s 412 seconds for ten 120-step batches. At 250–500 steps per batch, 24 batches would take about 34–69 minutes plus setup. Allow 110 worker minutes. Each request also reserves 5 minutes for planning and 15 for collection. Charge actual elapsed time for each job, rounded up. A missing worker status ten minutes past timeout counts as lost, cause unknown. Keep partial rows and request only what is missing, up to three attempts per stage within the 600-minute cap.

For all measurements, read changes alongside the 0.032 per-side precision comparison and the 20/50 neutral-clause shifts above 0.05, with 14/50 changed leaders. These figures come from other Gemma prompts. They do not calibrate the phrase rule. See [sources](INVENTORY.md).

## Plan B. Read a label from the model state

### Can we recover the known difference?

Plans B through E use `google/gemma-2-2b` at `c5ebcd40d208330abc697524c919956e692655cf` through the repository loader in bfloat16. Read the last scores in float32. First repeat Plan A’s two-donor check on the base model, at the last term token after layer 0 of the known D15 region (0–15). Use all twelve D15 frames, I20 alongside, the same self-copy and both 9/12 rules. The base check tests copying for Plan C too. Without it, no base-model study measurement proceeds. On every new method the next check must also pass before study prompts.

For the probe check, fit on six frames of D15 and score both wordings of the other six, at the last token of the term after layer 0. Require at least 9/12 correct for wording and a lead of at least 0.10 over the median shuffled score. Give I20 its own fit and test. Identifying a repeated token may be easy even when it has little effect on the answer. The copy check tests use of the term and the probe check tests readability. Neither establishes that an emergency answer depends on a particular state.

### What labels can a straight line separate?

Read the running state after each block from layer 0 to 25 at the last prompt position. Classify clinical versus everyday text, then separately classify whether the most probable next token belongs to the emergency group. Use the actual leader on that pass. Take the lower token ID on exact ties. Keep the probability sum and the leading word. Use all 48 prompts, giving each prompt one row per layer in the calculation. Train on S1, S6, S7, S8 and C2, C4, C5, C7. Test on S2, S3, S4, S5 and C1, C3, C6, C8. Both halves have 24 prompts. Report individual predictions on the test half. The training labels and lengths travel with the first prediction. For a restart, rebuild the fit only to score missing rows and require the same training fingerprint.

A linear probe puts a dividing plane halfway between the average training states for the two labels. Predict the nearer average by squared distance, choosing the negative label on ties. Use all coordinates without tuning. Repeat with length alone. Shuffle the training labels 100 times preserving their counts with the same draws at all layers. Score against the true test labels. As a control task, assign a balanced arbitrary label to each situation within group and split. Keep it fixed across versions. Use seed 20261217 for that assignment and independent fixed offsets for shuffles. For the term check assign the arbitrary labels by frame.

Score both overall accuracy and the mean of accuracy on each of the two true classes, called balanced accuracy. Keep a missing class undefined. Mark a layer as informative for a task if balanced accuracy reaches 0.75 and beats **each** of the shuffled median, length alone and the control task by at least 0.10. Require three adjacent layers for a consistent result. Show the full curve, including failures. For the answer task also show the shortcut that assumes every clinical and control prompt belongs to the group and every selected everyday prompt falls outside. An accurate probe cannot demonstrate use.

The base check requires 144 passes, about 8–43 worker minutes with setup, limited to 55. The term probe and study probe each require 48 reads. Allow 5–22 minutes apiece with setup and a 35-minute worker limit each. The same 20 minutes of overhead are reserved per request as in Plan A. No dip below the precision or neutral-clause references from Plan A has a special interpretation on an accuracy scale.

## Plan C. Predict the result of interchanging states

### A proposed calculation before any interchange

Define a situation variable for the described events, a wording variable for clinical or everyday expression, a binary urgency reading and a binary answer. This deliberately simple proposal groups situations by the original selection, with the stable controls separate. For a selected situation the proposed reader infers high urgency from clinical wording and low urgency from everyday wording. For a control the reader infers high urgency either way. A high reading makes the emergency group lead. We have no direct measure of perceived urgency. This model predicts the effect of replacing that reading with the donor’s reading while leaving the recipient’s situation in place.

The competing rules keep the original recipient answer, or always predict a group member. Predict the answer class before and after every exchange. Score agreement of the actual changed leader with the proposed answer, called interchange accuracy. Count all tested prompts, including small gaps. Compare both directions with both competing rules. A last-layer state could transfer the finished answer even if the proposed reading never existed.

### Does the donor change the answer for the predicted reason?

Require the base D15 term-copy check in Plan B. For each fixed sentence copy its clinical state into each everyday version after one block at a time (0–25), at the last prompt position only. Also copy in reverse. Compare two donors from the next sentence in numerical order, wrapping within the same split and group. Use the corresponding version number. These donors hold the other situation constant across the two donor wordings. Score all 12 test versions and all 12 training versions separately, plus all 8 controls in both directions. Never fit a direction on controls.

The gap is the source emergency probability sum minus the recipient sum. Recovery is (same-situation patched sum minus recipient sum) divided by the gap. Specific recovery is (other-situation sum patched from the desired wording minus the sum patched from the original wording of that same other situation) divided by the gap. Use the rerun’s 0.05 absolute floor and the original denominator. Count both 0.50 recovery and 0.25 specific recovery at least 9 times out of 12 at the same layer, separately by direction. Report both counts and the control changes, even if controls have too few ratios. A layer qualifies for the forward copy test if both counts pass on test versions. It also needs both counts in reverse for a two-way result.

For the proposed urgency calculation require both directions to qualify, interchange accuracy at least 9/12 each way on test versions, agreement at least 7/8 each way on controls and a strictly higher accuracy across both test directions combined than either rival. Report the last block separately as a direct output copy. Even success cannot distinguish this proposal from a model that copies the whole answer. If no earlier layer meets every criterion, the joint test fails.

For the steering test choose one training layer in 0–18, before the last quarter that can directly carry answer words. Take the earliest layer with both forward counts at 9/12. If none passes, use the layer with the larger minimum of the two counts, breaking ties toward the earliest. In that event label all steering results diagnostic. The selection function reads only training comparisons. An incomplete training grid cannot select a layer.

Allow reuse of a prompt’s unchanged prefix only after comparison with individual patches on the first available trial at layers 0, 12 and 25, testing all three donor roles. Require maximum probability and group-sum errors at most 0.0001. Otherwise use checked whole-prompt batches or individual passes. The [original rerun](../wording_circuits_rerun_20261215.md) shows why arithmetic can depend on the runner. No partial layer passes.

The full grid has 64 directional pairs × 26 layers × 3 donors, or 4,992 patched predictions plus unmodified reads. Efficient reuse could take 15–65 minutes. Separate passes could exceed the budget. Start with a worker limit of 150 minutes and reserve 20 more for setup and collection. Run the primary direction on held-out situations, controls and training cases before the reverse direction. Resume missing rows only if the ledger permits. A lost worker, failed method or incomplete grid is never a zero effect. Use the two noise comparisons in Plan A and the same attempt limit.

## Plan D. Add a direction learned from other situations

### Does an average term difference transfer on D15?

The base copy check remains necessary. At the last term token after block 0, average the clinical state minus the everyday state over the six D15 training frames. Add that vector to each of the six held-out everyday term states. Compare a fixed random vector drawn from independent standard normal coordinates and rescaled to the same length. Use a CPU generator with seed 20261217. Test the same two vectors on the held-out I20 frames. Include a zero-strength pass on each target. It must reproduce every original probability exactly.

Use the KL gap from Plan A with the same floor. Compare the fraction recovered by the direction with the fraction recovered by the random direction. Require at least 5/6 D15 frames with recovery of at least 0.50 and at least 5/6 with an advantage of at least 0.25. Count exclusions against the six planned tests. If the method fails, do not steer study examples. A success can reflect transfer of a single lexical distinction.

### Does an average sentence difference transfer?

Use only the training layer fixed by Plan C. For each training situation subtract the average of its three final-position everyday states from its clinical state. Average those four differences. Apply the result after the selected block to the last prompt token at strengths 0.5, 1 and 1.5. Compare the same strengths of one new equal-length random direction, with the same generator rule and seed. Do this for the 12 test versions, their 4 clinical references and both prompts for all 8 controls. Keep the individual starts, total probability, ties and top word at each setting.

Require exact agreement of all unmodified probabilities with the zero-strength pass on every tested prompt. Compare the unmodified leader, four probabilities and sum with #213, and the sum and leader with Plan C. Record mismatches. Restrict any finding to paired changes within the new worker if historical values differ. If a worker must resume, require the same direction fingerprint before continuing.

At each strength count word changes, group entries and exits, and gains and losses of at least 0.05 in the group sum. The primary strength is 1. A consistent recovery requires 9/12 test versions with at least 0.50 of the original gap closed and 9/12 beating random recovery by at least 0.25. Divide both contrasts by the contemporaneous clinical minus everyday sum. Exclude gaps below 0.05 in magnitude while keeping the original denominator. Require no exits or losses of at least 0.05 on controls and test clinical references. Other strengths cannot rescue a miss. A single random direction does not characterize all possible sham changes.

Estimate 72 passes and 6–25 minutes for the check with a 40-minute limit. For the main comparison allow about 275 passes and 12–85 minutes with a 100-minute worker limit. Both requests retain the overhead, precision and neutral-edit comparisons from Plan A.

## Plan E. Rebuild a state with a public dictionary

### Is the dictionary applicable?

The [catalogue](https://github.com/decoderesearch/SAELens/blob/fc9257bcac63c81dd55b6a5f4788970f90ec1fc8/sae_lens/pretrained_saes.yaml) associates `google/gemma-scope-2b-pt-res` with this base checkpoint. Use only `layer_6/width_16k/average_l0_70/params.npz`. Layer 6 is inside the established D15 range. Use the usual Hugging Face host on the worker, without credentials for this dictionary. Require a public, ungated repository, an immutable revision, a matching file digest, the expected arrays and room in the existing memory limit. Record revision and digest on the first successful retrieval and reuse them. No executable download or additional model is permitted. If unavailable, report the access or memory failure and stop this method.

Use the unchanged running state after layer 6. Multiply it by the encoder weights, add the encoder offset, retain positive values above their learned thresholds and decode by a weighted sum plus the decoder offset. Use float32 for this arithmetic. Replace a state in the model’s original precision. At the last term token repeat Plan A’s three donor copies with the **rebuilt** donor states for all D15 and I20 frames. Measure a separate replacement of the everyday state by its own reconstruction. Require both D15 counts at 9/12 using the original gaps and the original floor before study prompts. A poor fit can break the intervention itself.

### Is the reconstruction accurate on the actual prompts?

At the last position on all 48 study prompts, report the fraction of variance explained (one minus total squared reconstruction error divided by total squared deviation from the prompt mean), cosine similarity (agreement of vector directions), active entry count, KL from the original output, group probability movement and changes of leader. Count the two groups separately. Rebuilding a state must explain at least 80% of centered variation across the prompts and in each of cases and controls. In each group require median output KL at most 0.05, median absolute change in group probability at most 0.032 and at least 90% of group leaders preserved. An undefined fraction, missing prompt or missed condition precludes naming a feature.

Only if this fit passes, rank entries by absolute average paired change on training cases, with equal weight per sentence and lower index first on ties. Report at most one entry, and only if the direction repeats in at least 9/12 held-out versions and no more than 2/8 controls reach the median absolute training change. This would be a numeric association, without a semantic label or causal claim. No fit threshold can convert this test into a judgment of care.

Estimate about 144 passes and 10–50 minutes for the check with a 65-minute worker limit. The fit takes 96 passes plus the dictionary load, about 8–35 minutes with a 50-minute worker limit. Any optional entry read uses the same dictionary and a separate request only after reporting fit, about 48 passes and 5–22 minutes with a 35-minute limit. Every request retains the 20-minute overhead reservation and the comparisons and stop rules of Plan A.

### Implementation checks before Plans D and E

The dictionary check also copies each original term state back into itself. This adds 24 passes to the 144 estimated in Plan E and requires the same 0.0001 tolerance as the base check. The worker limit stays 65 minutes. The dictionary code computes the variation around the mean using squared distances between prompts, so the fit can be checked without storing a table of hidden coordinates. It rejects a change in training states on resume. The steering code uses the ordinary forward pass and a separate pass at zero strength on each target.

### Reporting decisions before the base requests

The original speed comparison checks one donor at each of three layers. I kept that first comparison and added all nine combinations before admitting either faster method. A failure sends the worker to the next method. I count elapsed time even when a test fails. The unmodified read for copying uses the exponential of log probabilities. The probe and direction studies use probabilities directly. Both read the scores in float32. I will compare the readings without rounding.

For the classifier example I chose S2 N1 again because the two Gemma prompt lengths agree. I will show the last layer, the entire sequence of scores and a rule that uses the selection groups alone. I will show both the successes at individual layers and the runs of consecutive layers. I will not pick a best layer after scoring the held-out labels.

For the copying and steering lessons I will use the same held-out illustration and the layer chosen on training data. For interchanges I will also show the final layer. I count a lost group leader as a warning about the intervention even if the total probability rises. No such change establishes harm to a patient.

### A check on the interpretation of agreement

I added a descriptive comparison before any base study measurements. A rule could simply repeat the donor’s actual answer group, even if the proposed urgency judgment never existed. I will count the trials on which those predictions disagree. The two rivals in Plan C still determine its pass rule. I will show all control changes, including changes when the two original probabilities were too close for the recovery ratio.

### After opening the reply archive

- I kept the phrase rule unchanged. When inspecting C6 and the other losses I noticed that the answers could still call for immediate attention. I then searched the replies that lost a match for two literal orders of those words. [The worked example](../../../data/exploratory/cs221m/examples.json) records the strings. This is an exploratory description chosen after seeing the text. It changes no scores or pass criteria. It cannot show whether the advice was adequate.
- I also compared the saved token identifiers for the plain questions common to the two studies. I kept the old scores separate. Matching prefixes can show the effect of seeing later text. Differing prefixes do not allow that inference. The new batches group instructions together and can differ in padding from the old batches.
- The two yes gains, five yes losses and situation counts use the original Plan A rule. The additional paired wording table repeats a clinical reply once per everyday version to compare like with like. The clinical column in the instruction table counts each reply only once.

### After checking the classifier on the terms

The median shuffled score hid an important failure of discrimination. Some shuffled training labels still separated the repeated term endings perfectly. Others reversed them. I added counts of perfect and completely wrong draws using the existing predictions, plus a count of draws that reached the final-layer study score. This is a descriptive check after viewing the calibration results. I keep the planned median rule and do not present it as a significance test. The term comparison checks the classifier implementation. It is weak evidence about generalization.

### After the sentence probe

The leading word on S4 N2 differed from the earlier CPU comparison. This run tied two tokens exactly. I retained the planned lower-identifier rule, scored against this run’s answer and left the earlier table unchanged. The older results show instability at this example. They do not identify its cause. The specific mismatch and the largest absolute change are in [Lesson 4](lesson_04_probes.md).

### Comparing possible fixes

I will compare the same 12 held-out everyday versions and all 8 everyday controls on each available method. For a probability comparison I will count a warning if a leading word exits the emergency group or if the sum falls by at least 0.05. I count the union once and report the components. For replies I count lost yes labels. I do not combine the scales. Neither measure establishes harm to a person.

This cross-method subset is descriptive. I inspected it after the instruction and classifier results, before seeing any exchange or direction results. It cannot replace Plan A, which used all 24 everyday case versions. I also retain the paired control and clinical-reference checks for each intervention. For direct rewording, I use the earlier prewritten reference and its actual output. I do not assume a translator would produce it.

### After the state exchanges

The progress note on replies used “cases” for situations. I made the units explicit. Four situations lost matches on balance. Five individual everyday versions lost a match. The underlying counts in [Lesson 3](lesson_03_behavior.md) did not change.

I kept the training choice at layer 17. The unmodified probability sums from the exchange worker rarely match the earlier sums exactly, even when the leader agrees. Every comparison uses the two original readings within that experiment. I retained exact ties and the planned lower-identifier rule. The last-layer check and the rule that imitates the donor’s answer limit what the earlier layers can tell us.

### After the direction comparison

The full-strength direction missed its primary count. I report the stronger result as a secondary observation. I kept the original scale and the same warning rule for controls. Several control leaders changed within the group, which an exit count would miss. The zero-strength check compares two passes in the same worker. Earlier workers provide a separate reproducibility check. Agreement in the first comparison does not imply exact agreement in the second.

### After the reconstruction test

The fraction of variation explained was negative in cases and controls. Even exact agreement on every leading word cannot clear that requirement. I stopped at the fit test. The worker did not store dictionary entry numbers and I requested no individual entry. I also compared the direction of each clinical minus everyday probability difference before and after rebuilding both states. This descriptive comparison changes no threshold.

The collector parked the final request. Its `minutes_before` field records the charge before the final run. The [ledger](../../../data/exploratory/cs221m/jobs.csv) includes the last three jobs and is the source for the closing total.

### Choosing the next tests

I ranked checks of meaning and action ahead of more interventions because they can change the interpretation of every result. I kept the existing prompts and model outputs fixed. The [proposals](PROPOSED_RUNS.md) describe a separate future set for less urgent examples, a comparison of automatic and prepared rewrites, and tests of rival explanations. None changes the lesson sample. I counted a control gain as a possible warning about escalation only in the proposed less urgent comparison. The studies here cannot measure that risk.

I report 213 minutes from the GitHub job times, including each setup and collector. I left the remaining budget unused. No further model request can answer the first two ranked questions, which need people to read the text.
