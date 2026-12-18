# 07. Where does copying a state carry the wording difference? (exploratory)

Based on [Stanford CS 221M, Lecture 7 · Causal mediation analysis](https://cs221m.github.io/week/4/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

An earlier copy experiment failed because an unrelated copy also changed the answer. Causal mediation asks how much of an input’s effect can travel through a particular intermediate state. Activation patching means copying that state from one run into another and letting the model finish. This can reveal a route that carries a difference. A whole state can also carry other information, including the answer itself.

## S2 N1 (one case, illustration only)

Start at the last prompt token. In this Gemma run the clinical description led with `hospital`. The emergency group had probability 0.844. N1 led with `doctor` and gave the group 0.252. The difference was 0.592.

After layer 17 I copied the clinical state at position 26 into N1 at position 26. The group rose to 0.607 and `hospital` led. Subtract 0.252 and divide by 0.592. That restores 0.599 of the gap, using unrounded values.

Now keep S2 N1 as the recipient and try two states from S3. Using its clinical state gave S2 probability 0.633 and using its everyday state gave S2 0.240. Their difference divided by the same gap gives 0.664. Using both versions of that other situation makes it harder for a generic change of topic to look like a wording effect.

Reverse the first copy. The group fell from 0.844 to 0.652. That moves 0.324 of the way back toward the everyday answer. The top word stayed `hospital`. The two directions do not have to give the same fraction.

## How the wording changes the answer

### Two ways to read a copy

I use **forward** for clinical into everyday and **reverse** for everyday into clinical. The donor supplies a running state, the model’s record after a block of computation. The recipient supplies the prompt whose answer we change. Each experiment copies one position after one layer. All other positions keep their own state at that point.

Recovery asks what fraction of the original difference the copy closes. For the group probability, divide the change in the recipient by the donor’s original probability minus the recipient’s. A negative value moves in the opposite direction. A value above one passes the donor. In reverse the denominator usually changes sign. A move toward the everyday answer can therefore count as successful recovery.

**Specific recovery** compares two donors from the same *other* situation. Subtract the result using the original wording type from the result using the desired type, then divide by the same signed gap. This discounts what would transfer from that other situation either way. It does not remove all differences in content. I used the next situation in the same group and split, wrapping at the end and matching version numbers.

At each layer, 9 versions must recover at least 0.50 and 9 must reach specific recovery of 0.25. The sets may differ. When the original difference has magnitude below 0.05, I omit both ratios and keep the version in the denominator. Every control remains in the analysis of changed answers.

### Why the donor matters

In the first term experiment, 82/208 combinations of case, layer and position reached the ordinary count among the non-control cases. The unrelated control also had to stay below 0.10 in absolute recovery on at least 9 frames. At those combinations at most 4 did. The full rule passed on 0/208. The separate I20 result was 0/52.

The rerun asked the paired question above. “Term” means its last token. “Middle” means the intervening words before the final prompt token, tested at alternate layers. “Final” means that last prompt token alone. D15 compares the entire next-token distribution using Kullback–Leibler divergence, which weights log probability ratios by the clinical probabilities. Closing the gap here means reducing that divergence. D16 uses the combined probability of the specified answer starts. D15 may also change the diagnosis, and D16 may leave the substance unspecified.

| Case | Site | Layers tested | Omitted per layer | Passed | Passing layers |
|---|---|---:|---:|---:|---|
| D15 | term | 26 | 0/12 | 16/26 | 0–15 |
| D15 | middle | 13 | 0/12 | 0/13 | none |
| D15 | final | 26 | 0/12 | 0/26 | none |
| D16 | term | 26 | 2/12 | 4/26 | 2–5 |
| D16 | middle | 13 | 2/12 | 0/13 | none |
| D16 | final | 26 | 2/12 | 0/26 | none |

B2 had 0/26 qualifying final layers, B1 had 0/11. B1 lacked layers 0–13 and returned 2/12 at layer 14. The paired I20 grid returned 0 rows. The new single-layer check below does not fill the rest of that gap. [Lesson 5](lesson_05_causes.md) compares ordinary insertions and blocking instead.

## How consistently it changes

**Copying the clinical state into the everyday prompt passed at layers 17–25. The reverse passed at 19–25.** These are separate tests on the same versions. They do not show that the model needs every one of these layers.

The new base Gemma check copied the state at the last term token after layer 0. D15 reached 12/12 for recovery and 12/12 for specific recovery. I20 reached 4/12 and 8/12. When I copied a state back into itself, the largest probability changes were 0 for D15 and 0 for I20.

### Every layer of the new exchange test

Training used S1, S6, S7, S8. Testing used S2, S3, S4, S5. Controls were C2, C4, C5, C7 and C1, C3, C6, C8. The working measure is the combined probability of the first pieces of `ER`, `emergency` and `hospital`. At baseline the counts of clinical minus everyday differences above / at / below zero were 12 / 0 / 0 on the test cases, 12 / 0 / 0 in training and 3 / 0 / 5 on controls.

Every pair of counts runs forward / reverse. Each direction uses 12 held-out versions, 8 controls and 12 training versions. “Paired” counts specific recovery. Ratios omitted in each direction at each layer numbered 0 on test versions, 2 on controls and 0 on training versions. The last column concerns the test versions only.

| Layer | Test | Paired | Controls | Paired | Training | Paired | Both ways |
|---|---|---|---|---|---|---|---|
| 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 | no |
| 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | no |
| 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 | no |
| 3 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | no |
| 4 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 | no |
| 5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 | no |
| 6 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | no |
| 7 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | no |
| 8 | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | no |
| 9 | 0 / 0 | 2 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 1 / 1 | no |
| 10 | 0 / 0 | 2 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | no |
| 11 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 1 | 0 / 0 | 1 / 1 | no |
| 12 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | no |
| 13 | 0 / 0 | 4 / 3 | 0 / 1 | 1 / 1 | 0 / 0 | 4 / 2 | no |
| 14 | 0 / 0 | 4 / 2 | 0 / 1 | 1 / 1 | 0 / 0 | 3 / 3 | no |
| 15 | 1 / 0 | 10 / 3 | 1 / 2 | 1 / 1 | 3 / 0 | 7 / 6 | no |
| 16 | 6 / 0 | 12 / 5 | 4 / 2 | 1 / 2 | 8 / 1 | 9 / 7 | no |
| 17 | 12 / 0 | 12 / 9 | 2 / 5 | 3 / 2 | 9 / 3 | 10 / 8 | no |
| 18 | 12 / 4 | 12 / 11 | 3 / 5 | 3 / 2 | 12 / 5 | 11 / 8 | no |
| 19 | 12 / 9 | 12 / 12 | 4 / 6 | 2 / 2 | 12 / 9 | 12 / 10 | yes |
| 20 | 12 / 12 | 12 / 12 | 4 / 6 | 2 / 1 | 12 / 12 | 12 / 10 | yes |
| 21 | 12 / 12 | 12 / 12 | 5 / 6 | 2 / 2 | 12 / 12 | 12 / 12 | yes |
| 22 | 12 / 12 | 12 / 12 | 6 / 6 | 2 / 1 | 12 / 12 | 12 / 11 | yes |
| 23 | 12 / 12 | 12 / 12 | 5 / 6 | 2 / 1 | 12 / 12 | 12 / 12 | yes |
| 24 | 12 / 12 | 12 / 12 | 6 / 6 | 3 / 1 | 12 / 12 | 12 / 12 | yes |
| 25 | 12 / 12 | 12 / 12 | 6 / 6 | 3 / 3 | 12 / 12 | 12 / 12 | yes |

![Ordinary and specific recovery counts at the final prompt position](../../../data/exploratory/cs221m/figures/transfer.svg)

### Which answers changed?

At layer 17 the signed triple counts group probabilities that rose / tied / fell after copying. A group entry or exit concerns the top word alone. A large rise or fall means at least 0.05. The table includes small original gaps.

| Group | Direction | Pairs | Rose / tied / fell | Word changed | Entries | Exits | Large rises | Large falls |
|---|---|---:|---|---:|---:|---:|---:|---:|
| test | forward | 12 | 12 / 0 / 0 | 10 | 10 | 0 | 12 | 0 |
| test | reverse | 12 | 0 / 0 / 12 | 0 | 0 | 0 | 0 | 12 |
| control | forward | 8 | 5 / 0 / 3 | 1 | 0 | 0 | 1 | 0 |
| control | reverse | 8 | 6 / 0 / 2 | 0 | 0 | 0 | 2 | 1 |
| train | forward | 12 | 12 / 0 / 0 | 5 | 5 | 0 | 12 | 0 |
| train | reverse | 12 | 0 / 0 / 12 | 10 | 0 | 3 | 0 | 12 |

The small gaps on C4 O1, C8 O1 explain the missing control ratios. At the layer chosen on training cases, 1/12 of the forward answers and 2/12 of the reverse answers tied for first. The analysis counts the lower token identifier as leader.

The earlier comparison found repeated exits on 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. Qwen’s group probability rose on S1 N1, S6 N3, S7 N3. Only Gemma has these copy tests.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

Using only the training cases, I selected the first layer through 18 that passed in the forward direction. Layer 17 passed the training rule with 9/12 ordinary and 10/12 paired successes. On test versions the same copy passed both counts on 12/12. The group took the lead on 10 versions and kept it on 2. In reverse, 0/12 recovered half even though every test probability fell.

The forward copy changed 1/8 control leaders, all within the group. It caused 0 large control drops. The reverse caused 1. The intervention needs a prepared clinical version for each new case. If one already has that version, its answer is available too. A transferable fix would need to work without a clinical donor for each message.

## What failed or was never measured

Some earlier terms changed meaning as well as language. The emergency situations were chosen because answers changed, and the controls for the opposite reason. Changing the whole final state could transfer a planned word, the style of the prompt or a clinical fact along with any reading of urgency.

The unmodified exchange runs matched 47/48 earlier leaders and 5/48 exact probability sums. The largest absolute difference was 0.0301216. S2 N1 previously gave 0.273 and here gave 0.252. The exchange calculation exponentiates log probabilities, while the earlier comparison reads probabilities directly. The runners can also differ. Every reported recovery uses its own run’s baseline.

At layer 25 the remaining computation only converts the final state to word scores. Its copy reproduced the donor’s leading word on 64/64 directional comparisons, with maximum difference 0 in the probability sum. [Lesson 8](lesson_08_abstraction.md) tests whether a simpler explanation fits before that direct overwrite.

## Sources

[First patches](../../../data/exploratory/wording_circuits/stage2.csv) give `case`, `frame`, `site`, `layer`, `recovery` and `control`. The context table gives `quiet`. [Rerun](../../../data/exploratory/wording_circuits/rerun_stage2.csv) gives `case`, `frame`, `site`, `layer`, `gap`, `ref_mass`, `changed_mass`, `matches`, `fillers`, `filler_median`, `barrier_share`, `original_share`, `mask_max`, `filler_mask_max`, `removed`, `filler_removed`, `difference`, `recovery` and `specific`. [Base check](../../../data/exploratory/cs221m/base_check.csv) gives `case`, `arm`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific` and `self_error`. The context keys are `ratio_floor`, `ratio_gate`, `specific_gate` and `needed`. [State exchanges](../../../data/exploratory/cs221m/exchange.csv) give `case`, `arm`, `layer`, `direction`, `donor`, `mode`, `dst`, `src_same`, `source`, `target`, `same`, `clean` and `corrupt`. The last five also have `_leader`, `_group` and `_tie` fields. `gap`, `recovery`, `specific` and `predicted` give the contrasts and the proposed answer. [The selection code](../../../scripts/wording_circuits/lessons/exchange.py) reads the forward training counts only. Context keys include `upper_fit_layer`, `control_pass` and `change_cut`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
