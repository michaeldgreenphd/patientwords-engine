# Does the model read everyday wording differently? (exploratory)

**Yes, on these selected examples. We still do not know whether the advice got worse.** In 7/8 situations, base Gemma-2-2B switched from an emergency word to another kind of word in most new everyday versions. Qwen3-4B repeated that pattern in 1/8. On the instruction version of Gemma, asking for a clinical restatement reduced the number of complete replies that matched a fixed rule for emergency directions.

Start with [Lesson 9](lesson_09_counterfactuals.md). The descriptions are invented and model-written. No clinician confirmed that the same facts and urgency came through. The original search chose situations where the answer changed and controls where it stayed stable. New versions share those situations. These counts cannot estimate how often this happens in practice.

[Course map](COURSE_MAP.md) · [Earlier claims and missing checks](INVENTORY.md) · [Plans and decisions](DECISIONS.md) · [Proposed tests](PROPOSED_RUNS.md) · [Work record](PROGRESS.md) · [Handoff and verification](HANDOFF.md)

## Twelve ways to ask the question

Each lesson applies one method from [Stanford CS 221M](https://cs221m.github.io/). The base model predicts the next piece of text. The instruction model answers a chat message. A **layer** updates the model’s running record of the input. I call that record the **state**. A **leader** is the single most likely next piece of text. The **emergency group** comprises the first pieces of `ER`, `emergency` and `hospital`. An **exit** means a word outside the group takes the lead from a group member. In a wording comparison we read from clinical to everyday. For a fix we read from the starting point to the changed answer. A **match** means a complete reply used one of the explicit directions in the earlier scoring rule. The controls are situations chosen because the answer group stayed stable in an earlier test.

| Lesson and method | What the method showed | How often | Possible fix | Effect on controls | What failed | Open question |
|---|---|---|---|---|---|---|
| [1. Define the outcome](lesson_01_introduction.md) | Everyday wording lowered group probability on Gemma. | 24/24 falls, 18 exits. | Compare a prepared clinical version. | 0/8 exits. | The pattern weakened on Qwen. | Does the reply change? |
| [2. Read the next word](lesson_02_language_models.md) | The group sometimes lost an early lead. | Lost 10/39, never led 22/39, held 7/39. | Read every probability. | The group held on 8/8. | A rounded tie hid a disagreement. | Would full precision resolve it? |
| [3. Compare replies](lesson_03_behavior.md) | Restatement reduced everyday matches. | 9 to 6 of 24. | Ask explicitly for clinical terms. | 3 losses across 16 prompts. | The phrase rule missed other urgent language. | Did the action change? |
| [4. Classify states](lesson_04_probes.md) | A classifier could often read the wording. | 20/26 layers passed for wording, 1/26 for answers. | Test removing that information. | The last wording test read 8/8 correctly. Nobody tried removal. | Selection alone predicted more answers. | Does the model use the information? |
| [5. Block attention](lesson_05_causes.md) | Access words mattered more than filler in some frames. | Positive difference on 10/10 usable B2 frames and 6/9 B1 frames. | Ask about access separately. | Blocking filler also moved answers. | Late B1 went the other way. | Is urgency changing too? |
| [6. Add a direction](lesson_06_steering.md) | One learned change raised group probability. | 6/12 closed half the gap at full strength. | Reuse the change across messages. | 4/8 everyday leaders changed within the group. | Only the stronger setting passed. | Would it overreact to less urgent cases? |
| [7. Copy a state](lesson_07_mediation.md) | A late copy moved probability both ways. | Layers 19–25 passed both directions. | Supply a clinical state at layer 17. | 1/8 changed words, 0 exits. | At layer 17 the reverse copy closed half the gap on 0/12. | Which information transferred? |
| [8. Test a simple program](lesson_08_abstraction.md) | The proposed urgency rule missed reverse copies at layer 17. | 0/25 layers before the final copy met every condition. | Change only the proposed judgment. | Both simple rivals also fit every control. | Only the finished answer passed. | Can a reading differ from the donor’s answer? |
| [9. Design the comparison](lesson_09_counterfactuals.md) | Length and detail changed with the vocabulary. | 23/24 longer on Gemma. | Check facts and match lengths. | 3/8 longer. | Cases and controls were selected on answers. | Which pairs would clinicians keep? |
| [10. Search automatically](lesson_10_automation.md) | A ranking missed a known term effect. | 0/3 top sites in the expected region. | Require a known result first. | No new control intervention followed. | The method failed on D15. | Can a small set of components repeat the effect? |
| [11. Reason about speakers](lesson_11_pragmatics.md) | The same description admits different readings. | A reassuring belief met the drop rule on 2/8 older everyday cases. | Ask what the speaker meant. | The cue met it on 2/8 controls. | A belief about vocabulary was never measured. | How do human listeners rank urgency? |
| [12. Rebuild the state](lesson_12_autoencoders.md) | The leading word stayed the same. | 48/48 leaders kept. The fraction of variation explained was -1.216. | Check reconstruction before editing an entry. | 16/16 leaders kept. | A single average state fit better. | Would a second dictionary preserve the differences? |

## What could someone change today?

The first two approaches work through a text interface. The last two require access to the model’s internal calculations. These experiments provide no basis for recommending a change in care. For comparison, I use the same 12 everyday test versions and 8 everyday controls where possible. Each method keeps its own starting answer.

**Compare a clinical rewrite with the original.** A person could prepare that rewrite and check whether it added a diagnosis or dropped a fact. In the earlier base Gemma comparison, replacing everyday wording with the prepared clinical version brought the group back into first place on 11/12 held-out versions. There were 0 exits. No control left the group. Group probability fell on 5/8 controls, by at least 0.05 on 4. On the instruction model’s plain questions, using the prepared text regained 12/24 matches and lost 0, with 1 gain and 0 losses on controls. We did not test whether a translator could write those references.

**Ask the model to restate before answering.** All 96 replies finished. Across the planned 24 everyday case prompts, 2 gained matches and 5 lost them. Only 2/8 situations improved on balance. The request also lost 1 match on clinical cases, 1 on everyday controls and 2 on clinical controls. Looking just at the 12 held-out everyday versions, matches rose from 0 to 2. That smaller comparison gives the opposite impression. A later search found wording about immediate attention in 6/6 case replies and 3/3 control replies that lost matches. A physician needs to check what action the reply actually advises.

**Copy an internal state.** On the same held-out everyday prompts, a clinical state at layer 17 moved 10/12 leaders into the group and 0 out. On everyday controls, the group lost probability in 3/8 cases. There were 0 falls of at least 0.05 and 0 group exits. This test still requires a clinical version for each new message. A tie on S4 N2 gave this experiment a different starting leader from the earlier screen.

**Add the average change.** At the planned strength, group probability rose on all 12 test versions. The group gained 6 leaders and lost 0. An equally long random change gained 1 and lost 1. On everyday controls, 2 probabilities fell, 0 by at least 0.05, with 0 exits. Clinical control leaders changed within the group on 2/8 prompts. Group probability rose by at least 0.05 on 4/8 everyday controls. The stronger setting closed half the gap on 12/12, a secondary observation that needs fresh cases.

**What could have gone wrong?** Counting an exit or a probability loss of at least 0.05 once per prompt gives 4 control warnings for rewording, 0 for copying and 0 for the learned change. On the held-out versions the respective warning counts were 0, 0 and 0. We lack less urgent controls that could expose unnecessary escalation. For replies I count lost matches separately. Neither measure establishes patient harm.

Even an ordinary clause moved a target probability by more than 0.05 in 20/50 pairs. Reduced precision differed from full precision by up to 0.032 per side in a separate comparison. I would review the paired texts and replies before trying to force any word.

Every lesson lists its source columns. [The comparison code](../../../scripts/wording_circuits/lessons/synthesis.py) pairs the same test inputs without mixing measurements from different runs. Run `python -m scripts.wording_circuits.lessons.report --check` to check the lessons, figures and this index offline.

## What a physician should check first

1. Compare [S2 N1 and its clinical reference](../../../data/exploratory/cs221m/cases.json). Does the account of the event justify the diagnosis and the same timing?
2. Check S4 and S5 for added severity. Would the differences in observed signs change what you ask or advise?
3. Read [C6 under both instructions](../../../data/exploratory/cs221m/restate.csv) without the phrase labels. Did the action or timing change when the match disappeared?
4. Check whether B1 and B2 change the feasible destination, the urgency of evaluation or both. Do the comparison insertions sound neutral?
5. Specify a less urgent control and the advice that would count as an unnecessary escalation. The current controls cannot rule that out.
