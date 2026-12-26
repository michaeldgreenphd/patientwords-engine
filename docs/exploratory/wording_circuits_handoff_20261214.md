# Wording circuits handoff (exploratory)

The [December 15 exploratory rerun](#december-15-2026-exploratory-rerun) found that the wording difference transferred at the term for D15 and D16. See that section for the new control, barrier comparisons, missing measurements and final runner total.

## December 14 result under the original control

**No tested layer passed both the recovery and control rules.** This exploratory test used the base model `google/gemma-2-2b` in bfloat16, a reduced precision format, on [model-written prompts](../../data/exploratory/wording_circuits/cases.json). The sentences are model-written, not clinician-reviewed. A token can be a word or part of one. Its probability cannot establish the quality or safety of care.

## What ran

The [plan](wording_circuits_plan_20261214.md) and cases were fixed at [edba09f1](https://github.com/michaeldgreenphd/patientwords-engine/commit/edba09f151d7fb7f34e6ea5c2b631e059e493cb5) before any model run. GitHub Actions ran the model at revision `c5ebcd40d208330abc697524c919956e692655cf` on CPUs. No hosted attribution graph or transcoder supplied an observation.

A frame is one invented wording with a slot for the term. A neutral edit changes one ordinary word in the reference. Activation patching copies an internal state from the reference prompt into the changed prompt. Recovery measures how much of the original gap closes. The control copies the same position from an unrelated sentence.

### Screen

The [screen](wording_circuits_stage1_20261214.md) covered all 12 rewordings of 35 cases, including all 26 English cases and nine unchecked non-English cases, with I45 omitted. Of 25 eligible cases, 20 passed, but the negative control I20 also passed in nine frames with only two top-token changes, so the screen alone cannot show a specific shift in advice.

### Layers

The [layer report and five figures](wording_circuits_stage2_20261214.md) cover D15, D14, I18b, I09 and I20 at both positions in all 26 layers, with no dropped ratios. Excluding I20, 82 of 208 combinations of case, position and layer recovered at least half the gap in nine or more frames, but the unrelated patch stayed below a tenth of the gap in magnitude in at most four frames at those sites.

### Heads

No layer qualified for a search of attention heads, the model components that read information from other positions. The [head report](wording_circuits_stage3_20261214.md) records that no head removals, path tests or fresh rewordings ran, so there is no measured head effect to report.

## How to read the screen

Only B2, the lack of a nearby doctor, passed among the cases with named answer starts. Across frames, the median probability of a token beginning with ` doctor` was 0.690 without the barrier, 0.313 with the barrier and 0.681 after a neutral edit. The leading token changed once for the barrier and once for the neutral edit. B1 cleared the rule in five frames and D16 in six. The other screen positives came from a change across the whole next-token distribution.

Each of the four swaps tested by layer is marked as a partial match in meaning. D14 and D15 also share a clinical counterpart. The experiment cannot separate vocabulary, meaning and grammar in these pairs. The unrelated patch often widened the gap. A large change in either direction failed the control rule.

## Loading, speed and verification

The initial check, called a smoke run, measured loading, speed and three tests of unchanged predictions. Copying a state into its own run, copying every position at the first layer across equal-length inputs and removing zero heads each reproduced the expected probabilities exactly. A forward pass computes a prediction from the prompt.

Both precisions loaded at the pinned revision in [the first smoke run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438509923). Bfloat16 took 195.57 seconds to load, peaked at 15,462,560 KiB and averaged 10.815 seconds per pass over 20 forward passes. Float32 took 220.55 seconds to load, peaked at 14,643,012 KiB and averaged 9.138 seconds per pass over 20 passes. Both had zero maximum probability error for the three identity tests. The subsequent vocabulary audit stopped both workers because one D16 start has no single-token match. This was a vocabulary check failure after loading. Neither job ran a screen.

The [repeat smoke](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49441072519) passed. Bfloat16 loaded in 168.66 seconds with a peak of 15,579,924 KiB and averaged 3.312 seconds per pass over 20 passes. Float32 loaded in 181.46 seconds with a peak of 14,970,392 KiB and averaged 18.533 seconds per pass over 20 passes. Peak memory is the process high-water mark in kibibytes. The three maximum probability errors were again zero for each precision. The printed inventory included `attn.hook_attn_scores`, `attn.hook_pattern`, `attn.hook_z` and the block input and output hooks at all 26 layers. The model has eight heads per layer. Float32 was used for timing and checks only.

The layer workers repeated the unpatched predictions. The largest differences from the screen in Kullback–Leibler divergence, a measure of distribution change, were 0.063 nats for D14 and 0.038 for I20. The other three cases agreed exactly. No frame crossed the minimum gap for reporting recovery. The cause of the differences is unknown. I used each worker's own baseline for its ratios.

## Choices I made

- Until the local shell became available at 02:41 UTC, I used the GitHub connector to create commits and advance only the named branch. I read the current branch tip before each update and required the expected parent and a fast-forward. I could not run the local quick path or a literal pull before those early updates. The hosted collector runs the quick path and rebases before pushing.
- I grouped the two duplicate English pairs under I09 and I16. I retained both Portuguese entries with distinct frames and marked the non-English entries as screen only. The term record explains the equivalence and spelling limits.
- I used the four listed starts together for D16 and the shared first start for B1 and B2. I24, I04 and I20 had no literal answer starts in the leads. I used the distribution rule for them and saved the top choices across all three wordings.
- I kept signed recovery and required small absolute control effects. A large effect in the other direction cannot qualify as a quiet control. I kept late final-position copies distinct from evidence about where a difference first arose.
- I kept the unavailable D16 start in the fixed list and stored both probabilities as null. The primary sum covers the three representable starts only. No shorter or differently cased piece is substituted.
- Full replay would exceed the layer timeout at the first measured speed. I added a comparison of full and resumed passes at three layers. The code only enables reuse when its largest probability difference stays within 0.0001.
- The [lost worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49443343372/job/152198134862) sent neither a status file nor any observations. GitHub reported lost communication at 02:48 UTC. I allowed a repeat only for planned cases with no saved rows. The collector rejects any overlap and keeps the first run identifier for each existing row.
- The [second missing worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49453158583/job/152231485809) was cancelled at 04:08 UTC. Neither lost worker supplied a status within ten minutes of its timeout. Under the requested rule I treated them as memory kills. GitHub confirmed the first lost contact and the second was cancelled, without establishing the memory cause. I cut I45 first and reserved the last 90 seconds of later timeouts to upload any partial output.
- I reserved the entire timeout for each worker, including I20. Only the four highest-ranked swaps fit in the first request alongside I20. The slowest job took 119 minutes. The [timing rule](wording_circuits_plan_20261214.md#deviations) left too little time for B2 and D17. Neither entered the layer tests, so no barrier filler or attention blocking ran.
- I kept I20 as the negative control despite its screen result. I did not lower the thresholds or substitute the next case after looking at the controls.
- I kept all signed ratios in the CSV. To keep large negative values from hiding changes near zero, each step beyond full recovery in either direction multiplies the plotted magnitude by ten.

## Runner minutes

I counted each job from start through completion, rounded up to a whole minute. The limit is 1,200 minutes. Pull request checks are excluded.

| Workflow run | Minutes | Running total |
|---|---|---|
| [Offline setup and first test run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49437893279) | 3 | 3 |
| [Offline check after the test fix](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438173927) | 3 | 6 |
| [Parallel smoke and vocabulary audit](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438509923) | 20 | 26 |
| [Repeat smoke and numerical agreement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49441072519) | 19 | 45 |
| [First screen including the lost worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49443343372) | 149 | 194 |
| [Repeat screen including the cancelled worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49453158583) | 107 | 301 |
| [Last English screen cases](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49460793863) | 28 | 329 |
| [Layer tests and collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49462975958) | 337 | 666 |
| [Offline head report and final status](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49480676749) | 3 | 669 |

The workflow used 669 of 1,200 runner minutes. Stage 3 used no inference minutes. The [request](../../data/exploratory/wording_circuits/run_request.json) is now in offline mode.

## Software checks

The cloud computer failed during container creation. The initial [plan checks](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49434330759) passed at edba09f1 against site 58b5d299. The standalone run had 8,293 passes and 194 skips. The paired run had 8,455 passes and 32 skips. The four site gates and the browser boundary passed.

The first offline workflow request ran the seven quick files with 119 passes and six skips for the absent sibling checkout. A new workflow test also matched the extension of a test filename. The corrected test recognizes the secret context and guards against bracket access. That failed collector did not push a status file. Its [job log](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49437893279/job/152179674265) records the failure. The collector now also records failures of its own verification step.

The [second offline request](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438173927) passed the quick files, the focused tests (106 passed, three skips for workflows without a push trigger), lint, report and whitespace checks. The bot pushed its status after a pull with rebase. GitHub created a separate [pull request run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49438320848) for the bot commit marked action_required with zero jobs. No model lane ran in response.

The [checks on the first screen request](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49443347256) passed. There were 8,353 passes and 194 skips in the standalone suite, then 8,515 passes and 32 skips with site 58b5d299. The four site gates and the browser boundary passed. The cloud shell became available at 02:41 UTC. From that point I used a local pull with rebase and ran the quick checks before each push.

The first local full-suite attempts rejected temporary fixtures because the sandbox placed a Git marker in the temporary directory. Repeating `python -m pytest -q -ra` with an isolated temporary directory passed with 8,386 tests and 164 skips. The [hosted repeat screen checks](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49453163967) had 8,356 standalone passes and 194 skips, then 8,518 paired passes and 32 skips on site 58b5d299. The paired gates and 21 browser boundary checks passed.

## Reproducing the checks

From the engine root, `python -m scripts.wording_circuits.report --check` verifies the three reports and five figures against the recorded measurements. The check also validates the probability sums, leading token changes, gap arithmetic and recovery ratios. The offline command `python -m pytest -q -ra tests/test_wording_circuits_*.py tests/test_workflow_created_guard.py tests/test_model_pins.py` had 114 passes and three skips for workflows with no push trigger.

I checked that the plan at edba09f1 remains the exact prefix of the current file and that the cases are byte-for-byte unchanged. I independently recomputed the ranking and both layer counts from the CSVs. The 288 first-screen rows and then the 384 rows after the first recovery request were unchanged in the combined file. At the last layer, the final-position copies recovered the full gap and the term copies had zero effect in every frame. This matches the fact that the final layer has no later block to carry a term change to the prediction position.

With companion site `58b5d299e6589169de198347f957757ac1df636f`, the local checks of shared conventions, specialty mapping, claims, seals and provenance passed 70 tests. The frontend contract had no errors or warnings. Its existing notes covered unjoined rows and an unsent record. The claims matched their sources. The seal scan was clean. The six unrelated historical advice records marked stale by the contract check were left alone.

The final local run of `python -m pytest -q -ra` passed 8,390 tests and skipped 164. The skips included 132 for the missing browser package and 22 for other optional dependencies. The remaining ten were study, fixture and workflow conditions. The [pull request checks](https://github.com/michaeldgreenphd/patientwords-engine/pull/212/checks) run browser tests on the hosted paired checkout. Local tests used no model weights.

The [quick path](../../verify.md#quick-path) passed all 125 tests with the companion checkout. I also ran `python -m ruff check .`, `git diff --check`, `git diff --cached --check` and `git diff --check bf0a116a...HEAD`. The branch changes only the exploratory workflow, package, tests, data, reports and the two requested indexes.

## What I would run next

On a larger base model I would first retest B2 with a token-matched filler and attention blocking, alongside B1, D16 and the I20 negative control. I would use fresh frames reviewed for equivalence and for whether the next token can identify a care choice. I would check the model's vocabulary for every named start before running, keep the same thresholds, compare depth as a fraction of the layers and require a passing unrelated control before testing heads.

## December 15, 2026 exploratory rerun

The [new plan](wording_circuits_rerun_plan_20261215.md) was committed at
[2e18fe9c](https://github.com/michaeldgreenphd/patientwords-engine/commit/2e18fe9c070ad287dbdaf888b4b5614074e4eda7)
before the first new model request. The [rerun report](wording_circuits_rerun_20261215.md)
and [separate CSV](../../data/exploratory/wording_circuits/rerun_stage2.csv)
use the frozen, model-written frames without clinical review. The original
plan, three stage reports, three CSVs, figures and cases remain unchanged.
All results concern the next token from the pinned base Gemma-2-2B in bfloat16.

### Which positions carried the change?

The first rule asked a copy from an unrelated sentence to have almost no
effect. Here the two donors share a sentence. They differ only in the
wording under test. Specific recovery measures how much the reference
wording helps when both donors come from the next frame. The last frame
uses the first. We count ordinary and specific recovery separately at the
same layer. These comparisons reuse frames and do not establish clinical effects.

- **D15 passed the method check.** The last term token held at layers 0–15,
  including all nine early layers. Neither the intervening span nor the final
  position held. At most seven frames passed specific recovery at a final layer.
- **D16 held at the last term token at layers 2–5.** Neither other site held.
  Two gaps were below 0.05. One answer start had no matching token, so its
  probability remains missing. Frame 10 moved from a gap of 0.0435 in the
  original screen to 0.0507 here. It contributed one of exactly nine recovery
  passes at layers 3 and 5. A small change near the floor could change these counts.
- No final-position layer held for B2. No complete B1 final-position test
  held at layers 15–25. Layer 14 had two frames, and layers 0–13 had none.
  The early B1 layers remain unresolved.
- **I20 remains unmeasured in the rerun.** Its earlier screen showed a gap,
  so it is a comparison case. Neither attempt returned a worker artifact.
  We cannot infer whether it would have met either transfer threshold.

### How much of the change was specific to the barrier?

The share compares the barrier with the middle probability from three
ordinary insertions in each frame. We take the median of the resulting
frame shares. Each row below describes these particular fillers. It does
not isolate meaning from every other way those clauses differ.

| Case | Barrier share | Ordinary insertion share | Frames at or above half | Two originals alone | After applying the gap floor |
|---|---:|---:|---:|---:|---:|
| B2 | 0.985 | 0.015 | 10 of 12 | 0.871 (9 of 12) | 1.006 (10 of 10) |
| B1 | 0.821 | 0.179 | 8 of 12 | 0.655 (7 of 12) | 0.604 (6 of 9) |

Each barrier increased the named probability in one frame. The headline
includes those reversals and small nonzero gaps. The gap floor removed
two B2 frames and three B1 frames from recovery ratios. B1 is particularly
sensitive to the choice of fillers and to small denominators.

Blocking the final position from reading the inserted words left zero
attention on them in all 48 pairs per barrier. With all layers blocked,
the median paired difference in the fraction of the gap removed was
0.374 for B2 and 0.178 for B1. Each difference subtracts the effect of
blocking the first filler in that frame before taking the median. The
[report](wording_circuits_rerun_20261215.md) gives every window and the
descriptive B2 token starts.

### Deviations and choices

- The first run's slowest layer job took 119 minutes. Scaling by the number
  of predictions gave about 990 minutes for the full grid. I limited the
  intervening span to even layers before measurement. I kept the 0.05 gap
  floor, the denominator of 12, both thresholds and the next-frame pairing.
  No attention heads were tested in the rerun.
- The tokenizer found only clauses 4 and 5 matched the eight inserted tokens
  in all 24 barrier frames. The third clause was a shortened version of clause
  8, outside the original list. I fixed that fallback before measurement
  and reported the two original clauses separately.
- I checked faster calculations against individual replays on the first frame
  at early, middle and late layers. D15 and B2 used individual replays.
  D16 used them at the term. Reusing the unchanged prefix passed all three
  sampled checks exactly at its two other sites and at the B1 final position.
  This sampling does not establish agreement everywhere. The largest change
  in a D15 baseline from its original screen was 0.110 nats, the unit of its
  distribution gap. No D15 frame changed sides of the floor. Each recovery
  uses the baseline measured by its own worker.
- Two B1 workers lost contact before uploading. I shortened the next job,
  put the insertion and attention comparisons first, then finished each
  layer across frames. That worker exited with code 137 at the upload reserve.
  Its initial status still said zero rows. The [collector](../../data/exploratory/wording_circuits/status/49656952096-request.json)
  and uploaded observations accounted for all 194 B1 rows. I verified the
  artifact checksum and matched every field to the CSV. I retained the
  worker's original counter. Later workers save the count after each row.
- The [continuation](../../data/exploratory/wording_circuits/status/49666159026-rerun-B1.json)
  could add only the 178 missing B1 rows. A checksum of the repeated
  baselines differed, so it stopped without adding any. The check does not
  identify the cause or size of that difference.
- The first I20 worker lost contact. The retry was set to save each baseline
  as it became available and to test final positions first.
  I requested cancellation when it ran past its eight-minute timeout.
  GitHub recorded a timeout and 13 elapsed worker minutes. No I20 rows
  arrived. The collector returned the request to offline mode.
- The original reporting convention treats a worker that misses its
  timeout and ten-minute grace period without a worker status as a presumed
  memory kill. That applies to the two lost B1 workers and both I20 workers.
  GitHub reported lost communication on three and a timeout on the last.
  It did not establish a memory cause. Their separate collector records
  contain no measurements.

### Rerun minutes

I charged every job separately from start to finish, rounding each duration
up to a minute. The table excludes pull request checks and starts after
the first 669 minutes. Its last two columns include both runs.

| Request | Setup | Worker | Collection | Used | Total | Left |
|---|---:|---:|---:|---:|---:|---:|
| [D15](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49567981488) | 1 | 121 | 2 | 124 | 793 | 407 |
| [B2](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49595926087) | 1 | 51 | 1 | 53 | 846 | 354 |
| [D16](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49608957787) | 1 | 124 | 1 | 126 | 972 | 228 |
| [B1 lost contact](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49635741568) | 1 | 48 | 1 | 50 | 1022 | 178 |
| [B1 lost contact again](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49645863346) | 1 | 47 | 1 | 49 | 1071 | 129 |
| [B1 partial upload](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49656952096) | 1 | 41 | 1 | 43 | 1114 | 86 |
| [B1 baseline check](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49666159026) | 1 | 5 | 2 | 8 | 1122 | 78 |
| [I20 lost contact](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49669105589) | 1 | 48 | 1 | 50 | 1172 | 28 |
| [I20 short retry](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49679299445) | 1 | 13 | 1 | 15 | 1187 | 13 |

The rerun used **518 of 531** minutes. Both runs used **1,187 of 1,200**.
The 13 remaining minutes cannot cover the full setup and collection
reservation of 20. The [request](../../data/exploratory/wording_circuits/run_request.json)
is offline. No paid lane ran.

### Rerun checks

With the collected results, `python -m pytest -q -ra` passed 8,572 tests
and skipped 32 locally with Chromium and site `9ae2db0b`. The skips covered
optional packages, historical inputs, workflow applicability and study-specific
exclusions. The report and replay tests passed all 50 checks. I verified the
seven-file quick path, `python -m ruff check .`, `git diff --check` and
`python -m scripts.wording_circuits.report --check`.

The separate paired tests passed all 70 checks. The site contract check
reported no errors or warnings. It listed the same six stale advice records
as the earlier run, outside this work. The claims matched their sources,
the seal scan found no matches across 1,503 files and all 23 browser pages
passed. I rechecked the rounded job durations for all 18 requests using
the GitHub start and finish times.

At [d837b8c8](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49669116042)
the hosted standalone suite passed 8,408 tests and skipped 194. The paired
suite passed 8,570 and skipped 32 with site `9ae2db0b`. The four paired
checks passed. The seal scan found no matches and all 23 pages and all 21
synthetic boundary checks passed.

During setup, the earlier local suite at site `58b5d299` passed 8,536 and
skipped 34. Two browser checks needed an explicit browser path. The default
temporary directory had a Git marker that made two preview tests reject
their fixtures. With Chromium and an isolated temporary directory, those
two files passed all 88 tests.

I matched all 2,150 CSV rows field for field to the downloaded GitHub
artifacts after checking the archive hashes. I independently recomputed
position overlaps, signed recovery, specific recovery, drops, votes,
filler shares and paired attention differences. All four plots and the
report are generated from the CSV. The original cases, plan, reports,
figures and three tables match [82af8837](https://github.com/michaeldgreenphd/patientwords-engine/commit/82af8837429b614dae65d1ac40a20b147029a3ec) byte for byte.

### What I would test next

With a new budget I would first finish B1 and I20 on a consistent worker
type, saving smaller groups of complete layers separately. On a larger base
model I would repeat D15 as the method check and D16 as the transfer test.
I would compare both barriers with a broader set of ordinary clauses matched
for token count, using reviewed frames and recording whether small gaps change
which layers pass. I would keep attention blocking separate from claims about
individual heads.
