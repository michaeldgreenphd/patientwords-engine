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
