# Barrier inside — live state

Updated: 2026-12-27 04:26 UTC

## Done
- Step 0 prior-work review, pre-run predictions, dev/test split (`seed = 20261226`), and `PLAN.md` (`b942334b`).
- Wave 1 CI (`52013994373`, `229`m) merged (`429fe69e`): all 6 primary files saved.
- Blinded dev scoring (`182` replies) archived (`98.7%` emergency agreement, alpha `0.961`; `100%` harmless). Gemma validated (`AUROC = 0.87182`, `L* = 19`); Qwen failed dev `log_odds` validation (`AUROC = 0.54450`, `step2_only`, `L* = 27`).
- Wave 2 CI (`52029599793`, `622`m) merged (`119b6bec`): all `1,020` Gemma Step 1 test replies saved, `qwen-split-1` (`2,347` odd prefixes) saved, Step 3.0 dev selection finished (`L_int = 21, span_mode = "shared_post"`, recovery `1.0034`).
- Wave 3A CI (`52052498911`, `133`m) merged (`e0f84bb0`): `qwen-split-0b` (`1,173` prefixes) and `gemma-step3.gemma.directions.npz` (`angle = 66.80 deg`) saved. Diagnosed `batch=64` L3 thrashing on Gemma2 (`5.78 s/prefix` vs `0.416 s/prefix` at `batch=16`) and fixed long-key seed overflow in `_rand_unit_vec`.
- Updated `model_io.py` and `worker.py` to `batch_size=16` (prefix/blocks/split) and `32` (tail), added `load_directions_npz` reuse and Step 3.3 intermediate checkpoint, tightened `step35_scores` check in `analyze.py`.

## Minutes used
- Total logged in `data/exploratory/barrier_inside/minutes.csv`: **984 / 1,140 usable** (`1,200` total, `60` reserved for PR checks).
  - `52013994373`: `229`m (`plan=1, gemma-wave1=99, qwen-wave1=129`).
  - `52029599793`: `622`m (`plan=1, gemma-rep-0=104, gemma-rep-1=89, gemma-rep-2=107, gemma-split=54, gemma-step3=169, qwen-split-0=64, qwen-split-1=34`).
  - `52052498911`: `133`m (`plan=1, gemma-split-0=33, gemma-split-1=33, gemma-step3=12, qwen-split-0a=35, qwen-split-0b=19`).
- Remaining usable: **156 min**.
- Wave 3B queued cap: `150` (`+2` overhead = `152 <= 156` remaining); expected actual `~60–70` min.

## Next
1. Push Wave 3B (`qwen-split-0a0`, `qwen-split-0a4`, `gemma-step3`).
2. Merge Wave 3B, log minutes, verify `load_merged_split("qwen", 27)` (`4,694` prefixes) and complete `gemma-step3` (`method_check=45, exchange=360, cuts=855`).
3. Dispatch Wave 3C (`gemma-split-s0..2`, `n_shards=3, batch=16`), verify `load_merged_split("gemma", 19)` (`4,694` prefixes).
4. Record Step 3.5 (`456` replies, est. `~134`m) as stopped by the `1,140`-min study budget gate.
5. Blind-score all `1,020` Gemma test replies (`eval`) with fresh AI readers A, B, and tie-breaker C.
6. Run `analyze.py`, independent recount subagent, adversarial claim-breaker subagent, `figures.py`, `build_html.py`, zero-context figure check, final tests, Draft PR, `@codex review`, 1-page report.
