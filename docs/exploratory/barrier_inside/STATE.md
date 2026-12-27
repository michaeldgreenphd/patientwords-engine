# Barrier inside — live state

Updated: 2026-12-27 14:20 UTC

## Status: Complete (Draft PR #235 updated with follow-up revisions; no new model runs)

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
- Draft PR #235 opened against `main` (`ceee69ae`, never merged). Codex reviews addressed in `b38fc868` (single softcap fix), `c4590f47` (Reader C adjudication guard), and `b2d65566` (unvalidated `Place` prefix styling in `interactive.html`).
- `pr_checks.yml` run `52076222361` completed in `46 / 60` reserved PR minutes (`1,179 / 1,200` grand total minutes used; `21` total unspent).
- Follow-up presentation revision (`0` new runner minutes; `raw/`, `readings/`, and `run_request.json` untouched):
  1. Corrected one-sentence doctor summary (written test replies scored in Gemma 2 2B IT only; steady internal danger reading covers both Gemma 2 2B IT and Qwen3 4B).
  2. Made Gemma written replies the lead result in `RESULT.md` with 5-barrier `lacks`, `has`, and `75.6%` no-barrier-mentioned rates and 45-emergency 95% bootstrap CIs (`results.json` preserves every pre-existing field bit-for-bit).
  3. Redrew `lead_figure.{png,svg}` as 5 plain-label panels from that table and moved Qwen's word-by-word figure below it as `qwen_word_by_word.{png,svg}`.
  4. Added explicit opening-word caveat next to `98.7%` (`lacks`, `has`, `ordinary` all converged to `~0.44`; cutting preceding symptom words moved odds more: `-0.505` vs `-0.367`; not an explanation of written replies).
  5. Stated explicitly that Gemma's `Medical bill` opening-word score barely moved (`-0.02`), so inside tests do not explain the `26.7`-point drop in written replies.
  6. Added unpooled 5-barrier comparison with Llama 3.3 70B (draft PR #230), noting different emergencies, replies/message, token caps, and AI readers.
  7. Wrote (without executing) an 8-arm, word- and character-length-matched `Medical bill` whole-reply test plan for Gemma 2 2B IT (`max_new_tokens = 700`, `438` expected / `505` budgeted free runner minutes; `220` expected / `255` budgeted 1-reply fallback).

## Minutes used
- Study minutes logged in `data/exploratory/barrier_inside/minutes.csv`: **1,133 / 1,140 usable** (`1,200` total, `60` reserved for PR checks; `7` usable minutes unspent).
  - `52013994373`: `229`m (`plan=1, gemma-wave1=99, qwen-wave1=129`).
  - `52029599793`: `622`m (`plan=1, gemma-rep-0=104, gemma-rep-1=89, gemma-rep-2=107, gemma-split=54, gemma-step3=169, qwen-split-0=64, qwen-split-1=34`).
  - `52052498911`: `133`m (`plan=1, gemma-split-0=33, gemma-split-1=33, gemma-step3=12, qwen-split-0a=35, qwen-split-0b=19`).
  - `52056609448`: `112`m (`plan=1, qwen-split-0a0=6, qwen-split-0a4=10, gemma-step3=95`).
  - `52067822292`: `37`m (`plan=1, gemma-step3-fast=19, gemma-split-fast=17`).
- PR checks (`pr_checks.yml` `52076222361`): **`46 / 60` reserved** (`1,179 / 1,200` grand total; `0` new CI minutes spent on this follow-up).
- No further CI runs planned (`pr_checks.yml` not re-dispatched to stay within `1,200` total minutes).

## Next
- Owner review of updated Draft PR #235 (`gemini/barrier-inside`). Do not merge; keep draft.
