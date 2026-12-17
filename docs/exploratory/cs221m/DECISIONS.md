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
