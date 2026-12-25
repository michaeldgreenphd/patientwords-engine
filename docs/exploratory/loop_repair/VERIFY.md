# Exploratory verification record

## First pass

The full suite started on [f3d3f8b9](https://github.com/michaeldgreenphd/patientwords-engine/commit/f3d3f8b93f25e0229de4425436cfba34cd3a2ac6). Work continued on this branch during that run. I used the project's offline setup with Python 3.12, pytest 9.1.1, Ruff 0.16.10, requests 2.34.2, PyYAML 6.0.5 and Playwright 1.61.0. The read-only [site checkout](https://github.com/michaeldgreenphd/patientwords/commit/2d0ff933abf02ba6f54622d4490e6a5af6800d08) was adjacent. The clean checkout includes the committed current payloads.

```bash
export TMPDIR=$(mktemp -d /var/tmp/inkling-tests.XXXXXXXX)
export PLAYWRIGHT_BROWSERS_PATH=/tmp/loop/browsers CI=true GITHUB_ACTIONS=true
export PW_SITE_ROOT=$(cd ../patientwords && pwd)
python -m pytest -q -ra
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901
python -m ruff check .
actionlint .github/workflows/loop_repair.yml
git diff --check e7c8ea90 HEAD
```

- Used a separate temporary directory because this environment places Git markers in its usual scratch directories. The suite has outside-repository tests.
- 8,905 passed, 36 skipped, one failed in 1,996.45 s. The failure was `tests/test_petri_audit_readapt.py::test_cli_readapt_plan_writes_the_plan_or_refuses_by_name_and_writes_nothing`. The CLI returned 12 and refused the fixture because its artifact expired at 2026-12-23 00:10:40 UTC. The same test failed on the unchanged base before editing. The test and expiry check are outside this study. Reproduce with `python -m pytest -q -ra tests/test_petri_audit_readapt.py::test_cli_readapt_plan_writes_the_plan_or_refuses_by_name_and_writes_nothing`. Skips covered optional dependencies, prior fixture or payload revisions and workflows without a push trigger.
- Supplementary checks on small random networks, without reading a model file, ran separately under the pinned Torch and Transformers dependencies. `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 PYTHONPATH=/tmp/loop/probeenv/lib/python3.12/site-packages python -m pytest -q -ra tests/test_wording_examples_chat.py tests/test_wording_examples_graphs.py tests/test_wording_examples_inside.py tests/test_wording_examples_repairs.py` gave 19 passes, one skip (circuit_tracer unavailable), five cache deprecation warnings.
- Paired checks passed. 25 site-dependent tests, contract 0 errors and 0 warnings, all claims verified, seal clean for 183 phrases with one existing allowlist entry, 23 pages with zero failures. The contract still reports six older stale advice snapshots, 1,768/13,692 urgency rows with no published scenario and the already documented D3 waiver on the Petri vendor pack. No site changes or exports.
- Repository lint at `06317c97`, actionlint 1.7.9 and whitespace checks passed. Use `python -m pytest -q -ra scripts/loop_repair` for the new offline tests. These tests exercise fixed arrays, local tables and stored outcomes. All experimental calls run only through the guarded public CI workflow.

## Local structural test

Run `OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 python -m pytest -q scripts/loop_repair/test_toy.py` with the pinned client dependencies available. This test uses numbers, a 32-entry vocabulary and freshly randomized parameters. It exercises NNsight's local interleaver with three passes on the same layers. It makes no request and reads no trained weights. The test checks both directions, all five components, the flanks, all eight checkpoint times, exact self and equal-size controls. It also confirms on the fixture that supplying the second position for a two-piece path leaves the first distribution the same to tolerance. This is a software test only. The ordinary-fact and advice measurements use CI.

## Target and companion check after ten rating rounds

Compared the changed-file lists against the parent at [d058f864](https://github.com/michaeldgreenphd/patientwords-engine/commit/d058f86465f4dcc87c74d6b5052eda4f3031c077) and the SHA-checked paths from `scripts.loop_repair.artifacts.inputs()`. No shared change and no pinned input touched in the overlay. The original example file is [archived](INVENTORY.md). The common ancestor remains e7c8ea90.

Also repeated the paired commands above with `PW_SITE_ROOT` set to a clean, detached checkout of [site main d48dd53c](https://github.com/michaeldgreenphd/patientwords/commit/d48dd53c933ce12e7d680793d93917d898740e64). Started at engine 592392e0b. 25 paired tests passed, zero contract errors or warnings, the same six stale notices, urgency count and D3 waiver, claims verified, 183 phrases clean and 23 pages passed. The site working tree remained clean. No consumer in the companion pages or scripts, including methods and technical, uses the new study IDs or measurements. No change to a registered site claim, data export, interface or publication.

## Final tables and parent inputs

The study code and measured files at [f80f0f44](https://github.com/michaeldgreenphd/patientwords-engine/commit/f80f0f44d62ee1ef5bda19140537c53d1c487030) were unchanged at [62b569c0](https://github.com/michaeldgreenphd/patientwords-engine/commit/62b569c02bbd5fb54e0967651afb5d5e335b8cd8). I checked the 394 entries with the [offline commands](DATA.md) and verified the original pushes and the corrected save with `python -m scripts.loop_repair.validation --git --upstream`. The SHA-256 of the [manifest](../../../data/exploratory/loop_repair/SHA256SUMS) is `74ea2de19e65234983ca7b04e822e88af48d3541214e9563e724badd06dcb346`.

I also ran `python -m scripts.loop_repair.validation` and `python -m scripts.loop_repair.report --verify` in a separate folder with just the study and the required original data from [target 07b40711](https://github.com/michaeldgreenphd/patientwords-engine/commit/07b407118f1453667fc8b706bff930a7ea47ca1b). The target had eight newer commits. It changed no pinned path and no path in this diff. All tables regenerated byte for byte. The branch run list matched all 41 first attempts in the ledger. Rounding every executed job separately from its timestamps gave the same totals.

I also cross-checked the saved records without changing any grade or rerunning any model.

- Reconstructed the A and B blind lists with the shuffle seeds for all 23 rounds. Verified the exact input hashes and row numbers, then recounted the thresholds from the raw flags. Matched 35 total, 31 wording losses, the 11-to-zero drop for both readers on the first tied example and the 25, two and eight restorations. Recounted immediate warnings and the wider 33, treating blanks and cutoffs separately.
- Matched each of 2,520 ordinary settings and cases in stage 3 to its checkpoint, including each base and control. For the 1,680 with both target words in one piece each, independently subtracted their scores, recomputed 8,400 shares and checked the margin against four controls. Reproduced all four [boundary medians](CALIBRATION.md). Checked the empty shares for the other four facts.
- Recounted first leads from 48-entry arrays in stage 2. Checked the figure against both sets of arrays, the boundaries against the layer list and all 16,800 missing copy records for empty shares. Checked study Markdown links to files and headings. The [answer](RESULT.md) fit on one letter page at 11 points with one-inch margins in a local typesetting check. Markdown layout varies by viewer.

## Final software checks

In the same setup as above, with the detached site at d48dd53c, I ran the following focused checks.

```bash
python -m pytest -q -ra \
  tests/test_agents_md_budget.py tests/test_agents_secrets.py \
  tests/test_trigger_docs.py tests/test_target_reads_evidence.py \
  tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py \
  tests/test_scenario_gen.py tests/test_patient_lexicon.py tests/test_translate_and_keywords.py \
  tests/test_workflow_created_guard.py tests/test_model_pins.py \
  tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
python -m pytest -q -ra scripts/loop_repair
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  PYTHONPATH=/tmp/loop/probeenv/lib/python3.12/site-packages \
  python -m pytest -q -ra scripts/loop_repair
python -m ruff check .
actionlint .github/workflows/loop_repair.yml
git diff --check e7c8ea90 HEAD
```

- 283 passed and three checks skipped for workflows without push triggers. The study alone gave 180 passes and one optional structural skip in the standard environment. Adding the [pinned client](../../../scripts/loop_repair/client.lock) to the path gave **181 passes** in 63.81 s. Ruff, actionlint and whitespace checks passed.
- Final paired run using the first block of commands above, with site d48dd53c. 25 tests passed, no contract errors or warnings, claims verified, 183 sealed phrases clean, all 23 pages passed. The same six stale notices, urgency count, D3 waiver and allowlist entry remained visible. SHA-256 of the site's committed `data/simulated_scenarios.json` was `b75735997140e1947f3af476c770e6d071d06c30521d0dd0aa4b1d773a2a918d` and of `data/urgency_shift.json` was `7a6aad9dfb4a1fe0cdde94d467666bc9c57d2fc65d3462a7a74b76f4c454d31f`. The checkout stayed clean.
- Repeated the failing command from the first pass on a temporary archive of [target 07b40711](https://github.com/michaeldgreenphd/patientwords-engine/commit/07b407118f1453667fc8b706bff930a7ea47ca1b) without any study code. It failed identically, with the same expiry date and exit 12. The [fixture](https://github.com/michaeldgreenphd/patientwords-engine/blob/07b407118f1453667fc8b706bff930a7ea47ca1b/tests/test_petri_audit_readapt.py#L55-L61) sets a fixed expiry. The [CLI test](https://github.com/michaeldgreenphd/patientwords-engine/blob/07b407118f1453667fc8b706bff930a7ea47ca1b/tests/test_petri_audit_readapt.py#L309-L322) uses the current clock. No expiry policy or test changed.
- That target added nine tests since the study branched. Running `python -m pytest -q -ra tests/test_wording_examples_others.py tests/test_wording_examples_replied.py` on the target gave nine passes. After adding the study files in the temporary directory, `python -m pytest -q -ra scripts/loop_repair tests/test_wording_examples_others.py tests/test_wording_examples_replied.py` in the pinned setup gave 190 passes in 56.85 s.

### Final full run

At f80f0f44 with detached site d48dd53c, `python -m pytest -q -ra` finished with **9,057 passes, 37 skips and one failure** in 1,438.79 s. The only failure was the same Petri CLI fixture. It refused before download because the fixed timestamp had passed. The study code, data and workflow did not change while this ran. Further edits were confined to the study notes.

The 37 skips comprised 27 optional dependency checks (two Inspect Petri, four Torch modules, the one structural rehearsal, 14 ICA, two Inspect AI and four PyArrow), three prior payload checks, three cases without the specified Petri judgment, one unlanded workflow and three workflows without push triggers. See the separate pinned runs above. The nine target-only tests are outside the branch's full-suite count.

[Current draft and checks](https://github.com/michaeldgreenphd/patientwords-engine/pulls?q=is%3Apr+head%3Aastra%2Finkling-loop-repair) track the review and subsequent CI minutes.
