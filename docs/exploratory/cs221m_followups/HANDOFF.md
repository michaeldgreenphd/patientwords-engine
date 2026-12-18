# Three exploratory checks of the wording result

We used the [frozen prompts](../../../data/exploratory/cs221m/cases.json) and base Gemma 2 2B in bfloat16 on hosted CPU workers. The score adds the next-token probabilities of the first pieces of ER, emergency and hospital. The gap is the clinical score minus the everyday score. The 12 pairs share 4 clinical references. These invented, model-written prompts had no clinician review. The results cannot judge advice quality, harm or clinical use.

## What ran

- [Test 1](test_1.md) **missed**. The full fit passed both comparisons on 12/12 versions, but only 2/4 refits passed the whole rule, short of 3/4. All 5/5 fits beat all 20/20 random directions on 12/12 versions by a quarter of the gap or more. Dropping S6 left 8/12 recovering half. Dropping S7 caused losses of at least five percentage points on 2/16 controls, C4 and C7 in clinical wording. The leading token stayed in the group whenever it started there on the 16 controls and 4 references. The full fit raised probability by 31.8 points on 12 everyday versions and 10.2 points on 8 everyday controls, a difference of 21.6 points. We had already seen these versions at strength 1.5, so this cannot confirm the effect.
- [Test 2](test_2.md) **missed**. Setting the wording component to its training midpoint reduced the mean gap from 45.5 to 35.4 percentage points. The clinical probability fell 4.5 points across 4 references and the everyday probability rose 5.7 points across 12 versions. Those account for 44% and 56% of the decrease, respectively. Values round independently. The gap halved on 0/12 pairs. Only 3/12 beat both comparisons by a quarter of the gap, whether we required 20/20 or 19/20 random wins. Each rule needed 9/12. The clinical wording of C1 accounted for both warnings, 1/16 exits and 1/16 losses. Its probability fell 8.4 points. This leaves open other ways the model might use wording.
- [Test 3](test_3.md) **missed at step B**. Copying after layer 20 passed both step A comparisons on 12/12 pairs. When both sides were rebuilt, 3/12 retained half the state difference and 8/12 kept the probability gap within a quarter of the original. Both needed 9/12. The median retained share was 47.2% across 12 pairs. Using the earlier definition, the fraction explained here was −0.304 across 48 prompts and did not decide the test. **Step C did not run.** No entry was ranked, named or changed.

### Checks on every worker

Before each test I repeated the layer 0 term check. Here the gap measures how far apart the two next-token distributions are. D15 closed at least half its original gap on 6/6 frames and beat its random comparison by at least a quarter on 6/6, above the required 5/6 on each count. I20 closed half on 0/6 in every run. It beat random by a quarter on 2/6, 2/6 and 1/6 in Tests 1, 2 and 3 respectively, and on 1/6 in the discarded attempt. All 12/12 zero changes in each term check were exact.

Every accepted target reproduced the full original probability distribution under zero change. We omitted 0/12 ratios in each test and had 0/12 undefined state differences. I did not repeat any scientific miss or try another strength, layer, seed range or dictionary.

### Why there were two midpoint requests

The first midpoint worker stopped before accepting any S5 N3 readings. Its zero change altered a probability by 0.0002843572. No cause was established. I verified all 357 partial rows and excluded the entire attempt. The [retry plan](retry_2.md) kept the original rules, repeated the term check and ran all 32 study prompts on a fresh worker. The new calculation can discard an inexact batch and replay the full sequence individually from the intervention layer. Every accepted prediction still needs exact agreement on the unchanged pass. The fresh midpoint worker used no fallback. Its public metadata lookup supplied the file hash for [plan 3](plan_3.md) before the dictionary request.

On the dictionary worker, S5 N3 showed the same discrepancy in both steps. The worker discarded both batches, repeated all predictions in those batches individually and verified both unchanged outputs exactly. All three additional checks of changed outputs also matched full individual runs. No reading from a rejected batch entered a result.

## Choices I made

- I used the requested stacked draft against `astra/cs221m-lessons` at `ed43b86a`. This is the owner's explicit base for this task. It differs from the usual main base in the agent reference. No direct rule in `AGENTS.md` required changing the experiment. I used the existing branch-specific wording workflow. The 11 trigger-file lanes, including the graph and lens lanes, stayed untouched.
- I retained the layer 0 Plan D check with seed 20261217. The lower token number wins ties. The 20 new random directions use independent CPU normal draws seeded 20261218 through 20261237. Test 1 scales the same orientations separately for each fit. For Tests 1 and 3 I required an original gap of at least 0.05 in magnitude for a recovery ratio. Test 2 required a positive gap of at least 0.05. Two thresholds may pass on different sets of nine. I counted leader changes by token identifier, including changes inside the group.
- Each request used one fresh worker, including baselines and controls. At the last position I reused only the attention keys and values before that position. A batch row is an independent change. I checked all original probabilities after a zero change and cross-checked changed predictions with full single-prompt interventions. I counted control losses across both wordings. I compared everyday means separately. I kept the original denominators even when a ratio was unavailable.
- For Test 2 I used Lesson 4’s arbitrary labels on the four permitted training cases only. S6 and S8 were positive, S1 and S7 negative. Each direction used its own midpoint of training clinical and everyday projections. I used the signed decrease in the gap, including overshoots. I also show absolute shrinkage. I took “more than 19” literally as 20/20 and show 19/20 separately. Neither extra description changes the rule.
- I paired each Test 3 recipient with the next situation’s matching version, wrapping S5 to S2. All three donors were rebuilt. For step B I treated “within 0.25” as a quarter of the original gap magnitude. I compared the rebuilt states after rounding them to the model precision. An undefined share cannot count as a success. For step C I specified signed means, lower index first on ties, and agreement with the nonzero training sign.

## What the earlier records show

The [earlier copies](../../../data/exploratory/cs221m/exchange.csv) confirm that layer 20 was first to recover 12/12 in both directions. The forward copy first passed the 9/12 rule at layer 17. The reverse first passed at layer 19, recovering half on exactly 9/12. At layer 6 neither direction recovered half on any of 12 versions. The inference that the earlier site could not hold wording information goes beyond the evidence. A copy tests whether replacing a state changes the output. It cannot establish when information first appears. The earlier fraction explained does compare error with spread around the mean of 48 prompts. A small spread can make that score poor even if an individual difference survives.

## Runner minutes and evidence

| Request | Plan → request | Hosted run | Reserved | Plan + worker + collect | Used so far | Rows checked |
|---|---|---|---:|---:|---:|---:|
| Stability | [19e1fe68](https://github.com/michaeldgreenphd/patientwords-engine/commit/19e1fe68cec71e9cb00773ffd5933c10bd84ba4c) → [5d25a5f0](https://github.com/michaeldgreenphd/patientwords-engine/commit/5d25a5f0d3b445c8f53251ec81de44c21e83272d) | [50203587012](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50203587012) | 105 | 1 + 12 + 2 = 15 | 15/250 | [3,404](../../../data/exploratory/cs221m_followups/status/50203587012-archive.json) |
| Midpoint, discarded | [ffc9ea03](https://github.com/michaeldgreenphd/patientwords-engine/commit/ffc9ea032a85ba89df3ed427661b511b9b8b53ae) → [81fad1c1](https://github.com/michaeldgreenphd/patientwords-engine/commit/81fad1c121924b4ebd554e576cb7e8e77435e4ca) | [50205594120](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50205594120) | 85 | 1 + 28 + 1 = 30 | 45/250 | [357](../../../data/exploratory/cs221m_followups/status/50205594120-archive.json) |
| Midpoint, fresh | [c974735d](https://github.com/michaeldgreenphd/patientwords-engine/commit/c974735d69ea8e34cbd4c0c872be7140838e1f00) → [fc8c60ca](https://github.com/michaeldgreenphd/patientwords-engine/commit/fc8c60ca67c1441ac940ac3261c2b90a06decd5e) | [50210189727](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50210189727) | 85 | 1 + 13 + 2 = 16 | 61/250 | [748](../../../data/exploratory/cs221m_followups/status/50210189727-archive.json) |
| Dictionary | [635c3868](https://github.com/michaeldgreenphd/patientwords-engine/commit/635c3868bfa6abcb919419855da27ce92c302ca6) → [d40da855](https://github.com/michaeldgreenphd/patientwords-engine/commit/d40da85505eba8617bb190e24ce1b4ca42766bb3) | [50212609535](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50212609535) | 95 | 1 + 36 + 1 = 38 | 99/250 | [112](../../../data/exploratory/cs221m_followups/status/50212609535-archive.json) |

I reserved 5 minutes for planning and 15 for collection on each request. I allowed 85 minutes for steering, 65 per midpoint worker and 75 for the dictionary. I rounded each elapsed job up separately. We used **99/250 new runner minutes** including the failed attempt, leaving 151. The earlier lessons used their own 213/600. The request is parked. Its balance field refers to the start of the last request.

All 4,621 measurement rows matched their original downloads across 4 archives. Only 4,264 rows from the three complete requests count here, including 36 term checks. I independently recounted the decisions from the raw archives without the scoring package.

## How to verify the measurements

The [job ledger](../../../data/exploratory/cs221m_followups/jobs.csv) records the plan, worker and collection timestamps. Each row count in the table links to its GitHub artifact identifier and SHA-256 digest. Save each original ZIP from the run links as `cs221m-<artifact id>.zip` under one directory. GitHub keeps them for seven days. The audit checks the download hash and exact worker status, then compares every saved cell in order without rounding. The command without `--archives` checks local records only.

```bash
python -m scripts.wording_circuits.followups.audit --archives /tmp/followups-pw/archives
python -m scripts.wording_circuits.followups.report --check
```

The first 12 rows of each measurement CSV contain the term checks in `detail`. Each `base` row gives the unmodified probabilities after the zero-change check. A colon in a Test 1 variant separates the fit from a random seed. Numerical Test 2 variants are seeds. The four probabilities in `starts` follow the frozen order. Only the first three enter the score. The worker status files give the exact agreement checks. For the first two tests they also give the random seeds and direction lengths. The result JSON files contain the derived pair scores, including all 10 pairwise fit cosines for Test 1.

## Verification

The engine checks used Python 3.12.14 and the companion checkout at `9ae2db0b57236eaea830f2aac2fc43b131c1be06`. The site's committed scenario payload had SHA-256 `b75735997140e1947f3af476c770e6d071d06c30521d0dd0aa4b1d773a2a918d`. No site page, exporter or registered claim consumes these follow-ups. I checked the methods and technical pages and left site content, manifests and study records alone. No public payload was regenerated.

The original 97 protected files and all 73 lesson data and documentation files matched the parent byte for byte. The only changed expectation in the existing workflow test is its branch name. The earlier reports still regenerate. After running the experiments I extended the first-attempt check to every job to prevent a future worker retry from bypassing planning. Earlier runs keep the workflow version at their own commits. The planner now rejects incomplete job charges. These changes were checked offline.

I corrected a synthetic example that I expected to miss the gap rule. Its original numbers were inside the permitted range. The revised example exercises both boundaries. This happened before the dictionary request. No measurement or threshold changed. A link check caught a directory link in this handoff. Each row count now links to its individual archive record.

On the files committed as `940a5961`, 125/125 quick tests passed. The focused run passed 285 tests and skipped 3 because the baseline preflight, PR checks and scheduled backfill have no push trigger. Ruff, actionlint, whitespace checks, the earlier lesson reports and all three regenerated follow-up reports passed.

The full local suite at the same commit passed 8,693 tests in 18 minutes 55 seconds with 0 failures and 32 skips. None of the follow-up tests skipped. Of those 32, 14 needed the optional ICA Lens and torch environment, 4 needed Inspect packages and 4 needed PyArrow. Two applied to an earlier site payload, 1 required the original bundle inputs, 1 required an absent workflow, 3 concerned a measure that the study does not score and 3 were the non-push workflows above.

The 70 paired tests passed. The four site checks finished in the same local run, which took 3 minutes 48 seconds. The contract reported 0 errors and 0 warnings. It also noted six stale advice records, 1,768/13,692 rows with no published scenario and the existing D3 waiver for a send record. The [parent handoff](../cs221m/HANDOFF.md) records the same notes. All registered claims matched. The holdout check found no unauthorized matches for 183 phrases across 1,533 files. Five site files had only previously allowed occurrences. All 23/23 pages passed in Chromium.

A separate scan checked the new directories. It found no matches in 28 data and document files. Applying the same text check to all 31 files including 3 figures also found none. The hosted PR workflow also checks the exporter and browser on synthetic data. See the PR description for the hosted checks and the revision tested.

### Commands used for local verification

```bash
. .venv/bin/activate
export PW_SITE_ROOT=/tmp/wording-circuits-site
export PYTHONPATH="/tmp/wc-rerun-browser${PYTHONPATH:+:$PYTHONPATH}"
export CHROMIUM=/usr/bin/chromium
python -m pytest -q -ra \
  tests/test_agents_md_budget.py tests/test_agents_secrets.py \
  tests/test_trigger_docs.py tests/test_target_reads_evidence.py \
  tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py
python -m pytest -q -ra tests/test_wording_circuits_*.py tests/test_workflow_created_guard.py tests/test_model_pins.py
python -m scripts.wording_circuits.lessons.report --check
python -m scripts.wording_circuits.followups.report --check
python -m ruff check .
PYTHONPATH=/tmp/ew-lint /tmp/ew-lint/bin/actionlint .github/workflows/wording_circuits.yml
git diff --check
git diff --cached --check
git diff --check ed43b86a...HEAD
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site docs/exploratory/cs221m_followups --extra data/exploratory/cs221m_followups
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901 --browser /usr/bin/chromium
export TMPDIR="$(mktemp -d /var/tmp/followups-study-XXXXXXXX)"
python -m pytest -q -ra > /tmp/followups-study-full.log 2>&1
```
