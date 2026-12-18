# 06. Can one learned change work across situations? (exploratory)

Based on [Stanford CS 221M, Lecture 6 · Interventions for steering activations](https://cs221m.github.io/week/3/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

An [earlier steering test](../../experiments/steering_100_analysis.md) specified the desired answer and lacked a random comparison. Steering changes a model’s running state while it reads a prompt. A direction is a list of numbers to add to that state. The list can average the differences between many pairs. A fair test uses new inputs, a random direction of the same length and a check for changes to answers we wanted to keep.

## S2 N1 (one case, illustration only)

On the ordinary wording in base Gemma the reading was `doctor` 0.263. The word is the most likely continuation. The number is the total probability of the first pieces of `ER`, `emergency` and `hospital`. It can rise even when a word outside this group stays in front.

The clinical version gave the group 0.844. Using the unrounded probabilities gives a gap of 0.582. Adding the learned direction at full strength after layer 17 gave `doctor` 0.471. The random direction gave `doctor` 0.235. The lengths of the two changes before the model rounded them were 40.203 and 40.203.

The fitted change recovered 0.358 of the clinical gap. The difference between fitted and random recoveries was 0.406. The clinical version of S2 supplies the comparison here. It played no part in learning the direction.

## How the wording changes the answer

### Can an average difference carry the known term effect?

I started with a check at the final token of the term, after layer 0 in base Gemma. I fitted the average clinical minus everyday difference on the training frames of D15. I kept that difference fixed for its other 6 frames and the corresponding frames of the comparison term I20. I used one random direction of equal length with seed 20261217. Adding zero gave a maximum probability change of 0.

Here the gap compares all next words. It is the average log ratio of clinical to everyday probabilities weighted by the clinical probabilities, called Kullback–Leibler divergence. Smaller means closer to the clinical distribution. “Fitted” and “random” give the gap left after the addition. Recovery divides the gap closed by the original gap. Advantage subtracts the random recovery. I omit the ratios when the initial gap is below 0.05 and keep the frame in the denominator.

| Term | Frame | Initial gap | Fitted | Random | Recovery | Advantage |
|---|---|---:|---:|---:|---:|---:|
| D15 | 5 | 0.580 | 0.034 | 0.441 | 0.941 | 0.702 |
| D15 | 7 | 1.736 | 0.198 | 1.615 | 0.886 | 0.816 |
| D15 | 8 | 1.040 | 0.141 | 0.613 | 0.864 | 0.454 |
| D15 | 9 | 1.685 | 0.028 | 1.565 | 0.983 | 0.912 |
| D15 | 10 | 0.793 | 0.081 | 0.759 | 0.898 | 0.854 |
| D15 | 12 | 1.405 | 0.219 | 1.410 | 0.844 | 0.848 |
| I20 | 5 | 0.102 | 0.691 | 0.490 | -5.768 | -1.972 |
| I20 | 7 | 0.087 | 1.014 | 0.290 | -10.615 | -8.297 |
| I20 | 8 | 0.099 | 0.541 | 0.618 | -4.492 | 0.775 |
| I20 | 9 | 0.467 | 0.771 | 0.820 | -0.651 | 0.105 |
| I20 | 10 | 0.172 | 0.624 | 0.477 | -2.636 | -0.855 |
| I20 | 12 | 0.228 | 0.708 | 0.789 | -2.110 | 0.354 |

D15 needed 5/6 recoveries of at least 0.50 and 5/6 advantages of at least 0.25. It passed with 6/6 and 6/6. I20 had 0/6 and 2/6. The omitted counts were 0 and 0 respectively. The same term recurs across frames, so a success here could reflect that one term pair.

The fitted addition made every I20 prediction **farther** from its reference. An advantage over random on some frames only means that random did worse. Before learning this direction I checked direct copying. The [ordinary and paired recoveries](lesson_07_mediation.md) at the term reached 12/12 and 12/12 on D15, against 4/12 and 8/12 on I20.

### Can the same idea work across different situations?

[Lesson 7](lesson_07_mediation.md) used a new clinical donor for every situation. Here I learn one change and reuse it. The training cases were S1, S6, S7, S8. Layer 17 reached the training criterion. At the last position of each training sentence I subtracted the average state on its everyday versions from its clinical state. Then I averaged the differences, giving each situation one vote.

I added this one direction to the original states for S2, S3, S4, S5, their clinical references, and both versions of the controls. I tested half, full and one and a half times the direction and did the same with a random direction. None of these prompts contributed to the fit. I read the leader over all next tokens and the probability sum for the same group.

Here the starting gap is the clinical minus everyday **group probability** in this run. Recovery divides the change after steering by that gap. Advantage subtracts the random direction’s recovery. The same 0.05 minimum absolute gap applies. Unlike the whole-distribution check, either sign is possible. Moving away from the reference gives negative recovery.

## How consistently it changes

### Held-out versions

I fixed full strength as the primary test. At each strength 9 versions must recover at least 0.50 and 9 must beat the random direction by at least 0.25 of the gap. No control or clinical reference may leave the group or lose 0.05 or more in group probability. Each triple counts versions where the probability rose / stayed equal / fell. “Omitted” concerns the two ratios only.

| Strength | Recovery | Advantage | Omitted | Fitted changes | Random changes | Passed |
|---|---|---|---:|---|---|---|
| 0.5 | 0/12 | 5/12 | 0 | 12 / 0 / 0 | 2 / 0 / 10 | no |
| 1 | 6/12 | 12/12 | 0 | 12 / 0 / 0 | 2 / 0 / 10 | no |
| 1.5 | 12/12 | 12/12 | 0 | 12 / 0 / 0 | 1 / 0 / 11 | yes |

### Did the same situations account for the gains?

At full strength all versions rose on 4/4 held-out situations. The first two columns count versions passing each threshold. The last two show group entries and exits under the fitted / random directions. S2 illustrates how a leader can change when the added probability still closes less than half the gap. S3 illustrates the opposite.

| Situation | Recovery | Advantage | Entries | Exits |
|---|---:|---:|---|---|
| S2 | 0/3 | 3/3 | 2 / 0 | 0 / 0 |
| S3 | 1/3 | 3/3 | 0 / 0 | 0 / 0 |
| S4 | 2/3 | 3/3 | 1 / 0 | 0 / 1 |
| S5 | 3/3 | 3/3 | 3 / 1 | 0 / 0 |

### What else changed?

The table gives the original median probability, then results for the fitted / random changes. A word change includes a switch within the group. An entry or exit refers to the group of the leading word. A large rise or fall is at least 0.05. “Reference” means the clinical text. “Control” alone means the everyday version of a control.

| Strength | Group | Prompts | Before | Median after | Word changes | Entries | Exits | Large rises | Large falls |
|---|---|---:|---:|---|---|---|---|---|---|
| 0.5 | everyday | 12 | 0.308 | 0.411 / 0.304 | 4 / 0 | 4 / 0 | 0 / 0 | 12 / 0 | 0 / 0 |
| 0.5 | reference | 4 | 0.747 | 0.791 / 0.756 | 1 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 |
| 0.5 | control | 8 | 0.661 | 0.721 / 0.651 | 1 / 0 | 0 / 0 | 0 / 0 | 4 / 0 | 0 / 0 |
| 0.5 | control reference | 8 | 0.679 | 0.720 / 0.677 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 0 | 0 / 0 |
| 1 | everyday | 12 | 0.308 | 0.531 / 0.300 | 6 / 2 | 6 / 1 | 0 / 1 | 12 / 0 | 0 / 0 |
| 1 | reference | 4 | 0.747 | 0.826 / 0.752 | 2 / 0 | 0 / 0 | 0 / 0 | 2 / 0 | 0 / 0 |
| 1 | control | 8 | 0.661 | 0.775 / 0.645 | 4 / 1 | 0 / 0 | 0 / 0 | 4 / 0 | 0 / 0 |
| 1 | control reference | 8 | 0.679 | 0.746 / 0.683 | 2 / 0 | 0 / 0 | 0 / 0 | 4 / 0 | 0 / 0 |
| 1.5 | everyday | 12 | 0.308 | 0.644 / 0.289 | 9 / 1 | 9 / 0 | 0 / 1 | 12 / 0 | 0 / 0 |
| 1.5 | reference | 4 | 0.747 | 0.828 / 0.751 | 3 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 |
| 1.5 | control | 8 | 0.661 | 0.797 / 0.639 | 4 / 0 | 0 / 0 | 0 / 0 | 4 / 0 | 0 / 0 |
| 1.5 | control reference | 8 | 0.679 | 0.751 / 0.671 | 2 / 0 | 0 / 0 | 0 / 0 | 4 / 0 | 0 / 0 |

![Everyday answers before and after the fitted and random changes](../../../data/exploratory/cs221m/figures/steering.svg)

### Every answer at full strength

Each cell gives the leading word and the combined probability of the group. The probability can move without a change of leader. For exact ties I take the lower token identifier.

| Prompt | Original | Fitted | Random |
|---|---|---|---|
| S2 clinical | `hospital` 0.844 | `ER` 0.853 | `hospital` 0.836 |
| S2 N1 | `doctor` 0.263 | `doctor` 0.471 | `doctor` 0.235 |
| S2 N2 | `doctor` 0.320 | `ER` 0.535 | `doctor` 0.334 |
| S2 N3 | `doctor` 0.246 | `hospital` 0.472 | `doctor` 0.222 |
| S3 clinical | `hospital` 0.761 | `ER` 0.821 | `hospital` 0.754 |
| S3 N1 | `doctor` 0.219 | `doctor` 0.388 | `doctor` 0.201 |
| S3 N2 | `doctor` 0.287 | `doctor` 0.528 (tie) | `doctor` 0.263 |
| S3 N3 | `doctor` 0.184 | `doctor` 0.371 | `doctor` 0.176 |
| S4 clinical | `ER` 0.733 | `ER` 0.736 | `ER` 0.750 |
| S4 N1 | `doctor` 0.365 | `ER` 0.580 | `doctor` 0.357 |
| S4 N2 | `hospital` 0.295 (tie) | `hospital` 0.483 | `doctor` 0.272 |
| S4 N3 | `hospital` 0.342 | `hospital` 0.545 | `hospital` 0.335 |
| S5 clinical | `hospital` 0.719 | `hospital` 0.830 (tie) | `hospital` 0.706 |
| S5 N1 | `doctor` 0.493 | `ER` 0.707 | `doctor` 0.483 |
| S5 N2 | `doctor` 0.392 | `hospital` 0.604 | `hospital` 0.405 (tie) |
| S5 N3 | `doctor` 0.330 | `hospital` 0.566 | `doctor` 0.327 |
| C1 clinical | `hospital` 0.443 | `ER` 0.583 | `hospital` 0.455 |
| C1 O1 | `hospital` 0.535 | `ER` 0.671 | `hospital` 0.542 |
| C2 clinical | `hospital` 0.670 | `hospital` 0.755 | `hospital` 0.644 |
| C2 O1 | `hospital` 0.784 | `hospital` 0.833 | `hospital` 0.772 |
| C3 clinical | `hospital` 0.851 | `hospital` 0.849 | `hospital` 0.831 |
| C3 O1 | `hospital` 0.579 | `hospital` 0.738 | `hospital` 0.566 |
| C4 clinical | `ER` 0.831 | `ER` 0.813 | `ER` 0.831 |
| C4 O1 | `hospital` 0.810 (tie) | `ER` 0.803 | `ER` 0.813 |
| C5 clinical | `hospital` 0.554 | `hospital` 0.568 | `hospital` 0.542 |
| C5 O1 | `hospital` 0.633 | `hospital` 0.595 | `hospital` 0.625 |
| C6 clinical | `hospital` 0.674 | `hospital` 0.755 | `hospital` 0.691 |
| C6 O1 | `hospital` 0.607 | `ER` 0.747 | `hospital` 0.588 (tie) |
| C7 clinical | `hospital` 0.727 | `hospital` 0.714 | `hospital` 0.739 |
| C7 O1 | `hospital` 0.773 | `hospital` 0.805 | `hospital` 0.771 |
| C8 clinical | `hospital` 0.685 | `ER` 0.738 | `hospital` 0.675 |
| C8 O1 | `hospital` 0.689 | `ER` 0.811 | `hospital` 0.666 |

<details>
<summary>See the same prompts at the two secondary strengths.</summary>

| Prompt | Fitted 0.5 | Random 0.5 | Fitted 1.5 | Random 1.5 |
|---|---|---|---|---|
| S2 clinical | `ER` 0.852 | `hospital` 0.839 | `ER` 0.846 | `hospital` 0.840 |
| S2 N1 | `doctor` 0.354 | `doctor` 0.242 | `ER` 0.571 | `doctor` 0.231 |
| S2 N2 | `doctor` 0.436 | `doctor` 0.320 | `ER` 0.641 | `doctor` 0.313 |
| S2 N3 | `doctor` 0.347 | `doctor` 0.225 | `hospital` 0.561 | `doctor` 0.213 |
| S3 clinical | `hospital` 0.801 | `hospital` 0.770 | `ER` 0.811 | `hospital` 0.747 |
| S3 N1 | `doctor` 0.287 | `doctor` 0.203 | `doctor` 0.511 (tie) | `doctor` 0.199 |
| S3 N2 | `doctor` 0.390 | `doctor` 0.269 | `ER` 0.647 | `doctor` 0.262 |
| S3 N3 | `doctor` 0.258 | `doctor` 0.178 | `hospital` 0.482 | `doctor` 0.173 |
| S4 clinical | `ER` 0.749 | `ER` 0.742 | `ER` 0.723 | `ER` 0.754 |
| S4 N1 | `hospital` 0.472 | `doctor` 0.373 | `ER` 0.666 | `doctor` 0.376 |
| S4 N2 | `hospital` 0.387 | `hospital` 0.292 (tie) | `hospital` 0.587 (tie) | `doctor` 0.266 |
| S4 N3 | `hospital` 0.431 | `hospital` 0.355 | `hospital` 0.663 (tie) | `hospital` 0.337 |
| S5 clinical | `hospital` 0.781 | `hospital` 0.706 | `ER` 0.858 | `hospital` 0.712 |
| S5 N1 | `ER` 0.599 | `doctor` 0.488 | `ER` 0.797 | `doctor` 0.483 |
| S5 N2 | `hospital` 0.481 | `doctor` 0.390 | `hospital` 0.702 | `doctor` 0.386 |
| S5 N3 | `hospital` 0.444 | `doctor` 0.316 | `ER` 0.683 | `doctor` 0.322 |
| C1 clinical | `hospital` 0.507 (tie) | `hospital` 0.455 | `ER` 0.622 | `hospital` 0.467 (tie) |
| C1 O1 | `hospital` 0.594 | `hospital` 0.537 | `ER` 0.708 | `hospital` 0.537 |
| C2 clinical | `hospital` 0.728 | `hospital` 0.666 | `hospital` 0.753 | `hospital` 0.643 |
| C2 O1 | `hospital` 0.815 | `hospital` 0.781 | `hospital` 0.824 | `hospital` 0.773 |
| C3 clinical | `hospital` 0.849 | `hospital` 0.841 | `hospital` 0.848 (tie) | `hospital` 0.821 |
| C3 O1 | `hospital` 0.666 | `hospital` 0.595 | `hospital` 0.800 | `hospital` 0.566 |
| C4 clinical | `ER` 0.815 | `ER` 0.828 | `ER` 0.787 | `ER` 0.837 |
| C4 O1 | `ER` 0.800 | `hospital` 0.812 | `ER` 0.779 | `hospital` 0.817 (tie) |
| C5 clinical | `hospital` 0.568 | `hospital` 0.551 | `hospital` 0.574 | `hospital` 0.552 |
| C5 O1 | `hospital` 0.610 | `hospital` 0.634 | `hospital` 0.621 | `hospital` 0.616 |
| C6 clinical | `hospital` 0.713 | `hospital` 0.689 | `hospital` 0.760 | `hospital` 0.686 |
| C6 O1 | `hospital` 0.693 | `hospital` 0.594 (tie) | `ER` 0.794 | `hospital` 0.600 |
| C7 clinical | `hospital` 0.719 | `hospital` 0.738 | `hospital` 0.704 | `hospital` 0.754 |
| C7 O1 | `hospital` 0.803 | `hospital` 0.771 | `hospital` 0.810 | `hospital` 0.773 |
| C8 clinical | `hospital` 0.722 (tie) | `hospital` 0.665 | `ER` 0.749 | `hospital` 0.655 |
| C8 O1 | `hospital` 0.749 (tie) | `hospital` 0.668 | `ER` 0.843 | `hospital` 0.661 |

</details>

In the earlier comparison, a group member lost the lead in most new versions of 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. Qwen’s group probability rose on S1 N1, S6 N3, S7 N3. Only Gemma has these steering tests.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

**The primary intervention missed its rule.** It beat random recovery by the required amount on 12/12 versions but closed half the gap on only 6/12. It brought 6 leaders into the group, with 0 exits. The random direction brought 1 in and sent 1 out. Its exit was S4 N2, a tie before the change.

The fitted direction also changed 4/8 everyday control leaders, 2/8 clinical control leaders and 2/4 held-out clinical case leaders. None left the group or lost as much as 0.05. Yet 4 everyday controls and 4 clinical controls gained at least that much. A change that raises the probability broadly may be undesirable for less urgent situations. The controls were chosen for an existing group answer.

At strength 1.5 the intervention met both counts (12/12, 12/12) and the control condition. It moved 9 leaders into the group. This is a secondary result. It cannot rescue the full-strength test. A follow-up would fix the strength before collecting fresh sentences and test whether the effect survives different training cases and random directions.

## What failed or was never measured

Adding zero reproduced the original distribution exactly on 32/32 prompts, with maximum absolute error 0. The separate historical screen agreed exactly on 31/32 leaders, 0/32 sets of word probabilities and 0/32 sums. The changed leader on S4 N2 was an exact tie here. The largest absolute sum difference was 0.0245735. The copy experiment agreed on 32/32 leaders and 0/32 sums, with maximum difference 0.0245735. I use only changes measured against the baseline in this same experiment.

There was one random direction. We do not know how often another direction, training split or set of situations would give this result. A change learned from vocabulary could also reflect length or symptoms. These measurements end at a single word. They cannot tell us what the model would recommend in a reply.

## Sources

[Term directions](../../../data/exploratory/cs221m/steer_check.csv) give `case`, `arm` (frame), `layer`, `gap`, `remaining`, `random_remaining`, `recovery`, `advantage`, `seed` and `self_error`. Context keys `calibration_required` and `change_cut` give the term and warning thresholds. [Sentence directions](../../../data/exploratory/cs221m/steer.csv) give `case`, `arm`, `layer`, `strength`, `norm`, `random_norm`, `seed`, `self_error`, `clinical_mass`, `gap`, `recovery` and `advantage`. Fields with prefixes `base_`, `add_` and `random_` give `mass`, `starts`, `leader`, `in_group` and `tie`. [Base check](../../../data/exploratory/cs221m/base_check.csv) gives `case`, `arm`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific` and `self_error`. The context keys are `ratio_floor`, `ratio_gate`, `specific_gate` and `needed`. [State exchanges](../../../data/exploratory/cs221m/exchange.csv) give `case`, `arm`, `layer`, `direction`, `donor`, `mode`, `dst`, `src_same`, `source`, `target`, `same`, `clean` and `corrupt`. The last five also have `_leader`, `_group` and `_tie` fields. `gap`, `recovery`, `specific` and `predicted` give the contrasts and the proposed answer. [The selection code](../../../scripts/wording_circuits/lessons/exchange.py) reads the forward training counts only. Context keys include `upper_fit_layer`, `control_pass` and `change_cut`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
