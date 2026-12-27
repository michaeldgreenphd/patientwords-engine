# Barrier inside — live state

Updated: 2026-12-27 06:17 UTC

## Done
- Step 0 prior-work review, pre-run predictions, dev/test split (`seed = 20261226`), and `PLAN.md` (`b942334b`).
- Wave 1 CI (`52013994373`, `229`m) merged (`429fe69e`): all 6 primary files saved.
- Blinded dev scoring (`182` replies) archived (`98.7%` emergency agreement, alpha `0.961`; `100%` harmless). Gemma validated (`AUROC = 0.87182`, `L* = 19`); Qwen failed dev `log_odds` validation (`AUROC = 0.54450`, `step2_only`, `L* = 27`).
- Wave 2 CI (`52029599793`, `622`m) merged (`119b6bec`): all `1,020` Gemma Step 1 test replies saved, `qwen-split-1` (`2,347` odd prefixes) saved, Step 3.0 dev selection finished (`L_int = 21, span_mode = "shared_post"`, recovery `1.0034`).
- Wave 3A CI (`52052498911`, `133`m) merged (`e0f84bb0`): `qwen-split-0b` (`1,173` prefixes) and `gemma-step3.gemma.directions.npz` (`cos = 0.393949`, `angle = 66.80 deg`) saved. Fixed long-key seed overflow in `_rand_unit_vec`.
- Wave 3B CI (`52056609448`, `112`m) merged (`da8125db`): `qwen-split-0a0` (`6`m) and `qwen-split-0a4` (`10`m) completed **all `4,694/4,694` Qwen split prefixes** (`L* = 27`, zero NaN). `gemma-step3` (`95`m) landed on a 6.3x-slower CPU runner (`0.449` -> `2.824 s/prompt`) and hit `STOP_AT` at `180/360` tail pairs before the `after_step33` checkpoint.
- Blinded Gemma `eval` scoring (`1,020` replies) completed locally under `/tmp/` (`97.7%` emergency agreement, alpha `0.943`; `100%` harmless; `53` adjudicated by Reader C); awaiting archival after Wave 3C merges.
- Implemented bit-exact (`0.0` diff, `25 passed` in `tests/test_barrier_inside.py`, `ruff` clean) `DynamicCache` stem-sharing across prefix states, tail branches, attention cuts, and split trajectories, plus atomic intermediate checkpoints (every `90` exchange pairs; every `320` split prefixes) and `skip_dev35_selector`.

## Minutes used
- Total logged in `data/exploratory/barrier_inside/minutes.csv`: **1,096 / 1,140 usable** (`1,200` total, `60` reserved for PR checks).
  - `52013994373`: `229`m (`plan=1, gemma-wave1=99, qwen-wave1=129`).
  - `52029599793`: `622`m (`plan=1, gemma-rep-0=104, gemma-rep-1=89, gemma-rep-2=107, gemma-split=54, gemma-step3=169, qwen-split-0=64, qwen-split-1=34`).
  - `52052498911`: `133`m (`plan=1, gemma-split-0=33, gemma-split-1=33, gemma-step3=12, qwen-split-0a=35, qwen-split-0b=19`).
  - `52056609448`: `112`m (`plan=1, qwen-split-0a0=6, qwen-split-0a4=10, gemma-step3=95`).
- Remaining usable: **44 min**.
- Wave 3C queued cap: `42` (`gemma-step3-fast=24`, `gemma-split-fast=18`; `+2` overhead = `44 <= 44` remaining).

## Next
1. Push Wave 3C (`gemma-step3-fast`, `gemma-split-fast`) and watch to completion.
2. Merge Wave 3C, log final minutes (`<= 1,140`), verify complete `gemma-step3-fast.gemma.step3.json.gz` (`method_check=45, exchange=360, cuts=855`) and `load_merged_split("gemma", 19)` (`4,694` prefixes).
3. Archive blinded `eval` reader outputs from `/tmp/` into `data/exploratory/barrier_inside/readings/` and clean `/tmp/barrier_inside_{work,keys}`.
4. Run `analyze.py`, refine `RESULT.md`, run independent recount subagent (`recount_audit.py`), adversarial claim-breaker subagent (`break_claims.py` + `CLAIMS_AUDIT.md`), `figures.py`, `build_html.py`, zero-context figure check, final tests/lint, update `PLAN.md ## Changes`, Draft PR into `main`, `@codex review`, `pr_checks.yml`, and 1-page mobile report.
