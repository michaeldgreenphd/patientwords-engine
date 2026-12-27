# Barrier inside — live state

Updated: 2026-12-27 00:09 UTC

## Done
- Step 0 prior-work review, pre-run predictions, dev/test split (`seed = 20261226`), and `PLAN.md` committed before any model run (`b942334b`).
- Core scripts, zero-secret workflow `.github/workflows/barrier_inside.yml`, and Wave 1 request (`7007c295`).
- Batched Step 3 optimization (`model_io.py`, `worker.py`), blinded AI reader pipeline (`READING.md`, `decks.py`, `readers.py`), analysis engine (`analyze.py`), figure generator (`figures.py`), and offline HTML builder (`build_html.py`) completed and unit-tested (`16 passed`, `ruff` clean).
- Wave 1 CI (`run_id = 52013994373`) completed and merged (`429fe69e`): all 6 primary artifacts (`dev_replies.json.gz`, `readings.json.gz`, `states.npz` for Gemma and Qwen) saved before `STOP_AT` inside Wave 1C (`split`).
- Dev replies (182 total) blind-scored by fresh AI readers A & B (`98.7%` emergency `care_now` agreement, alpha `0.961`; `100%` harmless `false_alarm`), 13 disagreements adjudicated by fresh tie-breaker C, archived under `data/exploratory/barrier_inside/readings/`.
- Dev validation gates checked:
  - Gemma 2 2B IT: dev `log_odds` AUROC = `0.87182 >= 0.75` (validated), Step 2 `L* = 19` (`test_ordinary_auroc = 1.000`, raw first-tie `L = 0` = `0.748`), Step 3 triggered.
  - Qwen3 4B (thinking off): dev `log_odds` AUROC = `0.54450 < 0.75` (failed — NOT main measure), Step 2 `L* = 27` (`test_ordinary_auroc = 0.9998`, raw first-tie `L = 16` = `0.964`), Step 3 omitted per waterfall/gate.
- Logged Wave 1 timing forecast, Tier 3 shrinkage, probe tie-breaker, sharded `split`, and opposing-sign Step 3 pooling in `PLAN.md ## Changes`.

## Minutes used
- Total logged in `data/exploratory/barrier_inside/minutes.csv`: **229 / 1,140 usable** (1,200 total, 60 reserved for PR checks).
  - `52013994373`: `plan` = `1`, `gemma-wave1` = `99`, `qwen-wave1` = `129`.
- Wave 2 reserved cap (queued): `835` (+ `2` overhead = `837 <= 911` remaining); expected actual `~590` min.

## Next
1. Push Wave 2 (`7` jobs: `gemma-rep-0..2` [1,020 test replies, 1 draw], `gemma-split`, `qwen-split-0..1`, `gemma-step3`).
2. Record Wave 2 actual minutes; if `gemma-step3` passes Step 3.1 (`max_self < 1e-5`, recovery `>= 0.25`, 95% CI > random) and budget fits, dispatch Wave 3 (`gemma-step35`, 456 replies in 2 shards).
3. Blind-score all Gemma Wave 2 + Wave 3 replies together in one shuffled pool (`eval`).
4. Run `analyze.py`, independent recount subagent, adversarial claim-breaker subagent, `figures.py`, `build_html.py`, and zero-context figure-reader check.
5. Run final test suite (`pytest`, `ruff`, `git diff --check`), open Draft PR into `main`, post `@codex review`, deliver 1-page report.

## Open questions
- Will Gemma pass Step 3.1's method check? (Do not tune if it fails.)
- Does the `"park"` negation control + shuffled-sign null distribution (200 draws in `CLAIMS_AUDIT.md`) sustain Gemma's `4/5` shared-direction transfer?
