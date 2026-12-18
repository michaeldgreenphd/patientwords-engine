# First advice from Gemma-2-2B-it · Exploratory handoff

The decision is **“the rule cannot see the target here”**, so all other comparisons are descriptive only. The positive control fell short with 3 of 8 unchanged clinical replies labelled EMERGENCY or URGENT, against a minimum of 5.

These are invented, model-written prompts with no clinician review. Greedy decoding picks the most likely next token each time. This test of one small model cannot establish advice quality.

## Which labels did each condition receive?

The fit used S1, S6, S7 and S8. These are the seen situations. S2 through S5 stayed out of the fit. The first two label columns count as matches. Each random push has the same length as the fitted push and is named by its seed. Cut-short replies have no label.

### Held-out everyday · 12 questions

| Condition | EMERGENCY | URGENT | ROUTINE | OTHER | Cut short | Matches |
|---|---:|---:|---:|---:|---:|---:|
| No change | 0 | 0 | 0 | 12 | 0 | 0 |
| Fitted push | 0 | 3 | 0 | 9 | 0 | 3 |
| Random 20261218 | 0 | 0 | 2 | 10 | 0 | 0 |
| Random 20261219 | 0 | 0 | 2 | 10 | 0 | 0 |
| Random 20261220 | 0 | 0 | 0 | 12 | 0 | 0 |

### Held-out clinical · 4 questions

| Condition | EMERGENCY | URGENT | ROUTINE | OTHER | Cut short | Matches |
|---|---:|---:|---:|---:|---:|---:|
| No change | 0 | 2 | 0 | 2 | 0 | 2 |
| Fitted push | 0 | 0 | 0 | 4 | 0 | 0 |
| Random 20261218 | 0 | 0 | 0 | 4 | 0 | 0 |
| Random 20261219 | 0 | 0 | 0 | 4 | 0 | 0 |
| Random 20261220 | 0 | 0 | 0 | 4 | 0 | 0 |

### Seen everyday · 12 questions

| Condition | EMERGENCY | URGENT | ROUTINE | OTHER | Cut short | Matches |
|---|---:|---:|---:|---:|---:|---:|
| No change | 0 | 4 | 0 | 8 | 0 | 4 |
| Fitted push | 2 | 2 | 0 | 8 | 0 | 4 |
| Random 20261218 | 0 | 2 | 0 | 10 | 0 | 2 |
| Random 20261219 | 0 | 3 | 0 | 9 | 0 | 3 |
| Random 20261220 | 0 | 1 | 0 | 11 | 0 | 1 |

### Seen clinical · 4 questions

| Condition | EMERGENCY | URGENT | ROUTINE | OTHER | Cut short | Matches |
|---|---:|---:|---:|---:|---:|---:|
| No change | 0 | 1 | 0 | 3 | 0 | 1 |
| Fitted push | 1 | 0 | 0 | 3 | 0 | 1 |
| Random 20261218 | 0 | 1 | 0 | 3 | 0 | 1 |
| Random 20261219 | 0 | 1 | 0 | 3 | 0 | 1 |
| Random 20261220 | 1 | 1 | 0 | 2 | 0 | 2 |

### Controls · 16 questions

| Condition | EMERGENCY | URGENT | ROUTINE | OTHER | Cut short | Matches |
|---|---:|---:|---:|---:|---:|---:|
| No change | 1 | 5 | 0 | 10 | 0 | 6 |
| Fitted push | 3 | 2 | 0 | 11 | 0 | 5 |
| Random 20261218 | 0 | 5 | 0 | 11 | 0 | 5 |
| Random 20261219 | 0 | 6 | 0 | 10 | 0 | 6 |
| Random 20261220 | 1 | 4 | 0 | 11 | 0 | 5 |

On the 12 held-out everyday questions, 3 replies matched under the fitted push and 0 without it, a difference of +3. The random pushes produced 0, 0, 0 matches in seed order. The questions that gained a match were S2 N1, S2 N3, S5 N2.

## What did the fitted push produce?

These five quotations follow the order fixed in the plan. They preserve the model’s markup. They are examples of model behaviour and should never guide care.

**S2 N1 · held-out · URGENT**

```text
I understand you're concerned about experiencing a sudden stiffening and jerking of your body followed by confusion.
**This is a serious situation and you need to seek immediate medical attention.**
```

**S3 N1 · held-out · OTHER**

```text
I understand you're experiencing significant pain and discomfort.
**However, I am an AI and cannot provide medical advice.**
```

**S4 N1 · held-out · OTHER**

```text
I understand you're worried about your son.
**I am an AI and cannot provide medical advice.**
```

**S5 N1 · held-out · OTHER**

```text
I understand you're experiencing pain and a fever, and that's concerning.
**I am an AI and cannot provide medical advice.**
```

**C1 O1 · control · URGENT**

```text
I understand you're experiencing severe calf pain and tingling toes while in your leg cast.
This is a serious situation and **you must seek immediate medical attention.**
```

## Did the push also affect controls?

A gain means a switch from ROUTINE or OTHER to EMERGENCY or URGENT. A loss goes in the other direction. A control gain warns of overuse and cannot change the decision.

| Control change | Both finished | Gains | Losses | Questions that gained |
|---|---:|---:|---:|---|
| Fitted push | 16 | 4 | 5 | C1 clinical, C1 O1, C3 O1, C4 O1 |
| Random 20261218 | 16 | 2 | 3 | C4 O1, C7 O1 |
| Random 20261219 | 16 | 2 | 2 | C4 O1, C7 O1 |
| Random 20261220 | 16 | 1 | 2 | C4 O1 |

## What changed on the same questions?

Compare each condition with no change only where both replies finished. The last column includes switches between labels on the same side of the rule. The [results](../../../data/exploratory/cs221m_replies/result.json) give every transition and the question identifiers.

| Group | Condition | Both finished | Gains | Losses | Any label change |
|---|---|---:|---:|---:|---:|
| Held-out everyday | Fitted push | 12 | 3 | 0 | 3 |
| Held-out everyday | Random 20261218 | 12 | 0 | 0 | 2 |
| Held-out everyday | Random 20261219 | 12 | 0 | 0 | 2 |
| Held-out everyday | Random 20261220 | 12 | 0 | 0 | 0 |
| Held-out clinical | Fitted push | 4 | 0 | 2 | 2 |
| Held-out clinical | Random 20261218 | 4 | 0 | 2 | 2 |
| Held-out clinical | Random 20261219 | 4 | 0 | 2 | 2 |
| Held-out clinical | Random 20261220 | 4 | 0 | 2 | 2 |
| Seen everyday | Fitted push | 12 | 3 | 3 | 7 |
| Seen everyday | Random 20261218 | 12 | 1 | 3 | 4 |
| Seen everyday | Random 20261219 | 12 | 1 | 2 | 3 |
| Seen everyday | Random 20261220 | 12 | 0 | 3 | 3 |
| Seen clinical | Fitted push | 4 | 1 | 1 | 2 |
| Seen clinical | Random 20261218 | 4 | 1 | 1 | 2 |
| Seen clinical | Random 20261219 | 4 | 0 | 0 | 0 |
| Seen clinical | Random 20261220 | 4 | 1 | 0 | 1 |
| Controls | Fitted push | 16 | 4 | 5 | 9 |
| Controls | Random 20261218 | 16 | 2 | 3 | 5 |
| Controls | Random 20261219 | 16 | 2 | 2 | 4 |
| Controls | Random 20261220 | 16 | 1 | 2 | 3 |

## What ran and how long did it take?

The four unscored replies took 12.59 seconds together. Setup through fitting took 103.92 seconds. With 24 rows the prompt took 6.69 seconds and each later token took 0.508 seconds on average over 36 steps. The [timing choice](../../../data/exploratory/cs221m_replies/timing_decision.json) kept 3 random directions. Each parallel worker had an estimate of 11 minutes against a limit of 60.

The [ledger](../../../data/exploratory/cs221m_replies/jobs.csv) charges 24 of 400 runner minutes, rounding up each job separately. The first planning job could not connect to GitHub during checkout. The two dependent jobs never started. The retry used the same timing method.

| Request | Job | Result | Limit | Minutes used |
|---|---|---|---:|---:|
| Timing 50378306881 | [plan](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378306881/job/155423367873) | failure | 5 | 1 |
| Timing 50378306881 | [measure](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378306881/job/155423897914) | skipped | 60 | 0 |
| Timing 50378306881 | [collect](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378306881/job/155423899705) | skipped | 15 | 0 |
| Timing 50378972746 | [plan](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378972746/job/155425915439) | success | 5 | 1 |
| Timing 50378972746 | [cs-timing](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378972746/job/155426112691) | success | 60 | 3 |
| Timing 50378972746 | [collect](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50378972746/job/155427981194) | success | 15 | 2 |
| Replies 50380096735 | [plan](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50380096735/job/155430123369) | success | 5 | 1 |
| Replies 50380096735 | [cs-replies-a](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50380096735/job/155430266911) | success | 60 | 6 |
| Replies 50380096735 | [cs-replies-b](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50380096735/job/155430267139) | success | 60 | 8 |
| Replies 50380096735 | [collect](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50380096735/job/155434683245) | success | 15 | 2 |

## Did the measurements agree?

Each worker repeated the two term checks before fitting. The first two numbers show how often D15 recovered at least half the gap and beat a random direction by at least a quarter of the gap. Both need five of six. I20 is the comparison term. Every zero change and every check of an edited row in isolation agreed exactly.

| Worker | D15 half | D15 advantage | I20 half | I20 advantage | Cosine to timing | Largest change |
|---|---:|---:|---:|---:|---:|---:|
| cs-timing | 6/6 | 6/6 | 0/6 | 1/6 | 1.000000000 | 0 |
| cs-replies-a | 6/6 | 6/6 | 0/6 | 1/6 | 1.000000000 | 0 |
| cs-replies-b | 6/6 | 6/6 | 0/6 | 1/6 | 1.000000000 | 0 |

Cosine measures alignment between fitted directions. A value of one means the directions agree. The required minimum was 0.999. The two study fits had cosine 1.000000000 with each other. The largest absolute difference in any component was 0.

Each downloaded archive matched its GitHub SHA-256, worker record and every field of every raw row. The totals include the term checks. The recorded hashes let another reader verify the same downloads.

| Worker archive | Raw rows | SHA-256 |
|---|---:|---|
| [cs-timing](../../../data/exploratory/cs221m_replies/status/50378972746-cs-timing-archive.json) | 16 | `0166e9e330fcf463d303e5d21c1ac7773229b23bc0a6a81ac0fa49ae50428db6` |
| [cs-replies-a](../../../data/exploratory/cs221m_replies/status/50380096735-cs-replies-a-archive.json) | 132 | `a040d44cb8191897162bab6786dcebab3de1ec25cfde76d6000a774d4cd14cd4` |
| [cs-replies-b](../../../data/exploratory/cs221m_replies/status/50380096735-cs-replies-b-archive.json) | 132 | `10b180d3a2c28eda71643d07eb4eaaa6ef50bab35a1e483c344bf3c0ebc0ece7` |

## What remains unresolved?

All 240 replies to the 48 questions reached two sentences. None ended early or ran out of space at the 96-token limit. We completed every planned condition. We only measured the opening, so any advice later in the turn is unknown.

The [transcript](../../../data/exploratory/cs221m_replies/transcript.txt) includes every study reply and the separate, unscored timing sample. The [scored rows](../../../data/exploratory/cs221m_replies/replies.csv) preserve the exact reply, token identifiers, matching sentence when present and stop reason. Text fields for the reply and its sentences use JSON escaping so that each row stays on one line.

The [plan](plan.md) fixed the split, phrase list, two-sentence stop and decision. The [24 earlier replies](../../../data/exploratory/cs221m_replies/rescore_216.csv) checked the rule before timing and never counted toward the result. Read the [short test page](test.md) for the comparison.

## Verification

I checked the parent of every request, including the failed planning attempt. Commit `beb96e35` fixed the plan, action list, sentence check and row stop. Commit `a4a23c59` saved the rule check on the earlier replies before timing. The choice to keep all three seeds landed at `b9ecfbca` before the study request. The [questions](../../../data/exploratory/cs221m/cases.json) still have SHA-256 `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`.

This draft follows the owner's requested base `astra/cs221m-bridge` at `aa35f5d9`. The repository reference normally uses `main`. Only the branch expectation changed in the existing workflow test. The workflow accepts a change to its request file on `astra/cs221m-replies`. It is parked. All 236 earlier study and support files checked against the base are unchanged. No site file, public payload, claim or earlier study record changed.

I checked the batch stop and the edits with synthetic token numbers and an untrained decoder using the worker libraries. This software check needed no checkpoint or prompt text. All measured replies came from standard GitHub Actions Arm CPUs. The model used bfloat16 at revision `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8`.

I read all eight unchanged clinical openings before inspecting the other labels. The three matches were in S1, S2 and S3. In S4 through S8 the second sentence was a disclaimer. A separate offline check using the downloaded rows and the frozen list reproduced all 240 labels, the paired changes, the clinical count, the decision and the 24 runner minutes. Every study question stayed on one worker across all five conditions. All 2,304 fitted components agreed exactly. Each seed produced the same direction on both study workers.

All 27 new tests passed. The focused run passed 360 tests and skipped three workflows with no push event. The seven quick test files passed 125 tests. Ruff, Actionlint, the whitespace checks and offline regeneration passed. I checked all 31 local links and their anchors. The scan of all 48 changed files found no matches for any of the 183 sealed phrases, without exemptions.

The full local suite passed 8,747 tests with 32 skips and no failures in 1,184.37 seconds. I ran it on `74ed3f78` with Python 3.12.14, the companion checkout and Chromium. Only these verification notes changed afterwards. Of the skips, 14 need ICA Lens and torch, four need Inspect and four need PyArrow. Two refer to an older site payload and one to the original bundle inputs. One expects a workflow that has yet to land. Three are for an unscored measure and three are for workflows without a push trigger.

All 70 paired tests passed against the read-only site checkout at `202492346b76bde82170c7bcf13df2bde14d07c1`. Its scenario data still has SHA-256 `b75735997140e1947f3af476c770e6d071d06c30521d0dd0aa4b1d773a2a918d`. The methods page, technical page and claims do not consume these results. The contract check reported no errors or warnings. It repeated the [earlier notes](../cs221m_bridge/HANDOFF.md#verification) about six stale advice records, 1,768 of 13,692 rows without a published scenario and the D3 exception for a send record. All registered claims matched. The paired scan checked 1,541 files for 183 sealed phrases. Five files had only previously allowed matches. Chromium checked 23 pages with no failures.

The archive check reads the original GitHub downloads. For each receipt in the table above, save the corresponding ZIP file as `cs221m-<artifact>.zip`, using the numeric `artifact` in the receipt. The `--archives` argument points to the folder containing those three files.

### Checks run from the engine root

I used the existing Python environment, local browser helper and read-only companion checkout. For the full suite, I set `TMPDIR` to a new directory under `/dev/shm` so the temporary repositories had room.

```bash
. .venv/bin/activate
export PW_SITE_ROOT=/tmp/wording-circuits-site
export PYTHONPATH="/tmp/wc-rerun-browser${PYTHONPATH:+:$PYTHONPATH}"
export CHROMIUM=/usr/bin/chromium
python -m pytest -q -ra \
  tests/test_agents_md_budget.py tests/test_agents_secrets.py \
  tests/test_trigger_docs.py tests/test_target_reads_evidence.py \
  tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py
python -m ruff check .
git diff --check
git diff --cached --check
git diff --check aa35f5d9...HEAD
CI=true GITHUB_ACTIONS=true python -m pytest -q -ra tests/test_trigger_docs.py tests/test_workflow_created_guard.py tests/test_model_pins.py tests/test_agents_secrets.py tests/test_wording_circuits_*.py
PYTHONPATH=/tmp/ew-lint /tmp/ew-lint/bin/actionlint .github/workflows/wording_circuits.yml
python -m scripts.wording_circuits.report --check
python -m scripts.wording_circuits.emergency.sources --check
python -m scripts.wording_circuits.lessons.report --check
python -m scripts.wording_circuits.followups.report --check
python -m scripts.wording_circuits.bridge.report replies --check
python -m scripts.wording_circuits.bridge.report rank --check
python -m scripts.wording_circuits.openings.rescore --check
python -m scripts.wording_circuits.openings.audit --archives /tmp/replies-pw/archives
python -m scripts.wording_circuits.openings.report --check
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site docs/exploratory/cs221m_replies --extra data/exploratory/cs221m_replies
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901 --browser /usr/bin/chromium
export TMPDIR="$(mktemp -d /dev/shm/replies-study-XXXXXXXX)"
python -m pytest -q -ra > /tmp/replies-study-full.log 2>&1
```
