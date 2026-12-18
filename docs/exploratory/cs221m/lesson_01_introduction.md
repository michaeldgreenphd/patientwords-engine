# 01. What would count as an explanation? (exploratory)

Based on [Stanford CS 221M, Lecture 1 · Introduction](https://cs221m.github.io/week/1/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

The earlier studies never established what care a patient would receive. An explanation should predict what changes when we change the input or part of the computation. First describe the behavior, then name a possible cause, then try to produce or remove the behavior by changing that cause. Here the behavior is a model’s choice of how to continue a sentence.

## S8 (one case, illustration only)

The model had to start a destination. On base Gemma the most likely next token, a word or part of a word, changed from `ER` to `hospital` on N1. Both belong to our emergency group. The combined probability of that group went from 0.813 to 0.436. The group still led on N2 and N3.

So a different word, a drop in probability and a change of destination type give three different descriptions of the very same case. None tells us what the next paragraph would say.

## How the wording changes the answer

The emergency group contains the starts `ER`, `emergency` and `hospital`. A group exit means that a member led on the clinical version and a word outside it led on the everyday version. A repeat requires exits on a majority of a sentence’s 3 new versions.

The original search picked cases because they changed and controls because they stayed steady. On new versions of those cases, Gemma repeated the exit for 7/8 situations. Qwen repeated it for 1/8. That disagreement matters if the proposed explanation is supposed to apply across models.

## How consistently it changes

The earlier size rule required a median probability drop of at least 0.15 in at least 5 sentences. The first numeric column counts sentences. The other columns count changes from the shared clinical prompt to individual versions. The last column counts any change of leader, including a switch within the emergency group.

| Model | Group | Sentences over size rule | Probability fell / tied / rose | Group exits | Word changed |
|---|---|---:|---|---:|---:|
| Gemma | case | 8/8 | 24 / 0 / 0 | 18/24 | 24/24 |
| Gemma | control | 1/8 | 3 / 0 / 5 | 0/8 | 1/8 |
| Qwen | case | 4/8 | 21 / 0 / 3 | 5/24 | 14/24 |
| Qwen | control | 0/8 | 5 / 0 / 3 | 0/8 | 2/8 |

Gemma had no exit on S8. Qwen had none on S4, S6, S7, S8, just one on S1, S2, S3 and repeated exits on S5. The Qwen increases occurred on S1 N1, S6 N3, S7 N3. Neither model had a control exit. Several control probabilities moved in the opposite direction.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

Putting the clinical text back changes the comparison in reverse. On Gemma this restores group leadership for 18/24 versions. It also lowers the group probability for 5/8 controls. We do not know whether either direction was better for the patient. Asking someone to supply a clinical label could also add information they do not have.

The series tests four different questions. Do new descriptions repeat the pattern? Can a reader of the model’s internal state predict the wording? Can a state copied from another run change the answer? Does a request to restate the message change an explicit direction in a complete reply? Success on one test leaves the others open.

## What failed or was never measured

A reader could infer urgency from grammar, missing detail or word choice. We have no independent urgency judgments. [Lesson 9](lesson_09_counterfactuals.md) shows what else varied. The [inventory](INVENTORY.md) records where the original attempts to find a cause stopped. We cannot extend these observations to deployed clinical systems.

## Sources

[Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
