# Wording circuits handoff (exploratory)

This is an exploratory test of the base Gemma-2-2B model in bfloat16 on [model-written prompts](../../data/exploratory/wording_circuits/cases.json). The sentences are model-written, not clinician-reviewed. Predictions at a single token do not establish the quality or safety of care.

## What ran

The [plan](wording_circuits_plan_20261214.md) and cases were fixed at [edba09f1](https://github.com/michaeldgreenphd/patientwords-engine/commit/edba09f151d7fb7f34e6ea5c2b631e059e493cb5) before any model run.

## Loading, speed and verification

Both models loaded at the pinned revision in [the first smoke run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438509923). Bfloat16 took 195.57 seconds to load, peaked at 15,462,560 KiB and averaged 10.815 seconds over 20 forward passes. Float32 took 220.55 seconds to load, peaked at 14,643,012 KiB and averaged 9.138 seconds over 20 passes. Both had zero maximum probability error for the three identity tests. The subsequent vocabulary audit stopped both workers because one D16 start has no single-token match. This was a vocabulary check failure after loading. Neither job ran a screen.

The [repeat smoke](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49441072519) passed. Bfloat16 loaded in 168.66 seconds with a peak of 15,579,924 KiB and averaged 3.312 seconds per pass over 20 passes. Float32 loaded in 181.46 seconds with a peak of 14,970,392 KiB and averaged 18.533 seconds per pass over 20 passes. Peak memory is the process high-water mark in kibibytes. The three maximum probability errors were again zero for each precision. The printed inventory included `attn.hook_attn_scores`, `attn.hook_pattern`, `attn.hook_z` and the block input and output hooks at all 26 layers. The model has eight heads per layer. Float32 was used for timing and checks only.

## Screen

The full screen was requested in three parallel jobs after the repeat smoke passed. No outcome is available in this entry yet.

## Layers

No layer has been patched yet. There is no layer result to interpret.

## Heads

No attention head has been tested yet. No head claim is available.

## Choices I made

- I used the GitHub connector to create Git objects and advance only the named branch. I read the current branch tip before each update and required the expected parent and a fast-forward. The failed shell prevented local checks and a literal local pull before the first branch update. The hosted collector runs the quick path before its own pushes and rebases before pushing.
- I grouped the two duplicate English pairs under I09 and I16. I retained both Portuguese entries with distinct frames and marked the non-English entries as screen only. The term record explains the equivalence and spelling limits.
- I used the four listed starts together for D16 and the shared first start for B1 and B2. I24, I04 and I20 had no literal answer starts in the leads. I used the distribution rule for them and saved the top choices across all three wordings.
- I kept signed recovery and required small absolute control effects. A large effect in the other direction cannot qualify as a quiet control. I kept late final-position copies distinct from evidence about where a difference first arose.
- I kept the unavailable D16 start in the fixed list and stored both probabilities as null. The primary sum covers the three representable starts only. No shorter or differently cased piece is substituted.
- Full replay would exceed the layer timeout at the first measured speed. I added a comparison of full and resumed passes at three layers. The code only enables reuse when its largest probability difference stays within 0.0001.

## Runner minutes

I counted each job from start through completion, rounded up to a whole minute. The limit is 1,200 minutes. Pull request checks are excluded.

| Workflow run | Minutes | Running total |
|---|---|---|
| [Offline setup and first test run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49437893279) | 3 | 3 |
| [Offline check after the test fix](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438173927) | 3 | 6 |
| [Parallel smoke and vocabulary audit](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438509923) | 20 | 26 |
| [Repeat smoke and numerical agreement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49441072519) | 19 | 45 |

The workflow used 45 runner minutes in total.

## Software checks

The cloud computer failed during container creation. The initial [plan checks](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49434330759) passed at edba09f1 against site 58b5d299. The standalone run had 8,293 passes and 194 skips. The paired run had 8,455 passes and 32 skips. The four site gates and the browser boundary passed.

The first offline workflow request ran the seven quick files with 119 passes and six skips for the absent sibling checkout. A new workflow test also matched the extension of a test filename. The corrected test recognizes the secret context and guards against bracket access. That failed collector did not push a status file. Its [job log](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49437893279/job/152179674265) records the failure. The collector now also records failures of its own verification step.

The [second offline request](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438173927) passed the quick files, the focused tests (106 passed, three skips for workflows without a push trigger), lint, report and whitespace checks. The bot pushed its status after a pull with rebase. GitHub created a separate [pull request run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438320848) for the bot commit marked action_required with zero jobs. No model lane ran in response.

## What I would run next

On a larger base model I would repeat the fixed reference, changed and neutral comparisons on fresh frames, including I20. I would check the tokenizer again before any patch, use the same control thresholds and compare the depth as a fraction of the model's layers.
