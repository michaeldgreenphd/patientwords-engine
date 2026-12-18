# Twelve ways to test a wording change (exploratory handoff)

[Draft #214](https://github.com/michaeldgreenphd/patientwords-engine/pull/214) targets `astra/emergency-wording-flip` at `c5d915c1b5ac1fc12eb809b4b045514218b3015a`. Its head is `astra/cs221m-lessons`. I fetched `main` on December 18, 2026 UTC. At `5995fd183fddfa0d48d4079f02dc61265e0cf599`, main has **16 commits absent from this stack**. The common ancestor is `bf0a116a`. I did not integrate main, modify the parent or merge this draft.

Start with the [synthesis](README.md) and [Lesson 9](lesson_09_counterfactuals.md). The [course map](COURSE_MAP.md) links the material behind all ten lectures and both extras. The [inventory](INVENTORY.md) pairs earlier claims with checks that failed or never ran. [Progress](PROGRESS.md) records the order of plans, requests and reports. The [ranked proposals](PROPOSED_RUNS.md) start with reading the pairs and the full replies without seeing the outcomes. Only the owner decides whether to run them.

## What changed in the answers?

These are invented, model-written prompts. No clinician checked that the facts and urgency carried over. The earlier search selected examples on which the model’s answer changed, and controls on which it stayed in the same group. The held-out situations share those selection rules. These comparisons cannot establish the quality of advice, patient harm or performance in clinical use.

- **The starting observation.** In the earlier test of fresh everyday descriptions, the leading word left the emergency group in a majority of versions on 7/8 base Gemma situations and 1/8 Qwen situations. Neither model did so on the eight controls. The group covers three particular starts. An answer can convey urgency in other words. [Lessons 1](lesson_01_introduction.md) and [2](lesson_02_language_models.md) trace the difference between a probability, a leading word and an answer.
- **A change people could request.** All 96 replies from the instruction model ended naturally. Requesting a clinical restatement reduced matches to the original phrase rule from 9 to 6 of 24 everyday case versions and from 13 to 10 of 16 control prompts. Only two of eight situations gained on balance. A later text search found wording about immediate attention in all nine replies that lost matches across both wordings. [Lesson 3](lesson_03_behavior.md) reports both observations separately. Neither is a clinical rating.
- **Reading a state.** The wording classifier cleared its comparisons at 20/26 layers. The answer classifier cleared them only at layer 0. A rule based on the selection process got 22/24 answers right, compared with the last layer’s 20/24. [Lesson 4](lesson_04_probes.md) explains why recovering a label does not show how the model uses it.
- **Copying a state.** In [Lesson 7](lesson_07_mediation.md), copies in both directions passed the two recovery counts at layers 19–25. The forward copy at the layer chosen on training situations, 17, brought the group into the lead on 10/12 held-out versions. In [Lesson 8](lesson_08_abstraction.md), only layer 25 met all the thresholds for the proposed urgency rule. By then a copy can transfer the finished answer. No earlier layer supported the full explanation.
- **Adding an average change.** In [Lesson 6](lesson_06_steering.md), the planned strength closed half the gap on 6/12 test versions. It needed 9. The stronger setting reached 12/12, a secondary result. At the planned strength, 4/8 everyday control leaders changed within the group. All 32 zero-strength checks reproduced the full distribution exactly within the worker. Across workers even the winning word differed on S4 N2.
- **Rebuilding the state.** In [Lesson 12](lesson_12_autoencoders.md), the public Gemma Scope dictionary kept 48/48 leaders. Its squared error was 2.216 times the error of a single mean state. This missed the fit requirement overall, on cases and on controls. I did not name, rank or change an entry.
- **Other lessons.** [Lesson 5](lesson_05_causes.md) distinguishes the effects of blocking attention to a barrier and a filler. [Lesson 10](lesson_10_automation.md) shows why the earlier automatic search had to stop. [Lesson 11](lesson_11_pragmatics.md) offers five possible readings by hand. No experiment established a speaker’s intention or an internal judgment of urgency.

I reached all five planned lines of measurement, including the public dictionary check. I reused the Qwen measurements. I did not run another Qwen comparison, train a new dictionary, repeat the failed component search, request new hosted lens or graph results or run a paid lane. The earlier study also supplies the estimates of words at each layer. The [decision record](DECISIONS.md) separates these sources and the limits of each test.

## Choices made for the owner

The [decision record](DECISIONS.md) contains the thresholds, estimates, order of work and reasons for each stop. I kept the plans and later observations separate.

- I used the requested stack. I pulled only the lessons branch with rebase, never incorporated main and kept the review request for the end. I used the earlier jobs only as historical evidence. I counted every new setup, worker and collector, with no charge for pull request checks.
- I used the public course materials as readings. The [course map](COURSE_MAP.md) covers the pages, eleven notebooks and eight posted slide decks. I did not run or copy their code. I used the prior hosted lens and ranking results without dispatching a hosted lane. No local model output enters the study.
- I kept the eight case situations with all three new everyday versions, the eight controls with their original everyday versions, and D15, D16, B2 and I20. Other examples from the inventory only describe earlier comparisons. I drew the split by sentence with seed 20261217, keeping versions together. Cases S1, S6, S7 and S8 train. S2, S3, S4 and S5 test. Both control wordings stay together too. The calibration terms share one frame split. I used S2 N1 repeatedly because its two Gemma lengths match.
- I treated the term check as a check on a prediction difference. It cannot certify comprehension or clinical meaning. I used layer 0 inside the established region for ordinary copying, the probe and the direction check. I used layer 6 for the public dictionary. I kept I20 even though its earlier distribution changed. I did not look for a replacement control. I kept the original denominators when a small gap ruled out a ratio.
- I allowed up to 7,168 new tokens and kept the same scoring rule, including matches within a restatement. I used the instruction model’s chat format and greedy batches of four. The follow-up search of lost matches and the comparison of old reply prefixes are descriptive. Neither changed the scores. I reused a clinical reply across its three comparisons but counted it only once in the instruction test.
- I used unscaled distances to class averages for each probe. I compared with length, shuffled labels, a balanced arbitrary label fixed within situation, and a rule using selection. I reported runs of layers and the final layer. After seeing the term results I counted perfect and reversed shuffles as well as the planned medians. I kept the observed tie on S4 N2 and scored the lowest token identifier.
- I tested the proposed urgency rule in both directions. I also compared it with copying the actual donor answer, in addition to the two planned rivals. I kept the last block separate. I reused an unchanged prefix only after all nine direct checks agreed exactly at layers 0, 12 and 25. [The worker record](../../../data/exploratory/cs221m/status/50170861134-cs-exchange.json) stores the individual checks. Each of the 1,664 exchanges records three donor results.
- I selected layer 17 from training comparisons only. I used one equal-length random direction, a separate zero-strength run and the fixed full strength as primary. When two workers disagreed I used comparisons within one worker. The common comparison of fixes uses the 12 held-out everyday versions and eight everyday controls. It cannot replace the 24-version reply test. I counted either an exit or a fall of at least 0.05 once per input for word predictions. For replies I counted lost matches.
- I limited the dictionary to one public, unmodified release for the base model. I required it to carry the known effect before measuring fit and required the fit before considering any entry. I ranked the [next tests](PROPOSED_RUNS.md) by what could change the interpretation of the whole series, starting with human review. None of those proposals ran.

## What the files corrected

I found no reversal of the earlier headline counts. These distinctions changed how I used them. [The inventory](INVENTORY.md) lists the missing or failed checks alongside the earlier claims.

- I20 passed the original screen and had an original layer grid. Only the paired rerun lacked I20 measurements.
- The original D15 test failed on its unrelated control. The later term result passed with a different comparison.
- B1 lacked layers 0–13. Layer 14 had two rows. Layers 15–25 were complete.
- The emergency component locator failed its check. The earlier study never tested whether the selected components could recover the emergency behavior.
- The controls had no group exit. C4 did change leader within the group under a tie.
- The lens paired 47 everyday versions with repeated references. There were 63 distinct case and arm combinations, including 16 control prompts.
- The earlier phrase rule left 16 unclear. All 40 replies hit their cap. The grader recorded no explicit negative.
- The precision report gives 0.0311. I used the owner’s rounded 0.032 as a reference for the size of a change. I kept the separate ordinary-clause comparison beside every lesson. Neither value is an error bound on these outcomes.

During this work I clarified one progress entry. Four situations lost matches on balance. Five individual everyday versions lost a match. The reply table and its rule did not change.

## What ran and what it cost

I used **213 of 600 runner minutes**, leaving 387 unused. Ten requests returned ten worker archives. All 30 jobs succeeded. There were no missing statuses, failed jobs or retries to treat as unknown. I charged each job separately, rounding up to whole minutes, including all setup and collection jobs. Pull request checks and work on older branches are outside this budget. The [request](../../../data/exploratory/wording_circuits/run_request.json) is parked with no case IDs. Its `minutes_before` value precedes the last 13 minutes. The [ledger](../../../data/exploratory/cs221m/jobs.csv) includes them.

`plan` checks the request. `worker` runs a model on the hosted CPU. `collect` records outputs and status. Estimates, limits, usage and cumulative totals are in minutes. The [audit command](../../../scripts/wording_circuits/lessons/audit.py) prints this table from the ledger.

| Stage | Run | Job | Role | Estimate | Limit | Used | Total | Result |
|---|---|---|---|---:|---:|---:|---:|---|
| `it_check` | [50150445470](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470) | [154646423802](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470/job/154646423802) | plan | 1–2 | 5 | 1 | 1 | success, setup |
| `it_check` | [50150445470](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470) | [154646529549](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470/job/154646529549) | worker | 6–30 | 40 | 3 | 4 | success, 24 rows |
| `it_check` | [50150445470](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470) | [154648551301](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50150445470/job/154648551301) | collect | 1–2 | 15 | 1 | 5 | success, status |
| `restate` | [50151424454](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454) | [154649831091](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454/job/154649831091) | plan | 1–2 | 5 | 1 | 6 | success, setup |
| `restate` | [50151424454](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454) | [154649934903](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454/job/154649934903) | worker | 34–69 | 110 | 55 | 61 | success, 96 rows |
| `restate` | [50151424454](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454) | [154686864864](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50151424454/job/154686864864) | collect | 1–2 | 15 | 1 | 62 | success, status |
| `base_check` | [50163280413](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413) | [154691665720](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413/job/154691665720) | plan | 1–2 | 5 | 1 | 63 | success, setup |
| `base_check` | [50163280413](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413) | [154691792356](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413/job/154691792356) | worker | 8–43 | 55 | 17 | 80 | success, 24 rows |
| `base_check` | [50163280413](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413) | [154702789939](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50163280413/job/154702789939) | collect | 1–2 | 15 | 2 | 82 | success, status |
| `probe_check` | [50166761437](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437) | [154703906973](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437/job/154703906973) | plan | 1–2 | 5 | 1 | 83 | success, setup |
| `probe_check` | [50166761437](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437) | [154703984275](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437/job/154703984275) | worker | 5–22 | 35 | 8 | 91 | success, 24 rows |
| `probe_check` | [50166761437](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437) | [154708670898](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50166761437/job/154708670898) | collect | 1–2 | 15 | 1 | 92 | success, status |
| `probe` | [50168705218](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218) | [154710682270](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218/job/154710682270) | plan | 1–2 | 5 | 1 | 93 | success, setup |
| `probe` | [50168705218](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218) | [154710835272](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218/job/154710835272) | worker | 5–22 | 35 | 8 | 101 | success, 624 rows |
| `probe` | [50168705218](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218) | [154715828497](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50168705218/job/154715828497) | collect | 1–2 | 15 | 2 | 103 | success, status |
| `exchange` | [50170861134](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134) | [154718200659](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134/job/154718200659) | plan | 1–2 | 5 | 1 | 104 | success, setup |
| `exchange` | [50170861134](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134) | [154718346054](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134/job/154718346054) | worker | 15–65 | 150 | 14 | 118 | success, 1664 rows |
| `exchange` | [50170861134](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134) | [154726642771](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50170861134/job/154726642771) | collect | 1–2 | 15 | 1 | 119 | success, status |
| `steer_check` | [50173554827](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827) | [154727654164](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827/job/154727654164) | plan | 1–2 | 5 | 1 | 120 | success, setup |
| `steer_check` | [50173554827](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827) | [154727962512](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827/job/154727962512) | worker | 6–25 | 40 | 12 | 132 | success, 12 rows |
| `steer_check` | [50173554827](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827) | [154734840918](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50173554827/job/154734840918) | collect | 1–2 | 15 | 2 | 134 | success, status |
| `steer` | [50175952703](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703) | [154736001638](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703/job/154736001638) | plan | 1–2 | 5 | 1 | 135 | success, setup |
| `steer` | [50175952703](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703) | [154736118523](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703/job/154736118523) | worker | 12–85 | 100 | 22 | 157 | success, 96 rows |
| `steer` | [50175952703](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703) | [154748789352](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50175952703/job/154748789352) | collect | 1–2 | 15 | 2 | 159 | success, status |
| `scope_check` | [50180353161](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161) | [154751302175](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161/job/154751302175) | plan | 1–2 | 5 | 1 | 160 | success, setup |
| `scope_check` | [50180353161](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161) | [154751628930](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161/job/154751628930) | worker | 10–50 | 65 | 38 | 198 | success, 24 rows |
| `scope_check` | [50180353161](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161) | [154772490106](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50180353161/job/154772490106) | collect | 1–2 | 15 | 2 | 200 | success, status |
| `scope_fit` | [50186770370](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370) | [154773440748](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370/job/154773440748) | plan | 1–2 | 5 | 1 | 201 | success, setup |
| `scope_fit` | [50186770370](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370) | [154773715153](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370/job/154773715153) | worker | 8–35 | 50 | 10 | 211 | success, 48 rows |
| `scope_fit` | [50186770370](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370) | [154778686438](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50186770370/job/154778686438) | collect | 1–2 | 15 | 2 | 213 | success, status |

### How to check the evidence

Each stage above has a CSV named for the stage in [the data directory](../../../data/exploratory/cs221m). For each run, [status](../../../data/exploratory/cs221m/status) holds the original request, worker record and archive identifier with its SHA-256 digest. Download the original Actions archives while available. Keep each zip intact as `cs221m-<artifact id>.zip`. Give the containing directory to `audit --archives`. This checks the hash before reading any record, then checks the worker status, revision and every field in order, including the full reply text. The offline check by itself cannot verify the remote bytes.

All **2,636 measurement rows** matched their ten downloaded archives. The [roster](../../../data/exploratory/cs221m/roster.csv) comes from the [frozen input](../../../data/exploratory/cs221m/cases.json). [References](../../../data/exploratory/cs221m/references.csv) indexes thresholds and earlier documents. These are inputs. The 30 rows of runner accounting use GitHub job metadata, separate from measurements. Each lesson identifies the source columns for its numbers. [Examples](../../../data/exploratory/cs221m/examples.json) stores the text and substitution fields.

The new [lesson package](../../../scripts/wording_circuits/lessons) adds study-specific stages to the existing planner, worker and collector. It reuses the two pinned Gemma loaders, token positions, phrase rule and report checks. All new model values came from bfloat16 on hosted `ubuntu-latest` runners. The workflow retains the 12 GB swap file, two allocation arenas, memory thresholds of 11 and 13 GB, a 90-second upload reserve and per-row saves. Its push filter requires this head branch and the existing request path. No published data format or site input changed.

## Verification

I tested `c744e63f` with Python 3.12.14 and the unchanged site at `9ae2db0b57236eaea830f2aac2fc43b131c1be06`. Counts below overlap. A skipped test did not run.

| Check | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Quick path in verify.md | 125 | 0 | 0 |
| Branch creation guards, allowed secret names and document paths | 90 | 0 | 3 |
| New offline lesson tests | 49 | 0 | 0 |
| Wording tests, branch guards and model pins | 258 | 0 | 3 |
| Paired site unit tests | 70 | 0 | 0 |
| Chromium page checks | 23 | 0 | 0 |
| Full local suite | 8,666 | 0 | 32 |

The three skipped workflow checks concern `exploratory_baseline_preflight.yml`, `pr_checks.yml` and `scheduled_backfill.yml`. None has a push trigger. The full run included these three skips. It also skipped 14 optional ICA lens tests without `icalens`, 2 missing `inspect_petri`, 2 missing `inspect_ai`, 4 missing `pyarrow`, 2 transition tests for a superseded site payload, 1 changed bundle input, 1 absent staged workflow and 3 comparisons outside the barrier study’s scoring rule. No new lesson test or browser test was skipped.

Ruff, Actionlint, the staged and unstaged whitespace checks, the full branch whitespace check, all three report checks, the frozen roster, the offline ledger and the separate archive audit passed. I also checked relative links, anchors and Markdown table widths. I checked that every changed file has an exploratory label and that the only change to an existing test was its branch expectation.

The paired site contract reported **0 errors and 0 warnings**. It printed six stale advice records for earlier vendor runs, a note about 1,768 rows without a published scenario, and the existing D3 exception for one send record. Each lane checked its own entries. All claim checks passed. The paired scan found no unauthorized matches for 183 sealed phrases across 1,525 files. Five site files contained only previously allowed matches. A separate scan of all 64 files in the new lesson and data directories was clean.

I verified SHA-256 for **97 protected files** against the intake list and again against the parent commit. The intake list’s own digest was `0ca45fa819b7d6a78cfa60e6ff2280e80d3168ba143cd2c11b8d7f63dd869959`. I excluded only the mutable request from the prior study directories. The frozen [lesson cases](../../../data/exploratory/cs221m/cases.json) have digest `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`. I checked the parent of each request commit. Each already held the plan, the frozen cases and any required earlier measurement. The request commits changed only the request file.

The first map was `9d30840b` and the freeze was `2588a83c`. Plan A was `aec87aff`, B and C were `0f856ce4`, and D and E were `cca0d05a`. The worker records identify the exact revision for every measurement.

### GitHub checks on the completed series

[Run 50189995841](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50189995841) passed both jobs on `c744e63f`. GitHub tested the temporary merge `f751c6d9` with the base and site revisions above. The paired job matched the local suite at 8,666 passed, 0 failed and 32 skipped. All four site gates passed. A separate synthetic export and browser test passed, with 21 checks recorded. Its smaller offline test selection had 399 passes and 4 skips. Two skips concerned the old payload, one required a published revision and one required a Git checkout.

The standalone job passed 8,504 tests and skipped 194. It had no sibling site or Playwright. That accounts for 158 site checks and 6 browser checks. The other 30 were the same as in the paired job apart from the two site transition checks. Neither job reported a failure. [The existing workflow](../../../.github/workflows/pr_checks.yml) records the commands. These counts describe that run. GitHub checks the handoff commit again.

### Failures corrected during development

The first whole-suite run started at `8421639b`. It ended with 8,655 passes, 1 failure and 32 skips. The process had loaded the old report code. By the time it read the examples, Lesson 7 used the newly added `mediation` builder. The old lookup failed with `KeyError`. Running `python -m pytest -q -ra tests/test_wording_circuits_lessons_inputs.py::test_every_lesson_and_its_numbers_rebuild_offline` in a fresh process at `6005c110` passed. I then held the checkout still through the full run at `cd2ec460`. It passed 8,660 tests with 32 skips. The [two hosted checks](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50177045257) also passed there.

While writing the new tests I corrected a fixture key and a case-sensitive comparison. I renamed a summary field that collided with an existing context key. In a later focused run, 41 tests passed and one failed because the reply chart assumed its illustration appeared even in a tiny test table. I made the illustration conditional on the input and added a regression test for the partial table. These fixes did not change any observation or decision rule.

The first course-wide template check passed one test and failed one. It mistook numbers in links such as [Lesson 7](lesson_07_mediation.md) for raw measurements. The check now exempts those lesson links, case IDs and model names. Both initial course checks then passed.

### Commands

I used the existing Python environment in the engine checkout. The browser checks used local Chromium. The site was a separate read-only input. The commands below include the local paths actually used. The temporary folder for the full run was unique to that run. The final Python block repeats the protected file comparison without needing the local intake file.

```bash
set -euo pipefail
. .venv/bin/activate
export PW_SITE_ROOT=/tmp/wording-circuits-site
export MPLCONFIGDIR=/tmp/wc-matplotlib
export PIP_CACHE_DIR=/tmp/pwc-pip-cache
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="/tmp/wc-rerun-browser${PYTHONPATH:+:$PYTHONPATH}"
export CHROMIUM=/usr/bin/chromium
python --version
python -m pytest -q -ra \
  tests/test_agents_md_budget.py tests/test_agents_secrets.py \
  tests/test_trigger_docs.py tests/test_target_reads_evidence.py \
  tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py
python -m ruff check .
git diff --check
git diff --cached --check
python -m pytest -q -ra tests/test_workflow_created_guard.py tests/test_agents_secrets.py tests/test_doc_paths.py
python -m pytest -q -ra tests/test_wording_circuits_lessons_*.py
python -m pytest -q -ra tests/test_wording_circuits_*.py tests/test_workflow_created_guard.py tests/test_model_pins.py
PYTHONPATH=/tmp/ew-lint /tmp/ew-lint/bin/actionlint .github/workflows/wording_circuits.yml
python -m scripts.wording_circuits.lessons.freeze
python -m scripts.wording_circuits.lessons.report
python -m scripts.wording_circuits.lessons.report --check
python -m scripts.wording_circuits.lessons.audit
python -m scripts.wording_circuits.lessons.audit --jobs
python -m scripts.wording_circuits.lessons.audit --archives /tmp/cs221m-pw/downloaded
python -m scripts.wording_circuits.report --check
python -m scripts.wording_circuits.emergency.report --check
python scripts/seal_check.py --site docs/exploratory/cs221m --extra data/exploratory/cs221m
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901 --browser /usr/bin/chromium
export TMPDIR="$(mktemp -d /var/tmp/cs221m-study-XXXXXXXX)"
python -m pytest -q -ra > /tmp/cs221m-study-full.log 2>&1
git fetch origin main
git rev-list --left-right --count origin/main...HEAD
git diff --check c5d915c1b5ac1fc12eb809b4b045514218b3015a...HEAD
sha256sum --quiet -c /tmp/cs221m-pw/prior.sha256
sha256sum /tmp/cs221m-pw/prior.sha256
python - <<'PY'
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
base = "c5d915c1b5ac1fc12eb809b4b045514218b3015a"
files = check_output(["git", "ls-tree", "--name-only", "-r", base]).decode().splitlines()
roots = ("docs/exploratory/wording_circuits_", "docs/exploratory/emergency_wording_",
         "data/exploratory/wording_circuits/", "data/exploratory/emergency_wording/")
protected = [p for p in files if p.startswith(roots) and p != "data/exploratory/wording_circuits/run_request.json"]
assert len(protected) == 97
for p in protected:
    expected = sha256(check_output(["git", "show", base + ":" + p])).digest()
    assert expected == sha256(Path(p).read_bytes()).digest(), p
print(len(protected), "protected files match")
PY
```

## The three statements I trust least

1. **The pairs differ only in wording.** The new everyday text is usually longer. Several descriptions also change the evidence for a diagnosis, certainty or severity. Neither the author nor the structural validator can replace a blinded clinical review.
2. **Losing the first word or a phrase match means someone would receive worse advice.** The two measures use different tasks and checkpoints. Even the nine replies that lost matches still contained language about immediate attention. We did not measure whether their advice was right.
3. **The copied or added state is an internal urgency judgment that could be corrected safely.** A rule that ignores both prompts matched all 24 test exchanges at layer 17. The strongest addition also increased probabilities on controls. We lack an independent reading of urgency and a test on cases where recommending emergency care could be unnecessary.
