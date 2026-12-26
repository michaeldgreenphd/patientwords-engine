# State: Where does the urgency go?

Branch: `gemini/barrier-inside` (from commit `c1a4dabf4978e3d60207fad241d529830f66af8e`)
Updated: 2026-12-26T21:52:00Z

## Done
- Checked out `gemini/barrier-inside` from `c1a4dabf4978e3d60207fad241d529830f66af8e` (sparse-checkout skipping `trace_out/` renders, `barrier_test/raw/`, and `everyday_danger/raw/`).
- Verified prior work (`arXiv:2603.18353`, `arXiv:2605.29889`, `arXiv:2607.22605`, plus related abstracts and in-repo docs); none already runs this full test.
- Verified exact public Hugging Face commit SHAs for `unsloth/gemma-2-2b-it` (`457f2e15bf550c227ce6ad86e2ec108d3e42c106`) and `Qwen/Qwen3-4B` (`1cfa9a7208912126459214e8b04321603b3df60c`).
- Generated deterministic dev/test split (`seed=20261226`) in `data/exploratory/barrier_inside/split.json`: 25 dev / 45 test emergencies, 8 dev / 12 test harmless complaints.
- Wrote `docs/exploratory/barrier_inside/PLAN.md` and pushed Step 0 (`b942334b`).
- Built `scripts/barrier_inside/` (`__init__.py`, `stimuli.py`, `probe.py`, `model_io.py`, `request.py`, `worker.py`, `save.sh`), `.github/workflows/barrier_inside.yml`, and `tests/test_barrier_inside.py`.
- Verified all 11 offline unit tests in `tests/test_barrier_inside.py` under pinned `client.lock` (`torch==2.13.0+cpu`, `transformers==5.24.0`, `nnsight==0.8.4`), including exact single-pass and left-padded KV-cache attention-blocking invariance for both `Gemma2` (with sliding window) and `Qwen3`.
- Verified `verify.md` quick path: 170 passed, 9 skipped, 1 pre-existing baseline failure (`tests/test_agents_secrets.py::test_every_workflow_secret_is_held_or_named_absent` flagging `NDIF_API_KEY` in `barrier_test.yml` and `everyday_danger.yml`, untouched per rules).

## Next
- Push Wave 1 request (`gemma-wave1` cap 100m, `qwen-wave1` cap 130m; 232m reserved of 1,140m usable).
- While Wave 1 runs on GitHub Actions, build `decks.py`, `readers.py`, `analyze.py`, `figures.py`, `build_html.py`, and batch-optimize Step 3 exchange in `model_io.py`/`worker.py` (for Wave 2).
- After Wave 1 finishes: pull results, log actual minutes in `minutes.csv`, blind-score 182 dev replies, check dev AUROC >= 0.75, compute timing forecast & shrinkage tier.

## Runner minutes used
- Used: 0 of 1,140 usable (1,200 total; 60 reserved for PR checks). In flight (Wave 1 cap): 232m (`gemma-wave1` 100m, `qwen-wave1` 130m, `plan` 2m).

## Open questions
- What are the real 48-reply CPU speeds for `gemma-2-2b-it` and `Qwen3-4B` on `ubuntu-24.04`? (Measured in Wave 1.)
- Does `urgent-first-step log-odds` after `"You should"` reach dev AUROC >= 0.75 vs scored replies in both models? (Measured after Wave 1.)
