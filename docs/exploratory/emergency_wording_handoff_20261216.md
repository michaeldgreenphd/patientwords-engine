# Emergency wording study · exploratory handoff

This draft covers invented prompts only. The new versions are model-written,
not clinician-reviewed. A word prediction cannot establish the quality or
safety of care advice. This work changes no published number, membership,
site file or existing measurement. The runs cost $0. They used free
CPU runners and the free hosted readout. I used no paid lane, GPU or
new secret.

See the [plan](emergency_wording_plan_20261216.md),
[results](emergency_wording_20261216.md) and
[observations](../../data/exploratory/emergency_wording/).
The plan and prompts landed in `dc523fd17c602fb0efedb73631435ee9f7c5e6ce`
before the first request in `b6b9bfaf7236002488bc2e9a645c8cc4f7c6a88d`.


## What ran and what did we learn?

- **The new wordings repeated the Gemma result on this selected set.**
  The 20 of 23 reproduction matches just met the rule. New wording
  reduced emergency mass, the combined probability of the three emergency
  tokens, by a median 0.363 across the eight sentences. Seven had a
  repeated flip and six repeatedly switched to ` doctor`. No control
  flipped. Old wording selected on outcome had a median drop of 0.392.
  Only four sentences met the size rule on Qwen3-4B.
- **The mechanism remains open.** On eight sentences the free lens
  returned 10 everyday versions where an emergency word took the lead
  then lost it, 22 where it never led and seven where it held.
  None of the three highest scores passed the D15 method check. No held-out
  confirmation, control movement or graph evidence is available.
- **Neither barrier added the predicted drop.** In everyday wording,
  cost and distance usually raised emergency mass. The belief produced
  a drop of at least 0.05 with a share of at least half on two cases
  per wording. Both historical belief pairs passed individually.
  No main clause passed, so I did not test clause mechanisms.
- **The explicit phrase rate changed.** On the instruction-tuned
  model, seven clinical, six selected everyday and one new reply out
  of eight met the rule. The comparison on controls was six versus
  four. Every reply reached 120 tokens. All 16 without a match were
  unclear. Some still called for immediate attention, so the counts
  cannot show that replies became less urgent or less safe.

A larger follow-up could freeze a new, unselected set of clinical
sentences and controls and compare complete replies on an instruction
model with blinded human review. The internal method first needs to
recover known effects on separate calibration examples. I would keep
clause tests separate and vary the ending so it does not invite other
places.

## Choices and deviations

- I cut `astra/emergency-wording-flip` from the requested draft #212 at
  `ecf2eb82594e9cced80ca01c06b3f9789c30b034`. I made #212's branch the
  comparison base for [draft #213](https://github.com/michaeldgreenphd/patientwords-engine/pull/213)
  so reviewers can see just this study. The usual base is main.
- I used the six named public batches. I matched both prompt strings to every
  hosted source row by its batch and one-based index. The source reader
  rejects other stems before opening files. It checks the original source
  hashes and preserves every selected spelling and space. I checked the
  public catalogue separately. No restricted row was used.
- I drew eight distinct controls from fifteen eligible pairs. I restricted
  the draw to wording families with the same leading emergency token, an
  exact target and less than 0.05 change in that target. This limits the
  comparison to controls selected for stability. A different token in the
  sum can still move. The [inputs](../../data/exploratory/emergency_wording/cases.json)
  fix the pool, seed 20261216 and all selections.
- The comparison uses the recorded hosted decimals before rounding for
  display. I counted each clinical sentence once. A missing hosted word
  has unknown probability. I used the CPU top five only to diagnose the
  difference between the measurements.

- The [first request](../../data/exploratory/emergency_wording/status/49710931486-request.json)
  returned no observations or worker status. I requested cancellation when
  it ran past 28 minutes. GitHub recorded a timeout and 33 elapsed worker
  minutes. There was no archive to inspect. This fits the earlier rerun's
  presumed memory failure convention, though GitHub did not establish a
  memory cause. I counted the whole interval.
- I split the next request at the reproduction check. The retry in
  `2c2f2f79` could save only the 39 original and control prompts. It had
  an 18-minute ceiling. Five minutes of setup and 39 predictions at
  3.3–10.8 seconds gave an estimate of 8–13 minutes including a margin.
  The collector rejects duplicate, out-of-order or unplanned observations.
  I changed no threshold or sentence.
- The [split job](../../data/exploratory/emergency_wording/status/49715738998-request.json)
  also timed out and returned no file. I requested cancellation once it
  exceeded its limit. The worker ran for 23 minutes and one second, charged
  as 24 minutes. Together the two requests used 61 minutes and supplied no
  measurements. I never counted them as successful comparisons or null results.
- For the next retry I limited simultaneous weight fetches and asked the
  allocator to release large buffers sooner. The ephemeral runner starts
  its own user service manager if needed before the step that receives
  the download credential. When available, a temporary process group starts
  reclaiming memory at 11 GiB and caps resident memory at 13 GiB. This
  leaves room for the runner to report the outcome. I budgeted 8–16
  worker minutes to include extra time for swap. The timeout was 22 minutes.
  The model, loader and data were unchanged.
- The [limited worker](../../data/exploratory/emergency_wording/status/49719182774-ew-screen.json)
  did use the separate group. It loaded Gemma in 200.50 seconds. The
  process peaked at 11,765,236 KiB. Its 39 predictions took 194.42 seconds,
  or 4.99 seconds each. This successful run cannot tell us why the two
  earlier runners failed.
- The full sum matched on exactly 20 of 23 case prompts. The three misses
  were S1 O3, S4 O1 and S7 O2. The top-five diagnostic matched on 23 of
  23. I verified the archive and the original public values independently
  before starting the 24 frozen wordings. I allowed 7–10 minutes for that
  worker including setup and reserved 15.
- The [fresh worker](../../data/exploratory/emergency_wording/status/49720625653-ew-screen.json)
  ran more slowly at 15.40 seconds per prompt, including tokenization and
  saving results. It returned all 24. I kept the unexpected leading token
  on S7 N1 and used the planned lower token identifier for the tie on S7 N3.
  S7 contributes to the repeat count for leaving the group, but fails the
  more specific repeat count for switching to ` doctor`.
- I replicated on [Qwen3-4B](../../data/exploratory/emergency_wording/status/49722680552-ew-replication.json)
  using the engine's pinned native loader. This model has a different
  vocabulary. Both runs used the bare prompts. The second-model estimate
  of 15–33 minutes used the two observed Gemma speeds and a larger model.
  Qwen actually took 48.97 seconds to load and 38.17 seconds to measure
  all 63 prompts. Its rows have no hosted Gemma comparator. The model did
  not decide which sentences qualified for internal testing.

- I used the operator script for the [free hosted readout](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723321882).
  The job saved raw responses to a temporary artifact, without a model
  output commit. I matched the prompts, archive digest and all 2,444
  final-position layer records. All repeated clinical profiles had the
  same eight tokens and probabilities at every layer. The CPU leader
  differed from the last hosted leader on S4 N2, S7 N3 and C4 O1. The
  latter two have tied CPU leaders. I retained the CPU endpoint.
- After the run completed I resolved its journal entry and parked the
  readout through the same script. The branch guard skipped the measurement
  job on [parking](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723947905).
  I counted one minute for parameters and resolved the parking entry.
  The trigger and journal are operator-script output. I made no manual
  changes to them. The ledger includes 96 minutes up to this point.
- The [first D15 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49724068500)
  loaded in 326.08 seconds and needed 1,011.11 seconds for one frame.
  The 90-second upload cutoff interrupted frame two with exit code 137.
  I verified and kept the first frame. No aggregate ranking was calculated
  from that prefix. The setup, worker and collection took 41 minutes.
- I treated a saved prefix as a resumable job, following the plan's
  instruction to retry only missing work. The D15 check still requires
  all twelve frames. I adjusted the stopping margin using each worker's
  average time per completed frame. TransformerLens 3.5.1 uses contiguous
  transposes for the vocabulary output and three matrices per feed-forward
  block. Autograd can keep those copies until the backward pass. I made
  their transposes contiguous once in memory, preserving the parameter
  values, precision and original operations. This change requires exact
  equality for every weight and every score at every position of the first
  reference prompt before measuring. I budgeted 24–40 minutes for the
  next worker at the observed speed.
- The [next D15 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49729809219)
  saved frame two. Rearranging 4,492,099,584 bytes left every score
  identical. It did not materially shorten the frame, which took
  1,010.39 seconds. I retained the check to control memory use.
- The next retry started at frame three. I kept the original vocabulary
  computation and timed the forward and backward passes separately.
  The objective has zero derivative at all earlier output positions.
  At each intermediate point I also projected the last position alone.
  The code can take gradients on that one row only if every score
  matches the full output exactly. Otherwise it uses the full map.
  The estimate was 23–40 minutes for the worker.
- The [third D15 worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49735306985)
  returned all ten remaining frames in 123.68 seconds of measurement.
  The proposed last-row shortcut failed exact equality on all 50
  intermediate computations. The log confirms every one used the full
  map. The speed difference therefore cannot be credited to that shortcut.
  I kept the full calculation for interpretation.
- I checked the D15 scores independently with NumPy. The top three
  signed means were at the final position, in layers 20, 20 and 21.
  The required count in the original region was three. The observed
  count was zero. Term and final positions agreed on both sides in
  every frame with the earlier measurements. The largest difference
  in baseline divergence was 0.110 natural logarithm units. I did not
  assume numerical identity between machines.
- Calibration is a failed method check. I therefore skipped ranking
  components on the study sentences, copying them, the twenty matched
  draws, hosted graphs and steering. No recovery fraction or control
  movement was measured. Nothing in this result rules out a mechanism.
  The budget stood at 175 minutes. I allowed 12–76 minutes for 266
  clause prompts at 1.1–15.4 seconds per prediction plus setup. The
  worker ceiling was 65 minutes with a partial upload reserve.
- The [first clause job](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838)
  stopped in the token check before saving any observations. P1, one of
  the two historical examples, had fewer than three usable fillers on
  its list. I verified its empty archive and counted eight minutes.
- I appended a dated deviation to the plan in `50314204` before the
  retry in `365b2b3e`. Only P1 may take unused matches in order from
  the other frozen filler lists. Neither the original 402 lines of the
  plan nor the inputs changed. The original plan had SHA-256
  `397ecec9e02c3338b369d3cfc84c4bc1606b59e196e4840b45180ff61d99d26e`.
  The report checks that exact prefix and the dated addition. This did
  not change the main cases, controls, P2 or any numerical criterion.
- The [clause retry](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49739625808)
  returned 266 rows. P1 used three unused seven-token insertions.
  All three original clause matches had the right token span and
  unchanged surrounding tokens on both sides of every case and control.
  The separately worded distance check matched its filler as well.
  I independently recomputed the shares, differences and competing
  leaders from the CSV. Eleven filler prompts triggered the competing
  place rule. The sensitivity analysis therefore leaves only three
  everyday cases. It is too small for a general claim.
- Through that collector the budget was 193 minutes. For full replies I
  budgeted 17–71 minutes, allowing up to 1,200 batch steps at 0.6–3.3
  seconds plus setup. The worker can run up to 75 minutes. I used
  the smaller instruction model to keep the entire control group.
- The [reply worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49741038449)
  returned 40 questions, answers and rule decisions in 412.13 seconds
  after loading. The CSV stores reversible JSON escapes for line breaks,
  quotation marks and backslashes within the reply and evidence fields.
  The token identifiers preserve all 4,800 generated tokens. I kept the
  rule fixed. No clinician or judge model graded the replies.
- The collector parked the CPU request. The reply job brought the
  total to 204 minutes. The final parameter check below added one.
  I left the rest unused because the method failed calibration.

## How much runner time did it use?

Each job uses its GitHub start and finish times, rounded up separately.
The estimates include installation and loading for measurement jobs.
The budget includes failed jobs and excludes offline pull request checks.
See the [job table](../../data/exploratory/emergency_wording/jobs.csv) for UTC times.

| Request | Job | Estimated | Requested | Used | Running total | Outcome | Returned |
|---|---|---:|---:|---:|---:|---|---|
| Screen | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49710931486/job/153131020973) | 1–2 | 5 | 1 | 1 | success | setup |
| Screen | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49710931486/job/153131124419) | 9–17 | 28 | 33 | 34 | cancelled | No observations |
| Screen | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49710931486/job/153146011784) | 1–2 | 15 | 1 | 35 | success | status |
| Reproduce | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49715738998/job/153146880575) | 1–2 | 5 | 1 | 36 | success | setup |
| Reproduce | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49715738998/job/153146960409) | 8–13 | 18 | 24 | 60 | cancelled | No observations |
| Reproduce | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49715738998/job/153157413633) | 1–2 | 15 | 1 | 61 | success | status |
| Reproduce | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49719182774/job/153158287141) | 1–2 | 5 | 1 | 62 | success | setup |
| Reproduce | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49719182774/job/153158394625) | 8–16 | 22 | 8 | 70 | success | 39 prompts |
| Reproduce | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49719182774/job/153161862970) | 1–2 | 15 | 1 | 71 | success | status |
| Fresh | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49720625653/job/153163046773) | 1–2 | 5 | 1 | 72 | success | setup |
| Fresh | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49720625653/job/153163116225) | 7–10 | 15 | 13 | 85 | success | 24 prompts |
| Fresh | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49720625653/job/153168501197) | 1–2 | 15 | 1 | 86 | success | status |
| Qwen | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49722680552/job/153169783103) | 1–2 | 5 | 1 | 87 | success | setup |
| Qwen | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49722680552/job/153169853547) | 15–33 | 35 | 3 | 90 | success | 63 prompts |
| Qwen | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49722680552/job/153170897498) | 1–2 | 15 | 1 | 91 | success | status |
| Lens | [Parameters](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723321882/job/153171852062) | 1–2 | 5 | 1 | 92 | success | setup |
| Lens | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723321882/job/153171967533) | 3–15 | 60 | 3 | 95 | success | 47 pairs |
| Park lens | [Parameters](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723947905/job/153173919327) | 1–2 | 5 | 1 | 96 | success | setup |
| D15 | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49724068500/job/153174317500) | 1–2 | 5 | 1 | 97 | success | setup |
| D15 | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49724068500/job/153174378134) | 17–39 | 40 | 39 | 136 | failure | 1 row |
| D15 | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49724068500/job/153191801287) | 1–2 | 15 | 1 | 137 | success | status |
| D15 resume | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49729809219/job/153192974431) | 1–2 | 5 | 1 | 138 | success | setup |
| D15 resume | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49729809219/job/153193040695) | 24–40 | 40 | 24 | 162 | success | 1 row |
| D15 resume | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49729809219/job/153203969682) | 1–2 | 15 | 2 | 164 | success | status |
| D15 finish | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49735306985/job/153210872300) | 1–2 | 5 | 1 | 165 | success | setup |
| D15 finish | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49735306985/job/153210950609) | 23–40 | 40 | 9 | 174 | success | 10 rows |
| D15 finish | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49735306985/job/153215120457) | 1–2 | 15 | 1 | 175 | success | status |
| Clauses | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838/job/153218133239) | 1–2 | 5 | 1 | 176 | success | setup |
| Clauses | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838/job/153218211493) | 12–76 | 65 | 5 | 181 | failure | No observations |
| Clauses | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838/job/153220447031) | 1–2 | 15 | 2 | 183 | success | status |
| Clauses resume | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49739625808/job/153224968682) | 1–2 | 5 | 1 | 184 | success | setup |
| Clauses resume | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49739625808/job/153225062046) | 12–76 | 65 | 8 | 192 | success | 266 prompts |
| Clauses resume | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49739625808/job/153228652936) | 1–2 | 15 | 1 | 193 | success | status |
| Replies | [Setup](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49741038449/job/153229531243) | 1–2 | 5 | 1 | 194 | success | setup |
| Replies | [Measurement](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49741038449/job/153229590436) | 17–71 | 75 | 9 | 203 | success | 40 replies |
| Replies | [Collection](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49741038449/job/153233770047) | 1–2 | 15 | 1 | 204 | success | status |
| Label park | [Parameters](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49744180502/job/153239744888) | 1–2 | 5 | 1 | 205 | success | setup |

The exploratory study used **205 of 600 runner minutes**, leaving 395.

## What links the tables to the workers?

For every available measurement archive, I checked the SHA-256 from
GitHub against the downloaded ZIP file. For CPU jobs I compared every
worker row with the corresponding CSV row, including the run and commit.
For the readout I rebuilt the CSV from its compressed token streams.
The archives are temporary. The input and data file digests remain in
the report after the temporary files expire.

| Run | Archive ID | SHA-256 |
|---|---|---|
| [49710931486](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49710931486) | No worker archive | — |
| [49715738998](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49715738998) | No worker archive | — |
| [49719182774](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49719182774) | 16963276599 | `3daf616687f2c4c2e175b085d1a331e467c4f71abf4afa438352163b4d9db43b` |
| [49720625653](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49720625653) | 16964886383 | `abbbc8d6e1d6f32980f3136b7e0f944ebbdf0d64a3570cf5d797d67b53cf6f54` |
| [49722680552](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49722680552) | 16965246550 | `8232e92b07f234b00a9fc7fed8a031feaeee0d832208843029e9b992c7761270` |
| [49723321882](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49723321882) | 16964408169 | `35a79452cf93fed563e6d60fdcbd119dc2f2af398849c60f071fe88fafb8eb7d` |
| [49724068500](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49724068500) | 16966838048 | `25749ebee3b271759ecf8f8b8aaa18cc2ad0c2448075a3c8bc345dd6bb148a8a` |
| [49729809219](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49729809219) | 16968233417 | `c92d993083f852d6e851d747146a0c41f44629737523a4227b3e634425dbaf98` |
| [49735306985](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49735306985) | 16970701734 | `177643785dcaad784bf3dd57c9d2963d49253b6cbf11924a888afa0059b2b57c` |
| [49737534838](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49737534838) | 16971236552 | `db7f8e23f80ad5929e69023f320020e40731c67af676512c001fc2dadf18eb53` |
| [49739625808](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49739625808) | 16972805043 | `ca9220c4ba722d46a73d4ebc080bede31841cf85e8f1ff23704798476dd08955` |
| [49741038449](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49741038449) | 16972991207 | `811a73c997fe34fc80f0d90e5f6b3ad98100fb74d25a48034d30c25c0c736c82` |

## What did the code reuse?

I reused the wording-circuits request path, planner, worker, collector,
pinned loader, swap setup and 90-second reserve for uploading partial
results. The workflow now watches only the same request file on this
study's branch. The test still requires one exact branch and one exact path.
I changed its branch expectation together with the workflow and added a
check on the collector's push destination. The workflow uses two memory
allocation arenas to limit pressure during conversion.

I wrote the [study package](../../scripts/wording_circuits/emergency/)
to check source identity, reproduce the control draw, read the exact four
token probabilities and stop before new prompts unless reproduction passes.
The report command checks the frozen inputs, per-prompt arithmetic, job
times, model and commit records, and regenerates tables and a labeled figure
without loading a model. Offline tests also check filler alignment in context
and the signed share formula, including small changes and reversals.

The hosted lane supplied the Jacobian lens, a list of predicted tokens
for each intermediate layer. I added its branch-only output directory,
artifact upload, prompt reconstruction and checks for full layer coverage.
Its existing ceiling is eight returned tokens per position. An unlisted
word has neither an exact rank nor a known probability.

I implemented edge attribution patching with integrated gradients in
[attribution.py](../../scripts/wording_circuits/emergency/attribution.py).
This estimates a connection's effect by combining the sender's change
with the sensitivity at its receiver. The report describes the alignment,
integration and checks. I wrote and tested the utilities for copying a
frozen set and drawing within-layer comparisons. They never ran on the
study model because calibration failed. The intervention seed 16122026
was fixed but unused for model measurements. I did not create another
steering route.

For insertions I reused the rerun's character offsets and matching
function. I wrote the signed comparisons, the check of each input's token
sequence, a separate analysis without competing place words and the
fixed question and phrase-rule code. The instruction model uses the
engine's existing native loader. These exploratory results have no site
consumer. The publication manifest, public methods, technical pages and
their claims do not change.

## Which hosted operations ran?

I checked the queue, used `scripts/fire_trigger.py` for the dry run and
[readout request](https://github.com/michaeldgreenphd/patientwords-engine/commit/330a5e36bd83a14e1fa9a4eef3da7f594d5da235),
then verified the hosted results and resolved the journal entry.
I used the same script for the dry run and [parking request](https://github.com/michaeldgreenphd/patientwords-engine/commit/254ce614),
then resolved that entry too. I used `--ignore-settle` only after
GitHub confirmed completion. The script showed zero active readouts.
The lane used the base model, no steering and no generated explanations.
It committed no model output. The existing workflow now saves the
archive on this study branch and skips the measurement on parking.
Its trigger path is unchanged.

The automatic parking timestamp left the trigger without the study label.
I used the operator script again to keep the parked parameters with an
exploratory identifier. Its `is_park_params` check accepted them. A
transient Git index lock interrupted the first commit. Once it cleared,
`python scripts/fire_trigger.py publish --dry-run` and then
`python scripts/fire_trigger.py publish` published that same
[parked request](https://github.com/michaeldgreenphd/patientwords-engine/commit/25c41351c08662556d0df51f14a4ed09dbb3fb9d) once.
[Only the parameter check ran](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49744180502).
It used one minute and the readout worker was skipped. After I resolved
the entry, `python scripts/fire_trigger.py status` showed no active
readout or graph requests. I verified the job identifiers, timestamps,
outcomes and durations against all 14 GitHub push runs on this branch.
There were 37 timed jobs and two skipped readout jobs.

With the verified results archive saved as `lens.zip`, this local
conversion command checks each source prompt against the actual token
stream and compares the rebuilt table byte for byte.

```bash
python -m scripts.wording_circuits.emergency.lens --artifact lens.zip --sha256 35a79452cf93fed563e6d60fdcbd119dc2f2af398849c60f071fe88fafb8eb7d --commit 330a5e36bd83a14e1fa9a4eef3da7f594d5da235 --run 49723321882
```

## Which checks ran?

I used Python 3.12.14 in the engine environment. The paired site checkout
was clean at `9ae2db0b57236eaea830f2aac2fc43b131c1be06`.
The commands below run at the engine root. The extra Python path contains
Playwright. The browser exercises local pages only.

```bash
. .venv/bin/activate
export PW_SITE_ROOT=/tmp/wording-circuits-site
export MPLCONFIGDIR=/tmp/wc-matplotlib
export PIP_CACHE_DIR=/tmp/pwc-pip-cache
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -ra \
  tests/test_agents_md_budget.py tests/test_agents_secrets.py \
  tests/test_trigger_docs.py tests/test_target_reads_evidence.py \
  tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py
python -m ruff check .
git diff --check
git diff --cached --check
git diff --check ecf2eb82...HEAD
python -m pytest -q -ra tests/test_wording_circuits_emergency*.py
python -m pytest -q -ra tests/test_wording_circuits_*.py tests/test_workflow_created_guard.py tests/test_model_pins.py
python -m pytest -q -ra tests/test_jlens_readout.py tests/test_jlens_steer_flush.py tests/test_fire_trigger.py tests/test_scenario_gen.py tests/test_patient_lexicon.py tests/test_translate_and_keywords.py tests/test_graph_client.py tests/test_targets_and_batch.py tests/test_target_exact_read.py tests/test_target_keep_node_metrics.py
python -m scripts.wording_circuits.report --check
python -m scripts.wording_circuits.emergency.sources --check
python -m scripts.wording_circuits.emergency.report
python -m scripts.wording_circuits.emergency.report --check
PYTHONPATH=/tmp/ew-lint /tmp/ew-lint/bin/actionlint .github/workflows/wording_circuits.yml .github/workflows/jlens_readout.yml
export PYTHONPATH="/tmp/wc-rerun-browser${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site /tmp/ew-no-site --extra docs/exploratory/emergency_wording_plan_20261216.md,docs/exploratory/emergency_wording_20261216.md,docs/exploratory/emergency_wording_handoff_20261216.md,data/exploratory/emergency_wording/
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901 --browser /usr/bin/chromium
export CHROMIUM=/usr/bin/chromium
export TMPDIR="$(mktemp -d /var/tmp/ew-study-XXXXXXXX)"
python -m pytest -q -ra
```


The quick path passed 125 tests. All 45 study tests passed. The wider
wording, workflow and model revision checks passed 209 and skipped the
three guard cases for workflows without push triggers. Another 508 tests
of the existing lanes, trigger script, text handling and graph code
passed. These sets overlap. Ruff, both workflow checks with actionlint
1.7.12, the whitespace checks, source verification and both offline
reports passed. I also checked the CSV digests independently and rendered
the report through the last row of its decision table. The main text
fit on two US letter pages with 11-point body text and 0.75-inch margins.

The paired tests passed all 70 checks. The site contract reported zero
errors and zero warnings. The six notices of stale vendor records were
identical to the ones on the first request at `b6b9bfaf`. The existing
claims all checked against their sources. The scan for 183 protected
phrases found no violations in 1,506 files. A separate scan of the 33
study data and document files found none. All 23 existing pages passed
in local Chromium. I did not regenerate or publish any site data.

I changed one line of report text and its generator while the first
local suite was running. That process had already imported the previous
generator. Its comparison of the report bytes failed, with 8,616 other
tests passing and 32 skipped. The traceback still placed the file check
on line 322, where the edited source now renders the text. I left the
comparison intact. The report command and this test passed in a fresh
process.

```bash
python -m pytest -q -ra tests/test_wording_circuits_emergency_analysis.py::test_csv_derived_report_and_figure_are_current
```

I then repeated the full suite with the changed files held fixed.
It passed 8,617 tests and skipped 32 in 1,159.89 seconds. Optional
packages were absent for 22, three depended on earlier site data,
one expected an absent workflow, three were outside a study's scope
and three checked workflows without push triggers. No study test
skipped. Only this handoff changed after that run.

On the [parked commit](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/49744187664)
at `25c41351`, GitHub tested both forms against the base `ecf2eb82`.
The standalone suite passed 8,455 and skipped 194. The paired suite
passed 8,617 and skipped 32 against the site revision above. Both jobs
passed, including the synthetic browser test in the paired job.

The [draft's checks](https://github.com/michaeldgreenphd/patientwords-engine/pull/213/checks)
show the standalone and paired GitHub results for the latest commit.
These test the software. They do not assess the medical content.
