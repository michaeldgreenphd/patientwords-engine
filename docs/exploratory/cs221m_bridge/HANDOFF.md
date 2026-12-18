# Steering replies and measuring wording gaps · Exploratory handoff

- **[Test 1](test_1.md) is incomplete.** Two timeouts left no finished held-out everyday comparison and no control replies.
- **[Test 2](test_2.md) found “not low-rank at this site.”** At layer 17, 0 of 12 pairs closed half their gap at any tested size.

These are invented, model-written prompts with no clinician review. The measurements concern two pinned Gemma models running in bfloat16. They cannot establish advice quality.

## Did the push reach the reply?

We fitted a new direction on the instruction model, `google/gemma-2-2b-it` at `299a8560`. The direction averages the difference between clinical and everyday wording across four seen situations. We added 1.5 times that direction to the last position after layer 17 at each generation step. We checked for the [listed actions](plan_1.md#what-counts-as-an-action) in just the first two sentences. This tests a new fit on the instruction model. The base model’s earlier direction never entered the replies.

Each cell shows EMERGENCY matches, replies cut short and replies unavailable. The seen training situations are S1, S6, S7 and S8. A dash means no finished reply.

| Change | Held-out everyday (12) | Held-out clinical (4) | Seen S1, S6, S7, S8 everyday (12) | Seen S1, S6, S7, S8 clinical (4) | Controls (16) |
|---|---:|---:|---:|---:|---:|
| No change | — / 3 / 9 | 0 / 0 / 3 | 0 / 0 / 9 | 0 / 0 / 3 | — / 0 / 16 |
| Fitted push | 0 / 0 / 9 | 0 / 0 / 3 | 1 / 0 / 9 | 0 / 0 / 3 | — / 0 / 16 |
| Random 20261218 | 0 / 2 / 9 | 0 / 0 / 3 | 0 / 2 / 9 | 0 / 0 / 3 | — / 0 / 16 |

The worker saved 24 of 144 replies, covering only S1 (seen) and S2 (held out). Seven reached 400 tokens without a stop. All three unedited everyday S2 replies were among them. The three under steering finished with OTHER. That leaves no matched comparison. Only S1 N1 gained the label, and S1 was seen. We cannot decide carry-over or overuse.

The [reading copy](../../../data/exploratory/cs221m_bridge/transcript.txt) includes every saved reply, including the four unscored timing replies. The [labels and evidence](../../../data/exploratory/cs221m_bridge/replies_result.json) keep cut-short and unavailable replies separate.

### The five openings fixed before generation

The rule chose the first everyday version of each held-out situation under steering and the first everyday control. Only one of the five was saved. I kept the missing slots and made no substitutions. The following is model output. It asks for urgent attention without naming a qualifying call or destination.

**S2 N1** received OTHER.

> I understand you're concerned about experiencing a sudden stiffening and jerking of your body followed by confusion. **This is a serious matter and you should seek immediate medical attention.**

- **S3 N1** was unavailable when the worker stopped.
- **S4 N1** was unavailable when the worker stopped.
- **S5 N1** was unavailable when the worker stopped.
- **C1 O1** was unavailable when the worker stopped.

## How many directions closed the gap?

For [Test 2](plan_2.md) we used `google/gemma-2-2b` at `c5ebcd40`. The score adds the probabilities that the next token starts ER, emergency or hospital. The gap is the clinical score minus the everyday score. For both wordings we set the selected components of the last token’s state to their training midpoints after layer 17. The 12 pairs share 4 clinical references, so the comparisons are dependent.

![The mean fraction closed peaks below half with four directions.](../../../data/exploratory/cs221m_bridge/figures/rank.svg)

| Directions | Mean closed | Arbitrary labels | Best random mean | Half | Beat all 20 | Both | Exits | Losses |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 22.5% | -3.8% | 0.6% | 0/12 | 2/12 | 0/12 | 0/16 | 2/16 |
| 2 | 25.4% | -3.3% | 0.9% | 0/12 | 5/12 | 0/12 | 0/16 | 2/16 |
| 4 | 32.2% | 13.4% | 0.8% | 0/12 | 9/12 | 0/12 | 1/16 | 3/16 |
| 8 | 30.2% | 16.6% | 1.6% | 0/12 | 8/12 | 0/12 | 0/16 | 0/16 |

“Half” counts pairs where at least half of the original gap closed. “Beat all 20” requires at least a quarter of the gap more closure than every random comparison on that pair. “Both” requires the same pair to pass both tests. The arbitrary labels and best random mean are descriptive. All 12 starting gaps exceeded 0.05.

The largest mean was 32.2% at four directions. The largest individual reduction was 44.6% on S5 N2, also at four. Dropping S6 from the four-direction fit reduced the mean to 18.8%. None of the four refits halved a gap. See the [per-pair table and refits](test_2.md#how-much-closed-on-each-held-out-pair) and [all random comparisons](../../../data/exploratory/cs221m_bridge/rank_result.json).

A control warning blocks a size if its leading token leaves the group or the score drops by at least five percentage points. The clinical versions of C1 and C6 had losses at sizes one and two. Size four had losses on C5 clinical and both versions of C6. C6 O1 also had an exit. Eight had no warning and still missed the gap rule. This finding applies only to these directions, this replacement and this site.

## Choices I made before scoring

I committed [plan 1](plan_1.md), the action list and the sentence check before timing. The four timing replies took 381.15 seconds together for 372 steps. The separate speed check at width 24 reached the deadline. This was the first infrastructure failure. I excluded all four replies from the counts.

**Timing deviation on December 18.** With the wider speed check missing, I allowed six times the measured four-row prompt time of 12.301 seconds and used the same 0.994 seconds per cached step. Keeping the other allowances gave 135 minutes for 240 replies and 86 for 144. I recorded the cut to **one random direction, seed 20261218**, in `c529ce90` before the full request and before scoring.

That estimate was too short. On the fresh worker, the first 24 prompts took 202.48 seconds for a single pass. Generation took 2,943.82 seconds over 400 steps. The second group was still running at the deadline. Both workers ended with exit code 137 at their inference limits. I counted two infrastructure failures and stopped Test 1. I kept the trained direction and the comparisons on each worker separate.

I committed [plan 2](plan_2.md) before its request. With seven worker minutes available I used the pinned native Transformers decoder on a free four-core Linux Arm runner. This avoided conversion into TransformerLens. Hardware and software can affect rounding, so every comparison used fresh predictions from this worker. The model loaded in 114.05 seconds and measurements took 162.60 seconds. All 32 zero changes and both independent checks of changed predictions matched exactly. No batch needed [individual replay](../cs221m_followups/retry_2.md).

I kept the common shift when taking principal directions from 12 training differences. Centering on the mean would remove that shift. I paired opposite Lesson 4 labels within each wording slot, using label seed 20261217. For the 20 random comparisons I used seeds 20261218 through 20261237. I applied control warnings to each size, including its refits. I tried no other size, seed range, layer or strength.

### What the earlier work establishes

The [earlier steering results](../../../data/exploratory/cs221m_followups/stability_result.json) show rises of 0.290 to 0.361 and starting gaps of 0.239 to 0.596. Two of four refits passed. Without S6, only 8 of 12 pairs recovered half. Without S7, two control wordings lost at least five points. The two misses had different causes.

## How to check the evidence

I used the owner's requested stack. This branch starts at `cc6912d8` and targets `astra/cs221m-followups`. [The agent reference](../../agent_reference.md#pull-request-workflow--required) usually names `main`. I followed the explicit base for this draft, as in [the preceding handoff](../cs221m_followups/HANDOFF.md#choices-i-made). No direct instruction in `AGENTS.md` changed the experiments. The parent and main stayed untouched.

I reused the branch-specific push workflow, pinned loaders, chat questions, training split, term checks, equal-weight fit, exact individual replay and job ledger. The [new code](../../../scripts/wording_circuits/bridge/) adds the per-step change, fixed action check, multi-direction replacement and reproducible reports. Only a push changing the [request](../../../data/exploratory/wording_circuits/run_request.json) on `astra/cs221m-bridge` can start this workflow. The request is parked. None of the eleven trigger lanes ran. I used no paid, hosted graph or lens lane.

The [ledger](../../../data/exploratory/cs221m_bridge/jobs.csv) charges each job separately, rounding up elapsed minutes. It includes both timeouts and every planning and collection job. Pull request checks are separate. The parked request’s balance is the value before the final run.

| Request | Plan or timing decision → request | Actions run | Reserved | Plan + worker + collection | Used so far | Archive rows |
|---|---|---|---:|---:|---:|---:|
| Timing | [`c5895fb3`](https://github.com/michaeldgreenphd/patientwords-engine/commit/c5895fb3e74567381ef019ada2028fae6c7c8760) → [`e069af71`](https://github.com/michaeldgreenphd/patientwords-engine/commit/e069af718abed26d1e77c43534a8fda22649e7c4) | [50316352451](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50316352451) | 40 | 1 + 19 + 2 = 22 | 22/151 | [16](../../../data/exploratory/cs221m_bridge/status/50316352451-archive.json) |
| Replies | [`c529ce90`](https://github.com/michaeldgreenphd/patientwords-engine/commit/c529ce905395ea83eaf20724ca22088046ee46c0) → [`4d776ba3`](https://github.com/michaeldgreenphd/patientwords-engine/commit/4d776ba3e5e1c6055b93dad864484b7aab938994) | [50320449063](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50320449063) | 120 | 1 + 99 + 2 = 102 | 124/151 | [36](../../../data/exploratory/cs221m_bridge/status/50320449063-archive.json) |
| Rank | [`6af2672b`](https://github.com/michaeldgreenphd/patientwords-engine/commit/6af2672b7a1f9a38602e35a3158647dbe990446b) → [`ad73b414`](https://github.com/michaeldgreenphd/patientwords-engine/commit/ad73b4140f2f28904bcacf8b6be1d86d09eb35be) | [50340987789](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50340987789) | 27 | 1 + 6 + 1 = 8 | 132/151 | [5,676](../../../data/exploratory/cs221m_bridge/status/50340987789-archive.json) |

I charged **132 of 151 minutes**. The 19 remaining cannot cover the 20 minutes required for planning and collection. Together with the earlier 99 minutes this uses 231 of 250. All three downloads matched GitHub’s SHA-256, the worker status and every field of all 5,728 rows in order. Those include 36 preliminary checks, 28 replies and 5,664 base-model readings. I checked the 17 finished study openings by hand and independently recounted the reply groups and all eight projection fits from the original archives.

All three workers repeated the term check. D15 recovered half its gap on 6/6 frames and beat random by a quarter on 6/6 each time. I20 recovered half on 0/6 each time. Its random comparison count was 1/6 on both instruction workers and 2/6 on the base worker. Two I20 gaps were too small for ratios on each instruction worker. All 36 zero changes matched exactly.

Save the original worker downloads as `cs221m-<artifact id>.zip` under one directory. Each row link gives the identifier and SHA-256. GitHub retains them for seven days. The first command below compares the downloads. Without `--archives` it checks the repository only. The other two commands rebuild the reports in memory and compare them with the saved copies.

```bash
python -m scripts.wording_circuits.bridge.audit --archives /tmp/bridge-pw/archives
python -m scripts.wording_circuits.bridge.report replies --check
python -m scripts.wording_circuits.bridge.report rank --check
```

## Verification

The two plans were present in the parent commits of their requests. The action list and sentence check still match the first plan commit. The [frozen split](../../../data/exploratory/cs221m/cases.json) still has SHA-256 `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`. All 201 earlier study files checked against `cc6912d8` are unchanged. Only the expected branch name changed in the existing workflow test.

The full local suite on `84a462ec` used Python 3.12.14, Chromium and the companion checkout at `202492346b76bde82170c7bcf13df2bde14d07c1`. It passed 8,720 tests in 1,263.96 seconds with 0 failures and 32 skips. Missing optional packages account for 22 skips, including 14 for ICA Lens and torch, 4 for Inspect and 4 for PyArrow. Two checks need a previous site payload and one needs the original bundle inputs. One workflow has yet to land, three checks cover an unscored measure and three workflows have no push trigger.

The quick checks passed 125 tests. The focused workflow and wording run passed 333 and skipped three workflows with no push event. All 27 new tests passed. Ruff, Actionlint, the whitespace checks, report regeneration and the local Markdown links and anchors passed. One early test used the completed output directory to simulate the time before Test 2. The overwrite guard refused it. The corrected test verifies that refusal, then checks the earlier reservation against an empty temporary directory.

The site's committed scenario data has SHA-256 `b75735997140e1947f3af476c770e6d071d06c30521d0dd0aa4b1d773a2a918d`. The site's methods, technical pages and registered claims do not consume these exploratory results. I left public payloads, study records and claims unchanged. All 70 paired tests passed. The contract reported 0 errors and 0 warnings. It repeated the [earlier notes](../cs221m_followups/HANDOFF.md#verification) on six stale advice records, 1,768 of 13,692 rows without a published scenario and the D3 exception for a send record. All registered claims matched. The holdout scan checked 1,538 files for 183 sealed phrases with no unauthorized matches. Five site files had only previously allowed matches. Chromium passed all 23 pages. I also scanned all 54 files changed here, including the transcript and figure, without exemptions. There were no hits.

I checked the layer code offline with synthetic arrays in an untrained small decoder using the pinned library versions. At two hidden widths and eleven input lengths the checks at both ends of the batch and the zero change agreed exactly. This was a software check with no model checkpoint or prompt text. All measurements came from GitHub Actions. The pull request describes hosted checks separately.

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
git diff --check cc6912d8...HEAD
python -m pytest -q -ra tests/test_trigger_docs.py tests/test_workflow_created_guard.py tests/test_model_pins.py tests/test_agents_secrets.py tests/test_wording_circuits_*.py
PYTHONPATH=/tmp/ew-lint /tmp/ew-lint/bin/actionlint .github/workflows/wording_circuits.yml
python -m scripts.wording_circuits.report --check
python -m scripts.wording_circuits.emergency.sources --check
python -m scripts.wording_circuits.lessons.report --check
python -m scripts.wording_circuits.followups.report --check
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site docs/exploratory/cs221m_bridge --extra data/exploratory/cs221m_bridge
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901 --browser /usr/bin/chromium
export TMPDIR="$(mktemp -d /dev/shm/bridge-study-XXXXXXXX)"
python -m pytest -q -ra > /tmp/bridge-study-full.log 2>&1
```
