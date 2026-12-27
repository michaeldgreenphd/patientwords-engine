# Barrier inside — live state

Updated: 2026-12-27 03:45 UTC

## Done
- Step 0 prior-work review, pre-run predictions, dev/test split (`seed = 20261226`), and `PLAN.md` (`b942334b`).
- Wave 1 CI (`run_id = 52013994373`, `229` min) completed and merged (`429fe69e`): all 6 primary artifacts (`dev_replies`, `readings`, `states.npz` for Gemma and Qwen) saved.
- Blinded dev scoring (`182` replies) archived under `data/exploratory/barrier_inside/readings/` (`98.7%` emergency `care_now` agreement, alpha `0.961`; `100%` harmless `false_alarm`; 13 disagreements adjudicated by fresh tie-breaker C).
- Dev validation gates: Gemma `log_odds` AUROC = `0.87182 >= 0.75` (validated, `L* = 19` via dev-CV-MSE tie-breaker, Step 3 triggered); Qwen `log_odds` AUROC = `0.54450 < 0.75` (failed — `step2_only`, `L* = 27`).
- Wave 2 CI (`run_id = 52029599793`, `622` min) completed and merged (`119b6bec`):
  - All `1,020` Gemma Step 1 test replies saved (`gemma-rep-0`: `104`m, `gemma-rep-1`: `89`m, `gemma-rep-2`: `107`m).
  - `qwen-split-1` saved (`34`m, `2,347` odd prefixes at `L* = 27`).
  - `gemma-split` (`54`m) and `qwen-split-0` (`64`m) hit `STOP_AT`.
  - `gemma-step3` (`169`m) finished all 10 Step 3.0 dev configs (freezing `L_int = 21, span_mode = "shared_post"`, recovery `1.0034`) before hitting `STOP_AT` inside Step 3.1.
- Added bit-exact (`0.0` diff) `run_prefix_states_batch` / `run_tail_logodds_batch`, explicit `position_ids` in `read_with_blocks`, early `directions.npz` save, and length-sorted Step 3.5 batching; applied `analyze.py`, `figures.py`, and `build_html.py` polish fixes.

## Minutes used
- Total logged in `data/exploratory/barrier_inside/minutes.csv`: **851 / 1,140 usable** (`1,200` total, `60` reserved for PR checks).
  - `52013994373`: `229` min (`plan=1, gemma-wave1=99, qwen-wave1=129`).
  - `52029599793`: `622` min (`plan=1, gemma-rep-0=104, gemma-rep-1=89, gemma-rep-2=107, gemma-split=54, gemma-step3=169, qwen-split-0=64, qwen-split-1=34`).
- Remaining usable: **289 min**.
- Wave 3A queued cap: `225` (`+2` overhead = `227 <= 289` remaining); expected actual `~90–125` min.

## Next
1. Push Wave 3A (`gemma-split-0..1`, `qwen-split-0a/0b`, `gemma-step3` with frozen `L_int = 21, span_mode = "shared_post"`).
2. Merge Wave 3A outputs, log actual minutes, verify merged `4,694`-prefix splits for both models and inspect `gemma-step3` (`step31.passed`, `best_setting_dev`).
3. If `step31.passed` is `True` and `1140 - used >= 131`, dispatch Wave 3B (`gemma-step35-0..2`, `456` replies in 3 shards).
4. Blind-score all Gemma `eval` + `step35` replies together in one shuffled pool (`eval`).
5. Run `analyze.py`, independent recount subagent, adversarial claim-breaker subagent (incl. 200-draw null), `figures.py`, `build_html.py`, and zero-context figure check.
6. Final tests (`pytest`, `ruff`, `git diff --check`), Draft PR into `main`, `@codex review`, 1-page report.

## Open questions
- Will Gemma pass Step 3.1's method check? (Do not tune if it fails.)
- Does the 200-draw shuffled-sign null + `d_park` control sustain Gemma's `4/5` shared-direction transfer?
