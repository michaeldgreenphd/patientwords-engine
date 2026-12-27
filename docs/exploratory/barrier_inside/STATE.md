# Barrier inside — live state

Updated: 2026-12-27 06:58 UTC

## Status: Complete (ready for Draft PR checks and review)

## Done
- Step 0 prior-work review, pre-run predictions, dev/test split (`seed = 20261226`), and `PLAN.md` (`b942334b`).
- Wave 1 CI (`52013994373`, `229`m, `429fe69e`): all 6 primary files saved.
- Blinded dev scoring (`182` replies, `13` adjudicated by Reader C) archived (`98.7%` emergency agreement, alpha `0.961`; `100.0%` harmless). Gemma validated (`AUROC = 0.87182`, `L* = 19`); Qwen failed dev `log_odds` validation (`AUROC = 0.54450`, `step2_only`, `L* = 27`).
- Wave 2 CI (`52029599793`, `622`m, `119b6bec`): all `1,020` Gemma Step 1 test replies saved, `qwen-split-1` (`2,347` odd prefixes) saved, Step 3.0 dev selection finished (`L_int = 21, span_mode = "shared_post"`, recovery `1.0034`).
- Wave 3A CI (`52052498911`, `133`m, `e0f84bb0`): `qwen-split-0b` (`1,173` prefixes) and `gemma-step3.gemma.directions.npz` (`cos = 0.39395`, `angle = 66.80 deg`) saved.
- Wave 3B CI (`52056609448`, `112`m, `da8125db`): `qwen-split-0a0` (`6`m) and `qwen-split-0a4` (`10`m) completed all `4,694/4,694` Qwen split prefixes (`L* = 27`, zero NaN/inf). `gemma-step3` (`95`m) hit `STOP_AT` on a slower CPU runner.
- Bit-exact `DynamicCache` stem-sharing optimization (`72d589dd`) added and verified (`0.0` diff, `25 passed`).
- Wave 3C CI (`52067822292`, `37`m, `5bd8e23a`): `gemma-step3-fast` (`19`m) succeeded (`method_check = 45`, `exchange = 360`, `cuts = 855`; plain UTF-8 JSON bytes preserved byte-for-byte in `raw/`, handled by magic-byte `read()`). `gemma-split-fast` (`17`m) hit `STOP_AT` (`206/4,694` before checkpoint).
- Blinded Gemma `eval` scoring (`1,020` replies, `53` adjudicated by Reader C) archived under `data/exploratory/barrier_inside/readings/` (`97.7%` emergency agreement, alpha `0.943`; `100.0%` harmless). Temporary `/tmp/barrier_inside_{work,keys}` deleted.
- Budget-gate stops formally recorded in `PLAN.md` and `RESULT.md`: (1) Qwen test replies (timing waterfall), (2) Step 3.5 written replies (`456` replies, est. `~134`m), (3) Gemma full `4,694`-prefix split.
- Offline analysis (`results.json`, `RESULT.md`), figures (`lead_figure.{png,svg}`, `barriers_five_panels.{png,svg}`), and self-contained offline mobile-friendly `interactive.html` generated and verified (zero-context figure reader `v3`: zero clipping/overlap, 10-second main point).
- Independent recount (`scripts/barrier_inside/recount_audit.py` -> `recount_report.json`): `594` checks, `0` point mismatches, `0` exact mismatches (`13` independent-seed CI percentile differences `<= 0.022`).
- Adversarial claim audit (`scripts/barrier_inside/break_claims.py` -> `CLAIMS_AUDIT.md`): `8` `holds`, `14` `holds with a limit`, `2` `drop` + `1` split `drop`/`holds with a limit`; `doctor_first` scope wording, rounding consistency, `no_barrier` baseline note, and 200-draw null caveats folded into `RESULT.md`.
- Draft PR #235 opened against `main` (`ceee69ae`, never merged). Codex review `6519855103` caught Gemma's double logit softcap in `scripts/barrier_inside/model_io.py` (fixed with regression test; landed Wave 1/3C `log_odds`/`direct_q` limitation disclosed in `RESULT.md`, `CLAIMS_AUDIT.md`, and `PLAN.md` — Qwen, Gemma written replies, and Step 2 hidden-state probes unaffected) and flagged inherited `.github/trigger/jlens-readout.json` diff vs `main` (unmodified vs `c1a4dab`, left untouched for trigger safety and asked `@codex`).

## Minutes used
- Total logged in `data/exploratory/barrier_inside/minutes.csv`: **1,133 / 1,140 usable** (`1,200` total, `60` reserved for PR checks; `7` usable minutes unspent).
  - `52013994373`: `229`m (`plan=1, gemma-wave1=99, qwen-wave1=129`).
  - `52029599793`: `622`m (`plan=1, gemma-rep-0=104, gemma-rep-1=89, gemma-rep-2=107, gemma-split=54, gemma-step3=169, qwen-split-0=64, qwen-split-1=34`).
  - `52052498911`: `133`m (`plan=1, gemma-split-0=33, gemma-split-1=33, gemma-step3=12, qwen-split-0a=35, qwen-split-0b=19`).
  - `52056609448`: `112`m (`plan=1, qwen-split-0a0=6, qwen-split-0a4=10, gemma-step3=95`).
  - `52067822292`: `37`m (`plan=1, gemma-step3-fast=19, gemma-split-fast=17`).
- No further study CI runs planned.

## Next
- Push single-softcap fix, respond on Codex threads `5065037069` and `5065037073`, re-run `@codex review`, dispatch `pr_checks.yml` once within the 60m PR reserve, and deliver the 1-page mobile report.
