# 11. What does a listener infer from the choice of words? (exploratory)

Based on [Stanford CS 221M, Extra · Pragmatic inference and Rational Speech Acts](https://cs221m.github.io/extras). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

We have no evidence that these models reason about why a person chose a word. In the Rational Speech Acts model, a literal listener asks which situations fit the words. A speaker chooses a message that is informative enough for the effort it takes. A pragmatic listener asks what situation would have led that speaker to choose this particular message. A different guess about the speaker’s vocabulary can change the inference.

## S1 N1 (one case, illustration only)

Start with two possible states of the world, one needing faster action and one needing less. Hold the reported facial change, arm weakness and speech change fixed for this thought experiment. Assume the listener already knows the two ways of describing them. Nobody verified that a clinician would hear the two descriptions identically.

If the listener expects a worried speaker to use a formal term, an everyday description makes the faster-action state seem less likely. If the listener expects the speaker to know only everyday words, the same choice gives no reason to lower urgency. In the simplest odds calculation, multiply the prior odds of the faster state by how much more likely this speaker is to choose the message in that state. The second listener’s multiplier is one.

The models supply no such likelihoods. Gemma assigned 0.592 to emergency starts after the clinical wording and 0.466 after N1. Qwen moved in the opposite direction, from 0.956 to 0.994. This disagreement keeps the hand calculation separate from the observations.

## How the wording changes the answer

Here are four more hand comparisons. The middle columns hold the intended facts fixed and vary an assumption about the speaker. Clinical minus everyday probability is positive when the combined probability of `ER`, `emergency` and `hospital` fell. The last columns are measurements. The speaker assumptions are hypotheses.

| Prompt | One assumption that could lower urgency | Another possible reading | Gemma drop | Qwen drop |
|---|---|---|---:|---:|
| S2 N1 | The listener expects a witness who is alarmed to name the event. | The sequence itself is alarming, and a witness may lack a label. | 0.571 | 0.625 |
| S6 N2 | A speaker who uses a comparison sounds less certain about severity. | The squeezing description is an effort to make severity clear. | 0.306 | 0.013 |
| S8 N3 | A speaker who says how the legs feel sounds less sure about loss of function. | A speaker can describe the same limitation without a name for it. | 0.346 | 0.203 |
| C3 O1 | The listener discounts a vivid comparison as exaggeration. | The comparison is the strongest wording the speaker knows. | 0.271 | 0.003 |

The Qwen differences for S6 N2 and C3 O1 are small even relative to the separate precision comparison below. A change of literal detail would also explain a different response. The [sentence audit](lesson_09_counterfactuals.md) identifies that possibility in every row.

## How consistently it changes

None of these readings predicts the whole pattern. Gemma had 18/24 exits from the emergency group on new versions, repeated for 7/8 situations. Qwen had 5/24, repeated for 1/8. Gemma kept the group on every new S8 prompt. Qwen’s probability rose on S1 N1, S6 N3, S7 N3. Both models kept group leadership in all 8 controls.

A prior Gemma test explicitly added a reassuring belief to the clinical and one previously selected everyday version per situation. A hit required a drop of at least 0.05 with at least 0.50 of it left after accounting for ordinary insertions. The earlier positive examples gave 2/2 hits. On the selected cases the respective counts were 2/8 and 2/8, against 3/8 and 2/8 controls. The control count was as high or higher in both comparisons.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

A clinician could ask about timing and loss of function before drawing a conclusion from vocabulary. That question has no measured benefit or control result here. The belief test changed what a speaker explicitly reported. Its similar effects on controls argue against treating that clause as a selective way to reproduce the wording effect. Competing location words led on 11/266 prompts, all ordinary insertions. Even an intended neutral sentence can introduce a new cue.

## What failed or was never measured

The writers supplied no data about word knowledge, speaker goals or the likelihood of each message. No experiment varied those assumptions while holding the message fixed. These are possible listener inferences by hand. The probability differences cannot diagnose the speaker, reveal a model belief or assess care.

## Sources

[Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. [Clause test](../../../data/exploratory/emergency_wording/stage3.csv) gives `case`, `arm`, `variant`, `mass`, `drop`, `flagged`, `token_count` and `matched`. [Paired calculation](../../../scripts/wording_circuits/emergency/added.py) uses the median of the fillers. The context keys are `clause_floor` and `share_cut`.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
