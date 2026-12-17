# 10. Can a search find a mechanism we already know? (exploratory)

Based on [Stanford CS 221M, Lecture 10 · Automated causal interpretability](https://cs221m.github.io/week/5/materials). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

The earlier automatic search failed its own check. An automated search proposes which parts of a model might perform a named step. It may learn which coordinates to keep, or rotate the coordinates so that the information of interest lies in a smaller set. The test asks whether changing those coordinates changes the intended answer while leaving unrelated facts intact. A good score on the first question can coexist with damage on the second.

## D15 (one case, illustration only)

D15 trades an ambiguous everyday label for a specific diagnosis. The known effect is a difference in predictions, with a real risk that the meaning also changed. On frame 1 the difference across the whole next-token distribution measured 1.119 in natural logarithm units. Copying the last clinical term token’s running state into the everyday version at layer 0 reduced it to 0.040. Here the difference is Kullback–Leibler divergence, the average log probability ratio weighted by the clinical prediction.

If a ranking identifies where that difference is carried, the earlier plan expected its leading candidates at the term. A score that mostly responds near the final answer could be useful for another question. It fails this one.

## How the wording changes the answer

The earlier package estimated the influence of a component by combining its change between prompts with the sensitivity of later parts to that change. An attention head reads information across positions. A small network in each block transforms information at one position. The search considered 8 heads and the within-position network at each eligible layer and position. It averaged sensitivities at 5 intermediate points between the two inputs.

The method is called edge attribution patching with integrated gradients. An edge here is a connection carrying an internal value. The calculation estimates effects along a path between inputs. It does not actually substitute each candidate and observe what happens. The scores below are signed estimates, outside the probability scale.

| Rank | Position | Layer | Component | Mean score |
|---|---|---:|---|---:|
| 1 | Last prompt token | 20 | Attention head 3 | 0.253 |
| 2 | Last prompt token | 20 | Within-position network | 0.225 |
| 3 | Last prompt token | 21 | Within-position network | 0.169 |

## How consistently it changes

Across 12 frames of 1 term pair the signed ranking covered 1170 eligible sites. Of the first 3, 0 were at the last term token in the known layer range 0–15. The first such site was rank 5. Looking at individual frames afterward, a qualifying site led on 2/12 using the same candidate list. That descriptive count cannot change the failed rule.

No component comparison ran on an emergency sentence or on its controls. The separate behavior to explain was a repeated group exit on 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. Gemma did not repeat it on S8. Qwen’s emergency probability rose on S1 N1, S6 N3, S7 N3. Only Gemma had this search. The gradient scores cannot inherit the behavioral result.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

The engine already [ranks components](../../../scripts/wording_circuits/emergency/attribution.py), [compares copied states](../../../scripts/wording_circuits/intervene.py) and [constructs random comparison sets](../../../scripts/wording_circuits/heads.py). The earlier head trial recorded 0 tests. Nobody used the failed ranking to change control answers.

I would next train a small set of coordinates on the training D15 frames, with equal-sized random sets as comparisons. Freeze the coordinates before testing new frames and check what they do to I20. Use D16, which transferred at layers 2–5, as a further test of the search procedure, with its own fit. A system that substitutes the diagnosis and also changes unrelated facts has failed the isolation test.

## What failed or was never measured

The term could matter through many components at once. An individual ranking may miss a joint effect. Expanding the list after seeing rank 5 would change the test after we saw the answer. The proposal still needs a way to measure collateral changes independently of the target word. No component here qualifies as a fix.

## Sources

[Gradient check](../../../data/exploratory/emergency_wording/stage2_check.csv) supplies `case`, `arm`, `sites`, `components` and `steps`. The [ranking code](../../../scripts/wording_circuits/emergency/attribution.py) averages signed scores across shared sites. The [early layer data](../../../data/exploratory/wording_circuits/rerun_stage2.csv) supply `case`, `frame`, `site`, `layer`, `gap`, `same`, `recovery` and `specific`. [Original head table](../../../data/exploratory/wording_circuits/stage3.csv) has only its header. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
