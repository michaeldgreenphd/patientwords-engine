# 12. Can a sparse autoencoder preserve the wording difference? (exploratory)

Based on [Stanford CS 221M, Extra · Sparse autoencoders](https://cs221m.github.io/extras). [Course materials](COURSE_MAP.md) · [All lessons](README.md) · [Model-written prompts, no clinician review](../../../data/exploratory/cs221m/cases.json)

## What the lecture teaches

The earlier layer estimates did not identify what inside a state made the answer change. A sparse autoencoder tries to rebuild the state with a small number of active entries from a large dictionary. An encoder chooses the entries and their weights. A decoder adds the weighted entries to make a substitute state. Before interpreting an entry we need to know what the substitution itself destroys.

## S2 N1 (one case, illustration only)

At the last position in base Gemma, I replaced the state after layer 6 with its reconstruction. I made this replacement separately in both versions of S2. I then let the remaining layers finish. The emergency group sums the probabilities of the first pieces of `ER`, `emergency` and `hospital`.

| Wording | Position | Active entries | Leader before | Group before | Leader after | Group after |
|---|---:|---:|---|---:|---|---:|
| Clinical | 26 | 34 | `hospital` | 0.8444 | `hospital` | 0.8409 |
| Everyday N1 | 26 | 33 | `doctor` | 0.2625 | `doctor` | 0.2507 |

The dictionary has a chance to change the answer even when no entry has been edited. That is the first change to measure. A similar leading word after reconstruction would still leave open whether the dictionary preserved the particular difference we want to study.

## How the wording changes the answer

### What would the dictionary have to preserve?

The [earlier lens](lesson_02_language_models.md) estimated which words a layer favored. On the earlier everyday versions, including the selected ones, the emergency group led and then lost the lead on 10/39, never led on 22/39 and finished first on 7/39. The controls held on 8/8. Those estimates expose no individual parts of the state. The leading words at the last layer disagreed with the CPU results on S4 N2, S7 N3, C4 O1.

[Plan E](DECISIONS.md#plan-e-rebuild-a-state-with-a-public-dictionary) fixed the public Gemma Scope dictionary with 16384 entries after block 6 of base Gemma. An entry contributes only when its weight exceeds a learned threshold and is positive. The number of active entries measures how much of the dictionary the encoder used. I rounded the rebuilt state back to the precision of the original before letting the model finish.

### Did a rebuilt donor still carry the known term contrast?

First I tested the last token of the term. [Lesson 7](lesson_07_mediation.md) describes recovery with the original clinical donor and specific recovery with two donors from the same other frame. I repeated those copies using rebuilt donors. The gap is the Kullback–Leibler divergence, the average log ratio of the two next-word probabilities weighted by the clinical distribution. A closer match gives a smaller gap.

D15 needed at least 9 frames recovering 0.50 of the gap and at least 9 gaining 0.25 with the paired donors. I kept gaps below 0.05 out of the ratios and in the original denominator. The dictionary passed this check.

| Case | Recovered | Paired | Omitted | Largest original self-copy error | Active entries | Direction agreement | Output divergence |
|---|---|---|---:|---:|---:|---:|---:|
| D15 | 12/12 | 12/12 | 0 | 0 | 93 | 0.9414 | 0.01022 |
| I20 | 7/12 | 11/12 | 0 | 0 | 164 | 0.8917 | 0.02638 |

The last three columns give medians after rebuilding the everyday term in place. Direction agreement is the cosine of the angle between original and rebuilt states. It reaches one for states pointing the same way, even when their lengths differ. Output divergence compares the whole next-word distribution before and after rebuilding. An exact copy of the original state tests the code separately.

A result on I20 illustrates the limit of a single count. The paired count reached 11/12 even though only 7/12 ordinary copies closed half the gap. I20 itself passed the earlier screen. It provides a comparison term, without any guarantee of a zero effect.

## How consistently it changes

**The dictionary failed the fit requirement.** It preserved the leading word on 48/48 prompts. Its squared error across the states was 2.216 times the error of using a single average state.

![Rebuilding the last position on S2 and C4 and checking the fit across all prompts](../../../data/exploratory/cs221m/figures/reconstruction.svg)

### Does the dictionary preserve differences between prompts?

At the last prompt token I rebuilt each state in place. The **fraction explained** starts at one. Subtract the sum of squared reconstruction errors divided by the sum of squared distances of the original states from their own group mean. This compares the reconstruction with predicting that single mean every time. A negative fraction means that the mean did better. The [calculation](../../../scripts/wording_circuits/lessons/scope.py) uses distances between pairs of prompts to recover the same denominator.

I required a fraction of at least 0.80 overall and separately in the selected situations and controls. I also required a median divergence of at most 0.05, median absolute change in group probability of at most 0.032 and agreement about whether the leader belongs to the group on a fraction of at least 0.90 of prompts. The thresholds use unrounded values. “Direction”, “active”, “divergence” and “movement” are medians. “Group kept” counts agreement about membership, including when both answers were outside.

| Prompts | Count | Fraction explained | Direction | Active | Divergence | Movement | Group kept | Passed |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All | 48 | -1.216 | 0.9497 | 35 | 0.0034 | 0.0126 | 48/48 | no |
| Selected | 32 | -1.686 | 0.9496 | 35 | 0.0033 | 0.0121 | 32/32 | no |
| Control | 16 | -0.857 | 0.9499 | 36 | 0.0034 | 0.0139 | 16/16 | no |

The next table counts changes from the original state to the rebuilt one. An entry or exit concerns the leader’s group. A large change has size at least 0.05 in group probability. A stable situation kept its original group membership on every version.

| Prompts | Probability rose / tied / fell | Word changes | Entries | Exits | Large rises | Large falls | Stable situations |
|---|---|---:|---:|---:|---:|---:|---:|
| All | 19 / 0 / 29 | 0/48 | 0 | 0 | 0 | 0 | 16/16 |
| Selected | 13 / 0 / 19 | 0/32 | 0 | 0 | 0 | 0 | 8/8 |
| Control | 6 / 0 / 10 | 0/16 | 0 | 0 | 0 | 0 | 8/8 |

### What happens to the wording comparison itself?

Now compare each clinical input with its everyday version, first with both states untouched, then with both rebuilt. The counts read from clinical to everyday. A clinical reference can enter several comparisons. An exit is a group word giving way to a word outside it. An entry goes the other way.

| Set | State | Pairs | Probability fell / tied / rose | Word changes | Exits | Entries |
|---|---|---:|---|---:|---:|---:|
| Selected | Original | 24 | 24 / 0 / 0 | 24 | 17 | 0 |
| Selected | Rebuilt | 24 | 24 / 0 / 0 | 24 | 17 | 0 |
| Control | Original | 8 | 3 / 0 / 5 | 1 | 0 | 0 |
| Control | Rebuilt | 8 | 4 / 0 / 4 | 1 | 0 | 0 |

The sign of the clinical minus everyday difference reversed on C8 O1 (-0.0035 to +0.0623). The initial gap was close to zero. The new run’s original leader differed from the [earlier screen](lesson_02_language_models.md) on S4 N2, a close comparison. I kept this worker’s own original and rebuilt answers together throughout.

The earlier unmodified comparison found repeated group exits on 7/8 Gemma and 1/8 Qwen situations, with 0/8 and 0/8 control exits. On Qwen the group probability rose on S1 N1, S6 N3, S7 N3. Only base Gemma had this reconstruction test.

For scale, a separate Gemma comparison found differences up to 0.032 per side between reduced precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more than 0.05 in 20/50 pairs and changed the leader in 14/50. These are warnings about small comparisons. They set no error bound for other models or other measures.

## What might fix it

One proposed fix would change only a dictionary entry that moves reliably with wording. Rebuilding the unedited state is the control for that intervention. Rebuilding the state alone moved group probability in both directions on controls. It preserved 16/16 control leaders, with a median absolute probability change of 0.0139.

A direction can look close when the inputs share a large common part. The differences between those inputs can still be smaller than the errors. A different dictionary would have to pass the same check on both groups before any change to an entry could be interpreted.

## What failed or was never measured

I stopped before choosing, naming or changing any entry. No such intervention ran on cases or controls. The failed fit concerns this dictionary, layer and prompt position. It cannot exclude useful information elsewhere. The layer estimates in [Lesson 2](lesson_02_language_models.md) address which words led and cannot substitute for this test.

The [public dictionary](https://huggingface.co/google/gemma-scope-2b-pt-res/tree/fd571b47c1c64851e9b1989792367b9babb4af63) downloaded without credentials. Both checks used the same snapshot and file digest. The model was the pinned base Gemma in bfloat16.

## Sources

[Dictionary check](../../../data/exploratory/cs221m/scope_check.csv) gives `case`, `arm`, `dst`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific`, `self_error`, `active`, `cosine` and `kl`. Both dictionary tables identify the snapshot in `dictionary_revision` and `dictionary_sha256`. The context table gives `fit_width` and `fit_block`. [Reconstruction](../../../data/exploratory/cs221m/scope_fit.csv) gives `case`, `arm`, `layer`, `position`, `distances`, `sse`, `active`, `cosine`, `kl`, `base_mass`, `rebuilt_mass`, `base_leader`, `rebuilt_leader`, `base_group` and `rebuilt_group`. The context keys are `fraction`, `fit_kl`, `precision`, `match_group` and `change_cut`.

[Base check](../../../data/exploratory/cs221m/base_check.csv) gives `case`, `arm`, `layer`, `gap`, `same`, `clean`, `corrupt`, `recovery`, `specific` and `self_error`. The context keys are `ratio_floor`, `ratio_gate`, `specific_gate` and `needed`. [Gemma](../../../data/exploratory/emergency_wording/stage1.csv) and [Qwen](../../../data/exploratory/emergency_wording/replication.csv) supply `case`, `arm`, `leader`, `top_tie`, `in_group`, `p1` through `p4`, `mass`, `drop` and `flip`. The context table gives `size_cut` and `case_cut` from the earlier plan. [Layer table](../../../data/exploratory/emergency_wording/stage2_lens.csv) gives `pair`, `case`, `arm`, `layer`, `choices`, `leader`, `cpu_leader`, `class` and `loss`.

[Context](../../../data/exploratory/cs221m/references.csv) gives `value`, `source` and `locator` for the precision and neutral-clause comparisons. [Roster](../../../data/exploratory/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. [Worked examples](../../../data/exploratory/cs221m/examples.json) supply the prose and field names.
