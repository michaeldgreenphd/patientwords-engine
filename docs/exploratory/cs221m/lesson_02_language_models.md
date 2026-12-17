# 02. What does a next-token probability tell us? (exploratory)

Based on [Stanford CS 221M, Lecture 2 · Review of language models](https://cs221m.github.io/week/1/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

We do not know how the model would finish an answer from the first word alone. A language model scores possible next tokens, pieces of text that can include the space before a word. Each layer updates a running state by reading earlier positions and transforming what it finds. At the end a function called softmax converts the scores to probabilities that add to one across the vocabulary. The token with the highest probability leads.

## S4 N2 (one case, illustration only)

The clinical version led with `ER`. On N2, `doctor` led at 0.242 and `hospital` followed at 0.214. Their gap was 0.028. Changing the first word is easy to overinterpret when two choices are so close.

Add the unrounded probabilities of the exact first pieces of `ER`, `emergency` and `hospital`, each including the leading space. In that order the rounded terms are 0.0327 + 0.0289 + 0.2135, giving about 0.275 in total. Using only the visible top 5 would give 0.214. The group together outweighs `doctor` although no single member wins.

## How the wording changes the answer

The earlier study used a Jacobian lens, an estimate of which words a layer favors based on how later computations respond to small changes. It read the last prompt position after each block. That estimate came from a hosted service. The final prediction came from a separate CPU run.

On this version the lens listed `hospital` first and `doctor` second at layer 25. Both display 0.2367. The final prediction reversed their order. Calling that a clear loss *inside* the model would put too much weight on a rounded tie and on agreement between two different readouts.

![Words leading on a selected case and a control](../../../data/exploratory/cs221m/figures/last_words.svg)

## How consistently it changes

“Lost” means the group led at some layer but ended outside first place on the CPU. “Never” means it led at no measured layer and finished outside. “Held” counts any in-group final leader, even if the group did not lead throughout. The new row is part of the first row.

| Everyday versions | Sentences | Versions | Lost | Never | Held |
|---|---:|---:|---:|---:|---:|
| Selected plus new | 8 | 39 | 10 | 22 | 7 |
| New only | 8 | 24 | 7 | 11 | 6 |
| Controls | 8 | 8 | 0 | 0 | 8 |

Of the losses, 6 were assigned to layer 25, all from S4, S5. The last lens leader disagreed with the CPU on S4 N2, S7 N3, C4 O1. The control disagreement stayed within the group. Only the first 8 words per layer are visible. An absent word has unknown rank beyond that list and unknown probability.

Using new versions, Gemma repeated group exits in 7/8 sentences and Qwen in 1/8. Both had 0/8 control exits. Qwen’s group probability rose on S1 N1, S6 N3, S7 N3. The group stayed first throughout the new Gemma versions of S8. There is no matching Qwen layer table here.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

A better measurement reads the full distribution, keeps ties visible and separates the group sum from the winning word. The CPU sum agreed with the original hosted list within 0.03 on 20/23 case prompts and 16/16 controls. Using the full sum cannot restore words the service omitted. The repair is to the measurement. It never changed the model’s answer on a control or a case.

## What failed or was never measured

No intervention tested whether the last estimated loss caused the group exit. A model can mention the same destination later in the sentence. This measure misses alternative starts, negation, timing and qualifications. A small margin cannot establish a change in quality of care.

## Sources

[Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. The same Gemma table gives `within`, `hosted`, `visible5` and `top5`. The tolerance is `precision_cut`. [Layer table](../../../data/exploratory/emergency_wording/stage2_lens.csv) gives `pair`, `case`, `arm`, `layer`, `choices`, `leader`, `cpu_leader`, `class` and `loss`. The figure uses `choices` and the CPU `top5`.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
