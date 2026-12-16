# Wording circuits handoff (exploratory)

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

The [rerun plan](wording_circuits_rerun_plan_20261215.md) was fixed at
[2e18fe9c](https://github.com/michaeldgreenphd/patientwords-engine/commit/2e18fe9c070ad287dbdaf888b4b5614074e4eda7) before the first new request.
The [rerun report](wording_circuits_rerun_20261215.md) uses the
[separate CSV](../../data/exploratory/wording_circuits/rerun_stage2.csv).
The earlier handoff above describes the first run. All measurements here use
the same base Gemma-2-2B in bfloat16 on the same model-written frames.
The sentences have no clinical review. The original files remain unchanged.

### What the new comparison tests

Each changed prompt receives a copy from its own reference. Two further copies
come from the next frame, once with the reference wording and once with the
changed wording. Specific recovery measures the benefit of restoring the
wording in that donor while keeping its sentence fixed. I20 is a comparison
case because it already showed a gap in the screen. No heads are being tested.

### Deviations and choices

- The slowest worker in the first run took 119 minutes. The estimated 990 minutes
  for every layer exceeded the 531 available. I used even layers only for the
  intervening span. I kept all layers at the term and final position.
- I fixed the early check at layers 0–8 and left both thresholds and the denominator
  unchanged. D15 passed at the term from layer 0 through 15. The intervening
  span and the final position did not pass. At most seven frames passed specific
  recovery at any one final layer.
- I checked a faster way to reuse the part before the patch. D15 exceeded the
  fixed 0.0001 error tolerance at every site, so all recorded D15 predictions
  used individual copies with the verified first-run restart. The largest absolute
  difference between the first screen and the new D15 baseline was 0.110 nats.
  A nat is the unit of the distribution gap. No frame crossed the gap floor.
  The cause of the difference is unknown. Each ratio uses its own worker's baseline.
- The tokenizer found only clauses 4 and 5 matched B2 in all 12 frames. As fixed
  before measurement, I added a shortened version of clause 8 as the third filler.
  The median barrier-specific share was 0.985 with three fillers and 0.871 with
  the two originals alone. The count reaching half was 10 of 12 and 9 of 12,
  respectively. These are comparisons with these particular clauses.
- I kept all nonzero gaps in the descriptive share. Two small gaps dropped from
  the B2 layer and attention ratios. The barrier increased the named probability
  in one frame. No final layer held. Blocking all layers gave a median paired
  difference of 0.374 relative to the original gap. All 48 pairs had zero
  attention on the blocked tokens. B2 also used individual replays.
- D16 passed at the term in layers 2–5. The intervening span and the final
  position did not pass. Two gaps were below 0.05. As in the original screen,
  one named start had no matching token. Its probability remains missing.
  D16 used individual replays at the term. The intervening and final positions
  used the faster method after all three sampled comparisons at each site agreed
  exactly. These checks sampled one frame and do not establish agreement everywhere.
- The original plot scale jumped from 100% to 1,000% for small overshoots.
  I kept the underlying values unchanged and used a shared linear scale across
  positions in each rerun plot when all medians are within ±200%.
- One D16 frame changed sides of the gap floor. In frame 10, the probability
  gap went from 0.0435 on the original screen to 0.0507 here. It counted among
  exactly nine recovery passes at term layers 3 and 5. I kept the planned rule
  and added the margin to the report so the sensitivity is visible.
- The [first B1 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49635741568/job/152868894543)
  stopped during inference. GitHub had no worker log or artifact, and the
  collector recorded zero new rows. I charged every job and requested the
  missing case again without changing its design or replacing any observation.
- The [second B1 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49645863346/job/152905147569)
  also stopped during inference. Both collectors recorded zero B1 rows. Neither
  worker reached the upload step. The second request used 49 minutes, leaving
  129 in total. I limited the next B1 worker to 42 minutes and put the matched
  insertions and paired attention tests first. The last two cases now finish
  each layer across frames before moving on. This protects complete comparisons
  if time runs out. The planned thresholds and donor pairs still apply.
- Both lost workers have a GitHub annotation saying the runner lost contact.
  For the first, the original ten-minute grace period after timeout has also
  elapsed. Under the original convention that counts as a presumed memory
  kill. GitHub did not identify the cause.
- On the [short B1 run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49656952096)
  the worker exited with code 137 at the upload reserve. Its last saved counter
  still read zero. The collector, uploaded records and CSV agree on all 194
  rows. I checked the archive checksum and compared every field for each
  measured case. I kept the original status intact. Later workers save the
  counter after each row.
- B1 had a median barrier-specific share of 0.821. Eight of 12 frames reached
  half. The ordinary insertion share was 0.179. As in B2, only the two original
  clauses matched. Those alone gave 0.655 with seven of 12 reaching half.
  Applying the gap floor gave 0.604 with six of nine reaching half. All 48
  mask pairs had zero attention on the blocked tokens. The median paired
  difference for blocking all layers was 0.178.
- No final layer from 15 through 25 held in the short run. Layer 14 had only
  two frames. I reserved 20 worker minutes to fill the 178 missing cells only
  if all 12 baselines match exactly. I kept all completed rows and required
  each added row to record the repeated baseline and its own origin.
- The [continuation](../../data/exploratory/wording_circuits/status/49666159026-rerun-B1.json)
  found different checksums for the saved and repeated B1 baselines. It did
  not measure any further layers. The check establishes a mismatch but cannot
  locate its cause or size. I kept the first worker's 194 rows intact.
  Hollow points mark partial layers and cannot count toward a decision.
- The original estimate for I20 with even intervening layers was 219.1 minutes.
  After the continuation 78 minutes remained. I reserved 58 for I20 with
  20 for the other two jobs. This final request also checks whether sharing
  the last scoring operation across frames is accurate and faster.
- The [I20 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49669105589/job/152988319911)
  lost contact before upload. The collector had no artifact and saved no rows.
  I charged all 50 minutes and reserved eight worker minutes for one last
  attempt, plus 20 for setup and collection. To maximize complete layers I
  put the final position first, starting at the last block. This comparison
  cannot locate the origin of a wording change.

### Rerun minutes

Each job is rounded up separately from its start to completion. The total includes
the first 669 minutes and excludes pull request checks. The limit is 1,200 minutes.
The next request reserves its worker timeout plus 20 minutes for setup and collection.

| Run | Setup | Worker | Collection | Used | Total | Left |
|---|---:|---:|---:|---:|---:|---:|
| [D15](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49567981488) | 1 | 121 | 2 | 124 | 793 | 407 |
| [B2](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49595926087) | 1 | 51 | 1 | 53 | 846 | 354 |
| [D16](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49608957787) | 1 | 124 | 1 | 126 | 972 | 228 |
| [B1](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49635741568) | 1 | 48 | 1 | 50 | 1022 | 178 |
| [B1](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49645863346) | 1 | 47 | 1 | 49 | 1071 | 129 |
| [B1](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49656952096) | 1 | 41 | 1 | 43 | 1114 | 86 |
| [B1](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49666159026) | 1 | 5 | 2 | 8 | 1122 | 78 |
| [I20](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49669105589) | 1 | 48 | 1 | 50 | 1172 | 28 |

### Rerun checks

At [7d1dc195](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49567994669)
the hosted standalone suite passed 8,376 tests and skipped 194. The paired job
passed 8,538 and skipped 32 with site `9ae2db0b`. Its four gates and the browser
boundary passed. The local suite with site `58b5d299` passed 8,536 tests and skipped
34. Two browser checks needed an explicit browser path. The default temporary
directory has a Git marker that made two preview tests reject their fixtures.
With Chromium and an isolated temporary directory, both files passed all 88 tests.
The local contract, claims and seal checks passed and all 23 pages loaded.

I separately recomputed the alignment, both recovery ratios, layer counts and
the checksum from the CSV. The first run's plan, reports, cases and three CSVs
match the original commit byte for byte.
