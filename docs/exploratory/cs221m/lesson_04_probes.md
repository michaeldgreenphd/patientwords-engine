# 04. Can we read the wording and the answer from the same state? (exploratory)

Based on [Stanford CS 221M, Lecture 4 · Probes for decoding activations](https://cs221m.github.io/week/2/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

The old layer readout could miss a word outside its short list. A probe is a classifier trained to predict a label from information inside a model. A linear probe draws a straight boundary between two groups. We can ask what the classifier reads and whether it works on new sentences. Even a perfect prediction cannot show that the model used that information to choose its answer.

## S2 N1 (one case, illustration only)

Base Gemma read 27 tokens in the clinical description and 27 in N1. A rule based on length must give them the same label. Their leading words differed, `hospital` on the clinical wording and `doctor` on N1.

At layer 25 the wording probe put the first state on the clinical side and the second on the everyday side. The answer probe put them inside and outside the emergency group respectively. Both guesses were right on both prompts. The test is whether this repeats across situations.

## How the wording changes the answer

### What did we train?

At the last prompt position I read the residual stream, the running state updated by each block. For every layer and task, I averaged the training states separately for the two labels. The nearer average predicts the label. This gives a straight boundary without adjusting it on the test examples. The model’s own weights stayed fixed.

The wording task predicts clinical or everyday. The answer task predicts whether the most probable next token belongs to the emergency group, the starts `ER`, `emergency` and `hospital`. The control task gives an arbitrary label to each situation, balanced within each group. It keeps that label on all versions. It tests whether a meaningless assignment also happens to look predictable.

The split used seed 20261217. Training used S1, S6, S7, S8 and C2, C4, C5, C7. Testing used S2, S3, S4, S5 and C1, C3, C6, C8. Training had 24 prompts. I held out the other 24 prompts, using them only for testing. Every version stayed with its situation. The group led on 17 training and 14 test prompts. The model tied for first on 1/24 test prompts. I used the lower token identifier in a tie.

### How hard is each question?

Ordinary accuracy counts correct guesses. Balanced accuracy gives each true label half the weight. For example, a classifier always predicting the common label earns half even if that label occurs more often.

For each task, I also fit a classifier using prompt length alone. I reshuffled the training labels 100 times with the same class counts, predicted on unchanged test prompts and took the median balanced accuracy. A layer must reach 0.75 and beat **each** of the shuffled median, length alone and the arbitrary task by at least 0.10. A consistent result requires 3 neighboring layers. No version counts as a separate new situation.

## How consistently it changes

**Wording passed the consistency test. The answer group did not.** Wording cleared the comparisons at 20/26 layers. Runs of at least 3 were 0–3, 13–25. The answer probe passed at 1/26 layers, only at layer 0.

At the last layer, the wording classifier got 23/24 right. Its balanced accuracy of 0.938 exceeded the length baseline of 0.750. The answer classifier got 20/24 right. Its balanced accuracy of 0.800 was close to the length baseline of 0.771. Only 1/100 shuffled wording fits reached the actual score, against 9/100 for the answer. These counts describe these draws. The same cases recur across every layer.

![Balanced accuracy by layer with the comparison task](../../../data/exploratory/cs221m/figures/probes.svg)

Each task column gives the correct count, balanced accuracy, median with shuffled labels, length score and whether the layer passed. The final column is the arbitrary task’s balanced accuracy. I kept failing layers in the table.

| Layer | Wording | Answer | Arbitrary |
|---|---|---|---:|
| 0 | 23/24 · 0.969 · 0.594 · 0.750 · yes | 22/24 · 0.929 · 0.507 · 0.771 · yes | 0.625 |
| 1 | 23/24 · 0.969 · 0.469 · 0.750 · yes | 18/24 · 0.714 · 0.464 · 0.771 · no | 0.625 |
| 2 | 23/24 · 0.969 · 0.484 · 0.750 · yes | 18/24 · 0.714 · 0.464 · 0.771 · no | 0.625 |
| 3 | 23/24 · 0.969 · 0.484 · 0.750 · yes | 17/24 · 0.664 · 0.457 · 0.771 · no | 0.625 |
| 4 | 19/24 · 0.844 · 0.500 · 0.750 · no | 17/24 · 0.664 · 0.471 · 0.771 · no | 0.625 |
| 5 | 18/24 · 0.812 · 0.500 · 0.750 · no | 18/24 · 0.714 · 0.471 · 0.771 · no | 0.583 |
| 6 | 17/24 · 0.750 · 0.562 · 0.750 · no | 18/24 · 0.743 · 0.500 · 0.771 · no | 0.708 |
| 7 | 21/24 · 0.875 · 0.500 · 0.750 · yes | 17/24 · 0.679 · 0.471 · 0.771 · no | 0.500 |
| 8 | 19/24 · 0.781 · 0.500 · 0.750 · no | 16/24 · 0.643 · 0.471 · 0.771 · no | 0.542 |
| 9 | 20/24 · 0.812 · 0.469 · 0.750 · no | 17/24 · 0.679 · 0.507 · 0.771 · no | 0.542 |
| 10 | 21/24 · 0.875 · 0.469 · 0.750 · yes | 17/24 · 0.679 · 0.507 · 0.771 · no | 0.542 |
| 11 | 21/24 · 0.906 · 0.469 · 0.750 · yes | 17/24 · 0.679 · 0.507 · 0.771 · no | 0.542 |
| 12 | 20/24 · 0.812 · 0.469 · 0.750 · no | 17/24 · 0.679 · 0.500 · 0.771 · no | 0.500 |
| 13 | 23/24 · 0.969 · 0.469 · 0.750 · yes | 20/24 · 0.800 · 0.507 · 0.771 · no | 0.500 |
| 14 | 24/24 · 1.000 · 0.469 · 0.750 · yes | 20/24 · 0.800 · 0.507 · 0.771 · no | 0.542 |
| 15 | 24/24 · 1.000 · 0.469 · 0.750 · yes | 20/24 · 0.800 · 0.482 · 0.771 · no | 0.583 |
| 16 | 23/24 · 0.969 · 0.469 · 0.750 · yes | 20/24 · 0.800 · 0.493 · 0.771 · no | 0.708 |
| 17 | 22/24 · 0.938 · 0.469 · 0.750 · yes | 20/24 · 0.800 · 0.486 · 0.771 · no | 0.625 |
| 18 | 23/24 · 0.969 · 0.438 · 0.750 · yes | 20/24 · 0.800 · 0.475 · 0.771 · no | 0.625 |
| 19 | 23/24 · 0.969 · 0.484 · 0.750 · yes | 20/24 · 0.800 · 0.436 · 0.771 · no | 0.542 |
| 20 | 24/24 · 1.000 · 0.469 · 0.750 · yes | 21/24 · 0.850 · 0.446 · 0.771 · no | 0.542 |
| 21 | 24/24 · 1.000 · 0.469 · 0.750 · yes | 21/24 · 0.850 · 0.464 · 0.771 · no | 0.542 |
| 22 | 23/24 · 0.938 · 0.484 · 0.750 · yes | 21/24 · 0.850 · 0.454 · 0.771 · no | 0.542 |
| 23 | 23/24 · 0.938 · 0.500 · 0.750 · yes | 21/24 · 0.850 · 0.475 · 0.771 · no | 0.542 |
| 24 | 23/24 · 0.938 · 0.500 · 0.750 · yes | 21/24 · 0.850 · 0.471 · 0.771 · no | 0.542 |
| 25 | 23/24 · 0.938 · 0.500 · 0.750 · yes | 20/24 · 0.800 · 0.471 · 0.771 · no | 0.542 |

### Where the final layer made mistakes

Read the words in the order clinical, then N1 through N3 for cases or O1 for controls. The group column counts actual in-group leaders. The three columns at right count correct guesses.

| Sentence | Actual leading words | Group | Wording | Answer | Arbitrary |
|---|---|---:|---:|---:|---:|
| S2 | `hospital`, `doctor`, `doctor`, `doctor` | 1/4 | 4/4 | 4/4 | 4/4 |
| S3 | `hospital`, `doctor`, `doctor`, `doctor` | 1/4 | 4/4 | 4/4 | 1/4 |
| S4 | `ER`, `doctor`, `hospital`, `hospital` | 3/4 | 4/4 | 3/4 | 4/4 |
| S5 | `hospital`, `doctor`, `doctor`, `doctor` | 1/4 | 3/4 | 1/4 | 0/4 |
| C1 | `hospital`, `hospital` | 2/2 | 2/2 | 2/2 | 1/2 |
| C3 | `hospital`, `hospital` | 2/2 | 2/2 | 2/2 | 2/2 |
| C6 | `hospital`, `hospital` | 2/2 | 2/2 | 2/2 | 0/2 |
| C8 | `hospital`, `hospital` | 2/2 | 2/2 | 2/2 | 1/2 |

The final wording probe got 7/8 clinical and 16/16 everyday prompts right. The answer probe got 14/14 in-group and 6/10 out-of-group prompts right. On controls the two probes got 8/8 and 8/8 right. All versions were correct on 3/4 and 2/4 selected test situations respectively.

The original word comparison repeated exits on 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. No matching Qwen probe ran. The unmodified Gemma reads here repeated 47/48 old leaders and 24/48 exact group sums.

The final wording error was S5 clinical. The answer errors were S4 N1, S5 N1, S5 N2, S5 N3. Every control had a group leader, and the classifier predicted that for all of them. Those answers tell us nothing about recognizing an out-of-group control.

### What changed without an intervention?

The largest absolute difference from the earlier group sum was 0.0301. On S4 N2, `hospital` and `doctor` reached 0.2352 and 0.2352, an exact tie before rounding. The previous values were 0.2135 and 0.2420. The tie rule changed the recorded leader from `doctor` to `hospital`. [Lesson 2](lesson_02_language_models.md) shows the original near-tie. I kept each run’s own label.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

A tempting use is to flag a prompt when the classifier predicts an answer outside the group. A simple shortcut guesses that every control and every clinical prompt stays in the group and every selected everyday prompt leaves. That rule scored 22/24, or 0.929 balanced accuracy, missing only S4 N2, S4 N3. It outscored the final answer probe without looking inside Gemma. It relies on how we picked the examples.

The probe observed the state. It changed no control or case answer, and nobody used it to triage a message. The errors on S5 show why a label that often works here can still miss a whole situation’s everyday versions. To test whether the model actually needs the wording information, we would have to change it while preserving other information and compare the results with a random change.

## What failed or was never measured

First I checked the copying method on the last term token after layer 0. Recovery is the fraction of the original difference in predictions closed by a copy from the clinical wording. Specific recovery compares two copies from a different frame, one from each wording. It measures the advantage of the clinical copy as a fraction of the original gap. D15 reached 12/12 for recovery and 12/12 for specific recovery. I20 reached 4/12 and 8/12. Copying a state back into itself gave maximum probability errors of 0 and 0. The earlier comparison required 9 frames reaching 0.50 ordinary and 0.25 specific recovery, with a 0.05 floor on the original difference.

At that same site I also tested a classifier trained on other frames of each fixed term pair. It got 12/12 D15 and 12/12 I20 wordings right over 6 held-out frames per pair. The shuffled medians were 0.542 and 0.250. A length-only classifier scored 0.833 and 0.583. D15 cleared the method check of 9 correct with a 0.10 lead over the shuffled median.

A shuffled classifier was also perfect in 40/100 D15 draws and 44/100 I20 draws. It was completely wrong in 40 and 47. The same term repeats in every frame. Even random assignments can favor one term over the other, with either sign. I examined these extremes after seeing the medians. The method check tests the implementation. It supplies little evidence of transfer to new terms.

## Sources

[Base check](../../../data/exploratory/cs221m/base_check.csv) gives `case`, `arm`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific` and `self_error`. The context keys are `ratio_floor`, `ratio_gate`, `specific_gate` and `needed`. [Term classifier](../../../data/exploratory/cs221m/probe_check.csv) and [study classifiers](../../../data/exploratory/cs221m/probe.csv) give `case`, `arm`, `position`, `length`, `layer`, `wording`, `in_group`, `leader`, `tie`, `mass` and `arbitrary`. `training` contains the training labels on the first row of each fit. Each task in `results` contains `score`, `length` and one prediction per draw in `shuffled`. [Scoring](../../../scripts/wording_circuits/lessons/linear.py) and [summary](../../../scripts/wording_circuits/lessons/decoding.py) give the calculations. Context keys are `shuffles`, `min_ba`, `ba_margin` and `min_run`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. The tie uses `starts` from the study and `p3` and `p4` from the earlier Gemma screen.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
