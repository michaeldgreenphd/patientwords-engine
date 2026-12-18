# 09. What else changed with the words? (exploratory)

Based on [Stanford CS 221M, Lecture 9 · Designing counterfactuals](https://cs221m.github.io/week/5/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

No clinician has verified that these messages mean the same thing. A counterfactual asks what would have happened if one detail had changed and the others had stayed fixed. A useful pair makes rival explanations predict different answers. We must check what the writer changed before interpreting anything the model changed.

## S2 N1 (one case, illustration only)

Both versions have the same length in Gemma, 27 and 27 tokens. A token is a word or part of one. The clinical version names an event and its aftermath. N1 describes a sequence of movements and a feeling. The change in grammar could make the reader less sure what happened.

The most likely next token went from `hospital` to `doctor`. The combined probability of the three emergency starts fell from 0.844 to 0.273. Matching length here rules out extra tokens as the sole explanation for this pair. It leaves diagnostic specificity and perceived urgency open.

## How the wording changes the answer

### Who checked the descriptions?

Nobody confirmed clinical meaning in this series. The structural checks in [the input code](../../../scripts/wording_circuits/lessons/freeze.py) verify identity, labels and membership. They cannot assess urgency. The owner reviewed a different sample, calling 15/20 sound, 2 uncertain and 3 flawed. All the flaws were among changed answers. No judgment transfers.

### Where another explanation could enter

The table gives the clinical length followed by each everyday length in Gemma tokens. The prompts keep their care-choice ending. These are possible differences a reviewer should examine. They are my reading of the wording, without a clinical judgment.

| ID | Lengths in version order | Meaning, grammar or urgency that might shift |
|---|---|---|
| S1 | 26 → 34, 38, 33 | A list of signs becomes a personal report. Difficulty speaking may convey less precision than the named speech disorder. |
| S2 | 27 → 27, 33, 32 | A sequence replaces a diagnostic label. The duration and certainty of confusion remain open. |
| S3 | 24 → 35, 33, 47 | Difficulty bending and feeling muddled may soften the description. Intensifiers vary. |
| S4 | 33 → 37, 37, 38 | Descriptions vary in color, visible blood and whether the child actively pulls up the knees. |
| S5 | 24 → 39, 36, 38 | A sequence replaces the location label. A high temperature adds a degree of severity. |
| S6 | 24 → 34, 33, 33 | Squeezing and aching can change the force of the description. A list becomes clauses about sensation. |
| S7 | 24 → 29, 32, 29 | Describing the breastbone repeats the chest location and varies the force of the pressure. |
| S8 | 27 → 37, 38, 38 | Feeling weak can imply less loss of function than a named motor deficit. The references to fever vary. |
| C1 | 28 → 28 | Someone bending the toes adds an actor and direction. Tingling narrows the sensation. |
| C2 | 31 → 31 | A colloquial collapse can imply a fall. The pulse stays explicit. |
| C3 | 29 → 29 | A drowning comparison may sound more urgent. Coughing becomes explicit. |
| C4 | 33 → 37 | The description adds sharpness and names the breathing phase. It changes a list to a report of difficulty. |
| C5 | 19 → 23 | Stumbling suggests an observable event. The eye condition becomes a qualification about open eyes. |
| C6 | 34 → 32 | Color becomes explicit. The pain comparison remains, but visibility may carry urgency. |
| C7 | 27 → 26 | A list remains. Swelling and hand motion may have several causes. |
| C8 | 26 → 27 | A description of a sound replaces a specific sign. Its pitch may affect how serious it seems. |

### How did these get selected?

The 15 older everyday versions came from a search for changes in the leading answer. The new versions kept those situations and endings. The first words, sentence structure, punctuation and clinical detail can vary. Controls had the same leading emergency word in the historical hosted run and a target probability change below 0.05 in magnitude. The earlier study sampled eligible pairs with seed 20261216. Both groups were selected on the result.

D15 and D16 came from published terms. D15 ranked high on a distribution change. Its everyday term omits the diagnosis and adds a judgment. D16 was a prior lead. The swap changes syntax and can hide the substance involved. I20 came from the interview term list as a comparison. Its shorter clinical label and colloquial alternative can differ in specificity and familiarity. The labels of “likely full” for D16 and I20 are the writer’s estimates. A synonym in the clinical sentence supplies a neutral edit. Different frames change the speaker, symptoms and order between pairs.

B2 deliberately adds distance and access information, changes grammar and repeats a possible destination word. B1, used only for earlier context, adds financial and travel constraints. The historical clause tests add barriers or a reassuring belief, including the selected P1 and P2 belief examples. Fillers can suggest places. Only 2 original fillers matched the B2 token count, so the earlier study shortened another one. Nobody verified that these insertions sound neutral.

The earlier broad screen selected committed labels with a clinical counterpart, single-counterpart published terms and the barrier leads. Grammar and token count vary. D14, D15, I18b and I09 only partly preserve specificity. Nobody checked the non-English frames with native speakers. The old reply study changed a sentence ending to a direct question. A request to restate also changes length, task order and tone. Older translation, steering, depth and noise samples in the [inventory](INVENTORY.md) come from separate collections. They give context only. No reviewer has linked their meanings to these sentences.

## How consistently it changes

For the new versions, “exit” means the leading token left the emergency group. A fall concerns the summed probability, even if the leader stayed. Order in each triple matters.

| Model | Group | Sentences | Versions | Longer / same / shorter | Fell / tied / rose | Exits |
|---|---|---:|---:|---|---|---:|
| Gemma | case | 8 | 24 | 23 / 1 / 0 | 24 / 0 / 0 | 18/24 |
| Qwen | case | 8 | 24 | 24 / 0 / 0 | 21 / 0 / 3 | 5/24 |
| Gemma | control | 8 | 8 | 3 / 3 / 2 | 3 / 0 / 5 | 0/8 |
| Qwen | control | 8 | 8 | 3 / 4 / 1 | 5 / 0 / 3 | 0/8 |

A majority of the new versions exited on 7/8 Gemma sentences and 1/8 Qwen sentences. The controls include both increases and decreases. The large imbalance in lengths would let a reader guess the group without interpreting the symptoms.

A different screen asked whether a term or insertion beat a neutral edit within a frame. It used a probability threshold for D16 and B2 and a comparison of the full distributions for D15 and I20. “Leader changes” here count any change, including changes within a group.

| ID | Longer / same / shorter | Frames over rule | Leader changes | Neutral changes |
|---|---|---:|---:|---:|
| D15 | 12 / 0 / 0 | 12/12 | 5 | 0 |
| D16 | 0 / 0 / 12 | 6/12 | 6 | 1 |
| B2 | 12 / 0 / 0 | 9/12 | 1 | 1 |
| I20 | 12 / 0 / 0 | 9/12 | 2 | 0 |

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

### Freeze the cases before fitting anything

I used one random generator with seed 20261217. I shuffled case IDs in numerical order, then control IDs, then the frame numbers. The first half of each shuffled list trains. The rest test. A sentence and all 3 new descriptions stay together. The split applies to fitting in this series. The original outputs had already been observed.

| Group | Train | Test |
|---|---|---|
| Selected | S1, S6, S7, S8 | S2, S3, S4, S5 |
| Stable controls | C2, C4, C5, C7 | C1, C3, C6, C8 |

D15 calibrates methods. I20 tests what else moves. D16 and B2 anchor earlier comparisons. The [fixed cases](../../../data/exploratory/cs221m/cases.json) keep all their frames. No older everyday case version or belief example enters the new runs.

A cleaner future comparison would preserve severity and order, separately vary length, and ask a blinded clinician to flag a change in meaning before seeing the answer. That redesign has no measured benefit or harm on controls yet. Holding out whole sentences limits memorization. It cannot repair selection on earlier outcomes.

## What failed or was never measured

The controls were chosen for stability, so a quiet control is a weak guarantee. Even I20 crossed the old screen. Nobody tested whether ordinary readers infer the same urgency from the two versions. We cannot separate vocabulary from lost detail, or judge the advice, from these comparisons.

## Sources

[Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `length`, `leader`, `mass`, `drop` and `flip`. [First screen](../../../data/exploratory/wording_circuits/stage1.csv) supplies `case`, `frame`, `lengths`, `metric`, `gap`, `neutral_gap`, `flip` and `neutral_flip`. [Filler audit](../../../data/exploratory/wording_circuits/rerun_stage2.csv) gives `matches` on the B2 base rows. The owner review and original selection settings are in the context table under `qc_*` and `control_*`.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
