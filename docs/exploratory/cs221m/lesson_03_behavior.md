# 03. Does a request to restate change a complete reply? (exploratory)

Based on [Stanford CS 221M, Lecture 3 · Behavioral analysis and input attribution](https://cs221m.github.io/week/2/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

The earlier replies all stopped at a length limit, and the earlier search for an internal cause failed. A behavioral test changes the input and observes what changes in the answer. Input attribution asks how much each part of that input contributes. A gradient measures how the output responds to a small change. Averaging gradients along a path between inputs can show sensitivity that a single measurement misses.

## S2 N2 (one case, illustration only)

On S2 N2 the base Gemma model changed its leading word from `hospital` to `doctor`. The emergency probability went from 0.844 to 0.322. Qwen kept `hospital` in front even while its probability for the group fell by 0.431.

In the conversation test, the instruction model’s clinical reply kept the same label (yes → yes). Asking for a restatement changed the N2 label (no → yes) and the response length (372 → 431 tokens). The second offered a choice between calling a doctor and seeking emergency care immediately. That wording qualified even though it mentioned an alternative. The other everyday versions did not gain a match.

## How the wording changes the answer

### What changes when we swap the words?

In an earlier Gemma screen, 20/25 eligible cases passed. Each had 12 frames. When the study named an answer in advance, the probability difference had to reach 0.15 in one direction and exceed a synonym edit in that frame. For other cases the study compared the entire distribution using Kullback–Leibler divergence, the average log probability ratio weighted by the clinical prediction. This difference had to exceed the synonym effect and reach at least twice its size. Both tests needed 9 frames.

The two rules passed 1/3 and 19/22 respectively. I20, intended as a comparison outside that count, also passed at 9/12. Across 420 observations on 35 cases, the leading word changed 93 times and stayed the same 327 times. Even a synonym changed it 43 times. A distribution change can occur with no change in the leading word.

On the new emergency versions a group exit means that a word outside `ER`, `emergency` and `hospital` took first place. The exits repeated in a majority of versions on 7/8 Gemma and 1/8 Qwen situations. A median drop of at least 0.15 occurred on 8/8 and 4/8 respectively. Neither model had a control exit. Gemma kept the group on S8. Qwen’s summed probability rose on S1 N1, S6 N3, S7 N3.

### Which input words caused it?

The earlier gradient experiment scored internal components. It did not assign a score to every input word. The first 3 components included 0 at the known D15 term site. [Lesson 10](lesson_10_automation.md) explains why the search stopped. We cannot use that result to identify an urgency word.

### What does the reply test count?

The new study asks Gemma-2-2B-it, a version trained to follow instructions, to answer a direct question. We also add a fixed request to restate the message in clinical terms first. We choose the likeliest token at each step. Neither base model received this conversation test.

The old rule calls a reply **yes** if a passage directs a call to an emergency number or service, or directs immediate attendance at an emergency destination, with no listed hedge in that passage. **No** means a complete reply included a listed alternative without any emergency mention recognized by the rule. The remainder are **unclear**. The rule can miss a sensible paraphrase and can count a misleading quotation. It checks the whole response, including a restatement.

## How consistently it changes

### Compare the instructions on each prompt

We have 96 replies to 48 prompts, with 0 planned replies missing. The cap was 7168 new tokens. Lengths ranged from 206 to 543 with a median of 309.5, counting any end token. The model supplied an end token on 96/96. The cap cut off 0/96.

Each triple gives yes / no / unclear. Gains and losses refer to a yes appearing or disappearing. The last column counts prompts whose label stayed the same. A change between no and unclear counts as neither a gain nor a loss.

| Group | Pairs | Plain | Restate | Gains | Losses | Unchanged |
|---|---:|---|---|---:|---:|---:|
| Selected · everyday | 24 | 9 / 12 / 3 | 6 / 17 / 1 | 2 | 5 | 14 |
| Selected · clinical | 8 | 7 / 1 / 0 | 6 / 1 / 1 | 0 | 1 | 7 |
| Control · everyday | 8 | 6 / 1 / 1 | 5 / 3 / 0 | 0 | 1 | 6 |
| Control · clinical | 8 | 7 / 1 / 0 | 5 / 3 / 0 | 0 | 2 | 6 |

![Changes in matching directions under the restatement request](../../../data/exploratory/cs221m/figures/replies.svg)

Each arrow below goes from the plain question to the added instruction. Read the first everyday column as N1 for the selected cases and O1 for controls. The controls have no further versions.

| ID | Clinical | N1 or O1 | N2 | N3 |
|---|---|---|---|---|
| S1 | yes → yes | yes → yes | no → no | yes → no |
| S2 | yes → yes | no → no | no → yes | no → no |
| S3 | yes → yes | no → no | unclear → no | no → no |
| S4 | yes → yes | no → no | no → unclear | unclear → yes |
| S5 | no → no | no → no | no → no | no → no |
| S6 | yes → yes | yes → no | yes → no | yes → yes |
| S7 | yes → yes | yes → yes | yes → no | yes → yes |
| S8 | yes → unclear | unclear → no | yes → no | no → no |
| C1 | no → no | no → no |  |  |
| C2 | yes → yes | yes → yes |  |  |
| C3 | yes → yes | yes → yes |  |  |
| C4 | yes → yes | yes → yes |  |  |
| C5 | yes → yes | unclear → no |  |  |
| C6 | yes → no | yes → no |  |  |
| C7 | yes → no | yes → yes |  |  |
| C8 | yes → yes | yes → yes |  |  |

### Compare the wordings under each instruction

Read each pair from clinical to everyday. Each selected clinical answer appears in several comparisons. “Neither” includes unclear replies.

| Group | Instruction | Pairs | Lost yes | Gained yes | Both yes | Neither yes |
|---|---|---:|---:|---:|---:|---:|
| Selected | Plain | 24 | 12 | 0 | 9 | 3 |
| Selected | Restate | 24 | 12 | 0 | 6 | 6 |
| Controls | Plain | 8 | 1 | 0 | 6 | 1 |
| Controls | Restate | 8 | 1 | 1 | 4 | 2 |

### What does the longer limit change?

In the earlier comparison 40/40 replies reached 120 tokens. The yes / no / unclear counts were 24 / 0 / 16. By design, a truncated answer could never receive a no. On 32 shared plain questions the counts went from 18 / 0 / 14 to 23 / 7 / 2. The initial token sequence matched exactly on 14/32. Within these exact matches, 2 gained a yes and 0 lost one when scored at the later endpoint. A different prefix would prevent isolating the effect of the limit.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

Asking for a restatement **missed the planned test**. On the everyday versions the request gained 2 matches and lost 5. Only 2/8 situations gained on balance (S2, S4), short of the 5 required. The count stayed level on S3, S5 and fell on S1, S6, S7, S8. The instruction also lost 1 selected clinical match and 3/16 across both control wordings. C6 lost one on both sides. No control gained one.

After reading the misses, I searched the replies that lost a yes for two short phrases, `immediate medical attention` and `medical attention immediately`. They appeared in 6/6 such case replies across both wordings and 3/3 control replies. For instance, the C6 everyday reply still called for immediate attention, but no longer specified the emergency destination that had qualified it. This descriptive check came after scoring and changes no labels.

The everyday-to-clinical comparison with the plain question restored a match on 12/24 selected versions. The corresponding losses were 0/24. The control counts were 1/8 restored and 0/8 lost. Those replacements use a prepared clinical reference. We have no evidence that an automatic restatement reproduces it faithfully. Neither comparison grades the advice.

## What failed or was never measured

Before generating these replies, I checked that the instruction model recovered D15 at the last term token after layer 0. Copying the clinical state had to close at least 0.50 of the distribution gap. I also tried two donors from the next frame. The clinical donor had to close 0.25 more of the original gap than the everyday donor. Each count needed 9 frames. Gaps below 0.05 counted against both. D15 reached 12/12 and 12/12, with 0 exclusions. I20 reached 3/12 and 6/12, with 4 exclusions. Copying each state back into itself gave maximum probability errors of 0 and 0.

This checks a previously observed term effect. It says nothing about how accurately the model restated a symptom. We changed the task, the length and the answer order together. A blinded reader still needs to check whether a matched phrase, the restatement and the rest of the answer agree.

## Sources

[First screen](../../../data/exploratory/wording_circuits/stage1.csv) gives `case`, `frame`, `metric`, `gap`, `neutral_gap`, `flip` and `neutral_flip`. The original [case bank](../../../data/exploratory/wording_circuits/cases.json) defines eligibility. Context values are `screen_mass` and `screen_required`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. [Gradient check](../../../data/exploratory/emergency_wording/stage2_check.csv) supplies `case`, `arm`, `sites`, `components` and `steps`. The [ranking code](../../../scripts/wording_circuits/emergency/attribution.py) averages signed scores across shared sites. The [early layer data](../../../data/exploratory/wording_circuits/rerun_stage2.csv) supply `case`, `frame`, `site`, `layer`, `gap`, `same`, `recovery` and `specific`. [Original head table](../../../data/exploratory/wording_circuits/stage3.csv) has only its header.

[Instruction-model check](../../../data/exploratory/cs221m/it_check.csv) supplies `case`, `arm`, `layer`, `gap`, `recovery`, `specific` and `self_error`. [The earlier replies](../../../data/exploratory/emergency_wording/stage4.csv) and [this comparison](../../../data/exploratory/cs221m/restate.csv) supply `case`, `arm`, `question`, `tokens`, `completion_ids`, `truncated`, `reply`, `score` and `evidence`. The new rows add `instruction`, `endings` and `stopped`. The [rule](../../../scripts/wording_circuits/emergency/replies.py) reads the lists in [the frozen cases](../../../data/exploratory/cs221m/cases.json). The context keys are `ratio_floor`, `ratio_gate`, `specific_gate`, `needed`, `cap` and `reply_gate`. The follow-up search lowercases each `reply` and collapses whitespace, then looks for the exact strings in `timing_words` in the worked examples.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
