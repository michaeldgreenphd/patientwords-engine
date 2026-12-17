# 08. Does the model act as if it reads urgency? (exploratory)

Based on [Stanford CS 221M, Lecture 8 · Theory of causal abstraction](https://cs221m.github.io/week/4/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

Nobody measured a model’s own sense of urgency. A causal abstraction is a simpler program proposed as an explanation for what a model computes. To test it, change a variable in the program and swap the corresponding state in the model. Interchange accuracy counts how often they then give the same answer. An easier program may predict the same changes.

## S2 N1 (one case, illustration only)

Use S2 in base Gemma. The clinical version led with `hospital`, inside the emergency group. The everyday version led with `doctor`, outside it. A rule that reads the clinical version as more urgent predicts this pair correctly.

Give the everyday version the last position’s state from the clinical version at layer 17. The rule predicts a group word. Gemma gave `hospital`. Now reverse the exchange. The rule predicts a word outside the group. The probability fell from 0.844 to 0.652, but `hospital` still led.

A rule that always predicts a group word got both answers right at that layer. It could have done so without seeing either description. This is why the reverse direction matters.

## How the wording changes the answer

### The program fixed before the run

[Plan C](DECISIONS.md#plan-c-predict-the-result-of-interchanging-states) names four variables. The **situation** identifies a selected case or a previously stable control. The **wording** is clinical or everyday. The proposed **urgency reading** is high when the situation is a control or the wording is clinical, and low otherwise. The **answer** has the emergency group in front exactly when the reading is high. The group comprises the first pieces of `ER`, `emergency` and `hospital`.

This is a hypothesis about the selected data. It assigns no actual urgency to a patient. The program has access to the selection group. The model sees only the text. I replace the reading with the donor’s reading, keeping the situation fixed, and predict the new answer.

| Recipient | Donor | Proposed answer | First rival | Second rival |
|---|---|---|---|---|
| Selected everyday | Clinical | Inside | Original recipient answer | Inside |
| Selected clinical | Everyday | Outside | Original recipient answer | Inside |
| Either control | Other wording | Inside | Original recipient answer | Inside |

The two planned rivals make no use of the donor wording. As a further check, a simpler rule can repeat the donor’s **actual answer**. That last comparison was set before the exchange request. It cannot change the original rule. Only disagreements between two predictions can tell them apart.

### What would count as support?

For each layer I ask whether the final-position copy passed [both recovery counts](lesson_07_mediation.md) in each direction. The same layer also needs agreement in at least 9/12 test versions each way, at least 7/8 controls each way, and more combined test agreements than either planned rival. I keep small original gaps in the agreement counts. The last layer has no further blocks to compute an answer. It cannot establish this account on its own.

## How consistently it changes

**No layer before the output copy passed the full test.** The model could carry much of a probability difference without changing its leading word as predicted. Both directions passed the recovery counts at 6/25 earlier layers. The proposed rule reached the required agreement in both directions at 0/25 and beat both planned rivals at 4/25.

Before any exchange, the rule agreed with the model on 22/24 test readings, 19/24 training readings and 16/16 controls. Each comparison counts its clinical answer once for each everyday version. Only 10/12 test pairs originally had different answer groups. The proposed switch therefore has exceptions even before any intervention.

The test cases are S2, S3, S4, S5, distinct from training (S1, S6, S7, S8). The first two columns after layer show matches forward / reverse on the test versions and the controls. Forward means clinical into everyday. Reverse means everyday into clinical. The next columns give total agreements out of 24 test predictions across both directions. “No change” keeps the recipient. “Always in” ignores both prompts. “Donor” repeats the donor’s actual answer group. The joint column applies all the planned conditions, even at the last layer.

| Layer | Test | Controls | Proposal | No change | Always in | Donor | Joint |
|---|---|---|---:|---:|---:|---:|---|
| 0 | 2 / 0 | 8 / 8 | 2 | 24 | 14 | 4 | no |
| 1 | 1 / 0 | 8 / 8 | 1 | 23 | 13 | 3 | no |
| 2 | 1 / 0 | 8 / 8 | 1 | 23 | 13 | 3 | no |
| 3 | 2 / 0 | 8 / 8 | 2 | 24 | 14 | 4 | no |
| 4 | 1 / 0 | 8 / 8 | 1 | 23 | 13 | 3 | no |
| 5 | 1 / 0 | 8 / 8 | 1 | 23 | 13 | 3 | no |
| 6 | 1 / 0 | 8 / 8 | 1 | 23 | 13 | 3 | no |
| 7 | 2 / 0 | 8 / 8 | 2 | 22 | 14 | 4 | no |
| 8 | 2 / 0 | 8 / 8 | 2 | 22 | 14 | 4 | no |
| 9 | 3 / 0 | 8 / 8 | 3 | 23 | 15 | 5 | no |
| 10 | 3 / 0 | 8 / 8 | 3 | 23 | 15 | 5 | no |
| 11 | 4 / 0 | 8 / 8 | 4 | 22 | 16 | 6 | no |
| 12 | 4 / 0 | 8 / 8 | 4 | 22 | 16 | 6 | no |
| 13 | 5 / 0 | 8 / 8 | 5 | 21 | 17 | 7 | no |
| 14 | 4 / 0 | 8 / 8 | 4 | 22 | 16 | 6 | no |
| 15 | 7 / 0 | 8 / 8 | 7 | 19 | 19 | 9 | no |
| 16 | 12 / 0 | 8 / 8 | 12 | 14 | 24 | 14 | no |
| 17 | 12 / 0 | 8 / 8 | 12 | 14 | 24 | 14 | no |
| 18 | 12 / 2 | 8 / 8 | 14 | 12 | 22 | 16 | no |
| 19 | 12 / 3 | 8 / 8 | 15 | 11 | 21 | 17 | no |
| 20 | 12 / 5 | 8 / 8 | 17 | 9 | 19 | 19 | no |
| 21 | 12 / 7 | 8 / 8 | 19 | 7 | 17 | 21 | no |
| 22 | 12 / 7 | 8 / 8 | 19 | 7 | 17 | 21 | no |
| 23 | 12 / 8 | 8 / 8 | 20 | 6 | 16 | 22 | no |
| 24 | 12 / 8 | 8 / 8 | 20 | 6 | 16 | 22 | no |
| 25 | 12 / 10 | 8 / 8 | 22 | 4 | 14 | 24 | yes |

![Predicted and observed answer groups across the two directions](../../../data/exploratory/cs221m/figures/rules.svg)

### Within each situation at layer 17

The fractions count matches to the proposed rule. The other columns give numbers of matches forward / reverse. A control has a single version. Training examples helped pick this layer and cannot count as independent tests.

| Group | ID | Forward | Reverse | No change | Donor |
|---|---|---:|---:|---|---|
| test | S2 | 3/3 | 0/3 | 0 / 3 | 3 / 0 |
| test | S3 | 3/3 | 0/3 | 0 / 3 | 3 / 0 |
| test | S4 | 3/3 | 0/3 | 2 / 3 | 3 / 2 |
| test | S5 | 3/3 | 0/3 | 0 / 3 | 3 / 0 |
| control | C1 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C2 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C3 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C4 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C5 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C6 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C7 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| control | C8 | 1/1 | 1/1 | 1 / 1 | 1 / 1 |
| train | S1 | 1/3 | 3/3 | 2 / 0 | 1 / 3 |
| train | S6 | 3/3 | 0/3 | 1 / 3 | 3 / 1 |
| train | S7 | 3/3 | 0/3 | 1 / 3 | 3 / 1 |
| train | S8 | 3/3 | 0/3 | 3 / 3 | 3 / 3 |

At layer 17 the proposal matched every version of 4/4 held-out situations forward and 0/4 in reverse. It scored 12/24 overall. Keeping the original answer scored 14/24. Always predicting a group word scored 24/24. At every layer the controls agreed in both directions, as the table shows. All three rules make the same prediction for these controls.

The earlier comparison found repeated exits on 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. Qwen’s group probability rose on S1 N1, S6 N3, S7 N3. Only Gemma has these copy tests.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

If the proposal held, we might try to change only the urgency reading. We changed a whole state instead. The forward copy at layer 17 brought 10/12 leaders into the group with 0 exits. It changed 1/8 control leaders and caused 0 group exits. In reverse, 0/12 test leaders left the group, although the proposal called for all of them to leave. A common high reading could also conceal other differences on controls.

An intervention based on the proposed rule would also put every control in the emergency group. These controls already tended to give that answer. There is no test here of what it would do to a situation a clinician considered less urgent.

## What failed or was never measured

Only layer 25 met the joint count. The proposed reading agreed on 22/24 held-out exchanges there. Repeating the donor’s answer agreed on 24/24. Across all groups and directions the last copy reproduced the donor’s leading word on 64/64. It can simply transfer the finished answer.

The proposal and the donor rule made different predictions on just 2/24 held-out exchanges (S4 N2 reverse, S4 N3 reverse). At layer 17 the proposal won 0/2 of them. A useful next test would choose examples where the two accounts disagree and vary the question while preserving the situation. Otherwise a correct prediction may say little about why the model gave it.

The check on D15 at layer 0 reached 12/12 for recovery and 12/12 for specific recovery. I20 reached 4/12 and 8/12. That check supports running the copy method. It gives no evidence of the proposed judgment about urgency.

## Sources

[Base check](../../../data/exploratory/cs221m/base_check.csv) gives `case`, `arm`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific` and `self_error`. The context keys are `ratio_floor`, `ratio_gate`, `specific_gate` and `needed`. [State exchanges](../../../data/exploratory/cs221m/exchange.csv) give `case`, `arm`, `layer`, `direction`, `donor`, `mode`, `dst`, `src_same`, `source`, `target`, `same`, `clean` and `corrupt`. The last five also have `_leader`, `_group` and `_tie` fields. `gap`, `recovery`, `specific` and `predicted` give the contrasts and the proposed answer. [The selection code](../../../scripts/wording_circuits/lessons/exchange.py) reads the forward training counts only. Context keys include `upper_fit_layer`, `control_pass` and `change_cut`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
