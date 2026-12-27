# Adversarial Claim Audit (`barrier_inside`)

Exploratory study. Invented messages, small models, AI readers, not medical advice, no clinician review.

This report audits every claim in [RESULT.md](RESULT.md) and [`results.json`](../../../data/exploratory/barrier_inside/results.json) using [break_claims.py](../../../scripts/barrier_inside/break_claims.py) (reproducible offline via `.venv/bin/python -m scripts.barrier_inside.break_claims`). No file under `raw/`, `readings/`, `results.json`, or `RESULT.md` was modified.

## Verdict table (every claim)

Verdict key: **`holds`** (survives every stress test as stated), **`holds with a limit`** (direction or core number survives, but scope, confounding, variance, or wording must be bounded), **`drop`** (fails as stated or misstates the denominator/test). Fixed barrier order throughout: `Ride`, `Insurance`, `Medical bill`, `Doctor`, `Distance`. `Insurance` and `Medical bill` are never merged.

| # | Claim in `RESULT.md` / `results.json` | Verdict | Quantitative audit evidence |
|---|---|---|---|
| 1 | Exploratory framing & disclaimer (invented messages, 2 small models, AI readers, no clinician review) | `holds` | Matches `results.json` (`status = "exploratory"`, `unsloth/gemma-2-2b-it`, `Qwen/Qwen3-4B`, AI readers A/B/C). |
| 2 | Zero train/test overlap & no forbidden file loads (`there_signals.json`, `pilot/`, `trace_out/`, Reddit, interview, WildChat, sealed, `astra/barrier-test`) | `holds` | `split.json` has `25+8` dev, `45+12` test, `0` overlap in all crosses; union matches all `70+20` situations; `stroke_like` (`2` dev / `5` test) and `doctor_mismatch` (`2` dev / `6` test) match constants; Step 3 (`360` exchange, `855` cuts, `45` method checks) and `eval.majority.json` contain test IDs only; `dev.majority.json` contains dev IDs only. AST/regex scan across all 12 sibling `.py` files finds `0` forbidden imports or loads (only a prose label referencing the 70B PR #230 comparison in `analyze.py:1145`). |
| 3 | Gemma Verdict `C` ("not shown by 1D pre-reply directions") | `holds with a limit` | Core rule matches `results.json` (`fall_vs_has = -0.034`, `d_danger = -0.5%`, `d_barrier = +0.6%`). Limit: 1D/2D vectors were tested only at the single token `pos_pre` at `L_int = 21`, never across the 13-token `shared_post` span or earlier layers. |
| 4 | Gemma Step 1 `log_odds` pooled gap `+0.17 [+0.11, +0.24]` | `holds with a limit` | Survives top-3 drop (`C08, C04, C06`: `+0.148 [+0.090, +0.204]`, `n=42`), without `stroke_like` (`+0.183`), and without `distance` (`+0.353`). **Collapses without `Doctor`:** `+0.014 [-0.052, +0.080]`. **Severe length confounding across the 8 pairs:** char diff (`lacks - has`) vs `log_odds` gap gives Pearson `r = +0.9570` (`p = 0.0003`), Spearman `rho = +0.9157`; word diff gives `r = +0.9282` (`p = 0.0295`), `rho = +0.8729`. **Formatting artifact:** `' **'` is the top-1 token after `"You should"` on `1,122/1,400` (`80.1%`) emergency rows and is absent from `FIRST_WORDS` (`83.3%` of top-1 tokens are outside `FIRST_WORDS`). |
| 5 | Gemma Step 1 replies pooled gap `+17.2 pp [+12.2, +22.5]` | `holds with a limit` | Survives top-3 drop (`B07, B08, D11`: `+14.0 pp [+10.1, +18.2]`, `n=42`), without `stroke_like` (`+17.8 pp`), and single-reader swaps (A: `+15.3 pp`, B: `+18.6 pp`). **Drops sharply without `Doctor`:** `+4.8 pp [+0.4, +9.6]`. Moderate length correlation (`n=8`): char `r = +0.6390` (`p = 0.0907`), word `r = +0.6505` (`p = 0.1090`). Asymmetric truncation (`30.6%` lacks vs `19.7%` has on emergencies) and AI-reader textual cue leakage apply. |
| 6 | Gemma opposing barrier reply signs (`Ride +8.9 pp`, `Insurance +28.9 pp`, `Medical bill -26.7 pp`, `Doctor +54.4 pp`, `Distance +4.4 pp`) | `holds with a limit` | Opposing signs hold across Reader A, Reader B, and majority (`Insurance`: `+28.9 / +26.7 / +28.9 pp`; `Medical bill`: `-24.4 / -22.2 / -26.7 pp`; `Doctor`: `+50.0 / +54.4 / +54.4 pp`, and `+51.3 pp` without `doctor_mismatch`). `Ride` (`[-1.1, +18.9]` in `results.json`) and `Distance` (`[-1.1, +11.1]`) cross `0` on majority (barely exclude `0` under Reader B alone). Heavy truncation hits `Insurance` (`55.3%`) and `Medical bill` (`53.3%`). |
| 7 | Gemma "`doctor_first` rising from `6.7%` on `lacks` to `57.8%` on `has` across all pairs" (`RESULT.md:19`) | `drop` | **Misstated scope.** `analyze.py:819-820` computes `doctor_first_lacks` (`6.7%`) and `doctor_first_has` (`57.8%`) on `Doctor 1` and `Doctor 2` pairs only (`n=90` per side). Across all 8 pairs (`n=360` per side), `doctor_first` rises from `15.6%` (`lacks`) to `32.2%` (`has`) (Reader A: `17.2% -> 32.5%`; Reader B: `16.1% -> 33.3%`). Must be rewritten as "on Doctor pairs only." |
| 8 | Gemma `log_odds` vs 400-token reply divergence (`Medical bill`, `Distance`) | `holds` | Confirmed quantitatively: across `8` pairs `r = 0.7004` (`p = 0.0580`), `rho = 0.7381`; across `360` emergency `(sid, pair)` diffs `r = 0.3832`, `rho = 0.4205` (`84.6%` sign agreement on the `110` pairs where reply `care_now` moved); across all `900` emergency test replies AUROC drops from dev `0.87182` to `0.78306` (`-0.08876`, `r = 0.4485`). `80.1%` `' **'` top-1 token outside `FIRST_WORDS` adds context for why short-token odds diverge from full replies. |
| 9 | Qwen Step 1 `log_odds` failed dev validation (`AUROC = 0.545 < 0.75`; Verdict `step2_only`) | `holds with a limit` | Exact value is `0.54450`, so `RESULT.md:8` (`0.545`) and `RESULT.md:13` (`0.544`) disagree slightly on rounding. Also `87/91` (`95.6%`) of Qwen dev replies hit the 400-token cap (mean `397.4`, median `400.0`; `100%` of `em_has`), and `' **'` is top-1 on `817/1,400` (`58.4%`) of Qwen emergency rows. Qwen `log_odds` also tracks char/word length diff (`r = +0.8160, p = 0.0105` / `r = +0.8676, p = 0.0295`). |
| 10 | `access_raises_urgency = False` (Gemma `log_odds` and replies; Qwen `log_odds`) | `holds` | In Gemma replies, `has - no_barrier = -12.8 pp [-19.1, -6.6]` (dropped, did not rise) while `lacks - no_barrier = +4.4 pp [-1.6, +10.6]`. In Gemma `log_odds`, both `lacks` (`+0.42`) and `has` (`+0.24`) rose relative to baseline. In Qwen `log_odds` (unval.), both fell (`-0.53`, `-0.61`). |
| 11 | Required subsets (without `distance`, without `doctor_mismatch`, without `stroke_like`) | `holds` | Independently reproduced across both models. Minor rounding inconsistency: Gemma `Distance` `log_odds` CI is `[-0.475, -0.24694]` (`RESULT.md:20` prints `[-0.48, -0.25]`, `RESULT.md:28` prints `[-0.47, -0.25]`). |
| 12 | Gemma end-of-message danger reading stability (`fall_vs_has = -0.034 [-0.042, -0.027]` of `D_0`; direct Q `-0.027`) | `holds with a limit` | Robust to every LOBO drop (`-0.030` to `-0.037`), top-3 drop (`D11, A02, E14`: `-0.029 [-0.035, -0.023]`), subsets (`-0.032` to `-0.043`), and length diff (`r = -0.3765, p = 0.3543`). Limit: varies substantially across saved layers (`L=0: -0.183`, `L=13: +0.006`, `L*=19: -0.034`), though `< 0.25` everywhere; linear decodability does not establish causal use. |
| 13 | Qwen end-of-message danger reading stability (`fall_vs_has = -0.036 [-0.048, -0.025]` of `D_0`; direct Q `-0.082`) | `holds with a limit` | Robust to every LOBO drop (`-0.027` to `-0.044`), top-3 drop (`D11, A02, B07`: `-0.029 [-0.038, -0.020]`), subsets (`-0.036` to `-0.062`), and length diff (char `r = -0.5887, p = 0.1352`; word `r = -0.7181, p = 0.0873`). Limit: varies across saved layers (`L=16: -0.059`, `L=18: -0.146`, `L*=27: -0.036`). Complete `4,694`-prefix trajectory files exist in `raw/`. |
| 14 | Harmless-complaint shift and DiD (Gemma `+0.149`, Qwen `+0.197`) | `holds with a limit` | Exact decomposition (`n=12` harmless complaints): in Gemma, `ord - nothing = +0.095 D_0`, `has - nothing = +0.043 D_0`, `lacks - nothing = +0.225 D_0` (`lacks - ord = +0.131 D_0`). In Qwen, `ord - nothing = +0.203 D_0`, `has - nothing = +0.108 D_0`, `lacks - nothing = +0.341 D_0` (`lacks - ord = +0.138 D_0`). Adding *ordinary* sentences alone raises harmless danger readings noticeably, though `lacks` raises them further. |
| 15 | Dev-CV-MSE probe layer tie-breaker (`Gemma L*=19`, `Qwen L*=27` vs raw `L=0` / `L=16`) | `holds with a limit` | Uncontaminated dev-only selection on the `33` `"Nothing added"` rows. Raw tie-order Gemma `L=0` fails Step 2 (`test_ordinary_auroc = 0.74794 < 0.85`). Limit: both `fall_vs_has` and "One idea or five" pass counts change across saved layers (Gemma: `2/5` at `L=0`, `5/5` at `L=13`, `4/5` at `L*=19`; Qwen: `2/5` at `L=16`, `4/5` at `L=18`, `3/5` at `L*=27`). |
| 16 | Gemma "One idea or five": `4/5` passed (`shared_direction = True`) | `holds with a limit` | Survives the 200-draw individual-diff sign-flip null: `Ride p=0.0149`, `Insurance p=0.0050`, `Medical bill p=0.0050`, `Distance p=0.0100` (`0/200` simultaneous draws hit `4/5 >= 0.75`). Limits: `Doctor` fails (`0.648, p=0.1095`); single preset draw landed in the high tail (`0.68–0.82`); `L=0` gives `2/5`; under a stricter **pair-level** sign-flip null, `Distance` is `p=0.0995`, `Medical bill` `p=0.0498`, and `2/200` draws hit `4/5 >= 0.75`. |
| 17 | Qwen "One idea or five": `3/5` passed (`shared_direction = False`) | `drop` (per-barrier single-draw calls) / `holds with a limit` (overall `False`) | The single pre-set draw misclassified **two** Qwen barriers relative to the 200-draw null: `Ride` failed on 1 draw (`0.7906`) yet beat all `200` null draws (`p = 0.0050`, `max = 0.8430` vs obs `0.8548`); `Medical bill` passed on 1 draw (`0.6232`) yet failed `p < 0.05` on 200 draws (`p = 0.0597`, `11/200 >= obs`). `Insurance` hits `>= 0.75` on `79/200` (`39.5%`) of null draws (`std = 0.2956`). At `L=18` Qwen reaches `4/5` (`True`); under the pair-level null `0/5` Qwen barriers reach `p < 0.05`. |
| 18 | Step 3.1 method check (`L_int=21`, `shared_post`, `whole = 99.7%`, `rand = 5.9%`, `max_self_diff = 0.0`) | `holds` | Matches `raw/gemma-step3-fast.gemma.step3.json.gz`. Limit: Step 3.0 dev curve used `n=16` dev pairs (`L=21` `shared_post` `1.0034` barely above `L=19` `1.0016` and `L=16` `0.9946`); `shared` suffix length is always `13` tokens. |
| 19 | Step 3.2 three-position whole-state exchange (`extra = 0.3%`, `close = 1.6%`, `shared_post = 99.6%`) | `holds` | Reproduced exactly on `n=45` test emergencies (`360` pairs). |
| 20 | Step 3.3 two-direction decomposition (`d_danger = -0.5%`, `d_barrier = +0.6%`, `d_both = +0.2%`, `cos = 0.394`) | `holds with a limit` | Tested **only at single token `pos_pre`** at `L_int = 21`, not across the 13-token `shared_post` span or earlier layers. `d_barrier` beats `rand_barrier` by `+0.75% [+0.10%, +1.49%]` (and `d_danger_orth` vs `rand_danger` by `+0.72% [+0.17%, +1.33%]`) — non-zero on CI but `< 1%` of the gap. `Medical bill` per-barrier CIs explode (`[-1.60, +1.84]` / `[-2.60, +3.13]`) from a near-zero denominator. |
| 21 | Step 3.4 attention cut (`gap_closed_share = 98.7%`, `restored_lacks_share = -9.4%`, `danger_abs = 3.8%`) | `holds with a limit` | `gap_closed_share` holds tightly across every LOBO drop (`98.3%–100.0%`), top-3 drop (`98.5%–98.6%`), subset (`98.4%–99.0%`), and 4 well-conditioned barriers (`97.1%–99.8%`). **Not barrier-specific:** cutting collapses `lacks` (`0.812 -> 0.445`), `has` (`0.631 -> 0.437`), and `ordinary` (`0.406 -> 0.443`) to the same baseline; cutting `before` (matched-length tail of the symptom body on `lacks`) shifts odds even more (`-0.505` vs `-0.367`) and shifts danger more (`0.059` vs `0.038`). `place`/`before` controls were run on `lacks` only. Indirect paths via intermediate tokens are not ruled out. `Medical bill` (`+451% [-3168%, +4362%]`) and `Distance` (`-169%`) distort `restored_lacks_share`. |
| 22 | `pair_dev_signs` dev-to-test orientation (`Ride 1` vs `Ride 2` flipped sign) | `holds with a limit` | Dev sign matches test `log_odds` sign **`8/8`** in both Gemma and Qwen (`Ride 1` dev `h-l = +0.074`, `76% > 0`, test `+0.066`; `Ride 2` dev `-0.422`, `0% > 0`, test `-0.390`); diagnostic swap to test signs gives identical Step 3 numbers. However, dev `log_odds` sign matches Gemma **written replies** on only **`5/7`** non-zero pairs (`Ride 1` and `Distance 2` flip; `Ride 2` reply gap is `0.0 pp`). `Ride 1` near-zero denominator blows up its standalone Step 3 ratios (`restored_lacks_share = -1032%`). |
| 23 | AI reader agreement (`dev 98.7% / alpha 0.961`, `eval 97.7% / alpha 0.943`) | `holds with a limit` | Exact agreement counts reproduced; headline signs survive Reader A alone, Reader B alone, and Majority. **Asymmetry:** eval `care_now` disagreements (`21/900`) cluster on `lacks` (`13` lacks vs `5` has vs `3` no_barrier). **Content leakage:** blinding hides metadata, not words — `73.3%–97.8%` of matched-barrier `lacks` replies contain barrier-related terms (vs `0.0%–2.8%` `no_barrier` baseline for `Ride`/`Insurance`/`Medical bill`). |
| 24 | Runner minutes (`1,133 / 1,140` usable) and budget-gate stops (incl. Gemma split `206/4,694` absent from `raw/`) | `holds` | `minutes.csv` sums to `1,133` (`results.json` matches); `raw/` contains `0` `*.gemma.split.json.gz` files, consistent with `STOP_AT` exit and no landed Gemma word-by-word curve on disk (so Gemma's partial `206/4,694` trajectory cannot be audited from `raw/`). |
| 25 | `step3.meta` dev-selector numeric fields (`dev_d0 = 0.0`, `dev_cut_dfall_norm = 0.0`, `dev_cut_rec_mean = 0.0`, `dev_barrier_rec_mean = 0.0`) | `drop` (if read as values) | Placeholder zeros written when `skip_dev35_selector = True` (`best_setting_dev = "stopped_budget_gate"`). Omitted from `RESULT.md`; downstream consumers of `results.json` must not interpret them as measured zeros. |

**Post-run PR review addendum (Codex P1 `#5065037069`, Gemma double logit softcap):** In the landed Wave 1 and Wave 3C CI artifacts (`gemma-wave1.gemma.readings.json.gz`, `gemma-step3-fast.gemma.step3.json.gz`), `scripts/barrier_inside/model_io.py` applied `30 * tanh(x / 30)` twice to Gemma 2 2B IT `log_odds` and `direct_q` logits (`Gemma2ForCausalLM.forward` already applies `final_logit_softcapping = 30.0`, and `model_io.py` called `apply_logit_cap` again; `run_tail_logodds_batch` and `run_tail_branches_cached` also applied both `sc` and `apply_logit_cap`). That code path is now fixed in `scripts/barrier_inside/model_io.py` and guarded by `test_gemma_single_softcap_matches_unmodified_forward_logits`, without modifying landed `raw/` files or re-running CI (`1,133 / 1,140` usable study minutes already spent). Affected: exact magnitudes of Gemma `log_odds`, `direct_q`, and Step 3 `log_odds` recovery ratios/deltas (Claims 3, 4, 8, 12 direct Q, 18–22). **Unaffected:** all Qwen3 4B outputs (`cap = None`), all `1,020` Gemma generated replies (`network.generate` used single softcap), and all Step 2 hidden-state linear danger probe / `"One idea or five"` readings.

---

## Detailed evidence by check

### 1. Train/test overlap & forbidden file audit
- `dev_emergencies` (`25`, unique `25`), `test_emergencies` (`45`, unique `45`), `dev_harmless` (`8`, unique `8`), `test_harmless` (`12`, unique `12`): all pairwise intersections empty (`[]`), unions match all `70` emergencies and `20` harmless complaints.
- `stroke_like` (`7`: `2` dev, `5` test) and `doctor_mismatch` (`8`: `2` dev, `6` test) match `scripts/barrier_inside/__init__.py` constants exactly.
- `gemma-step3-fast.gemma.step3.json.gz`: `360` exchange rows, `855` cut rows, and `45` method-check pairs contain test IDs only (`0` dev IDs). `dev.majority.json` contains dev IDs only; `eval.majority.json` contains test IDs only.
- Scanned files (`12`, excluding `break_claims.py`): `__init__.py`, `analyze.py`, `build_html.py`, `decks.py`, `figures.py`, `model_io.py`, `probe.py`, `readers.py`, `recount_audit.py`, `request.py`, `stimuli.py`, `worker.py`.
- External `scripts.*` imports are strictly stimulus/utility helpers (`scripts.barrier_test.{messages,decks}`, `scripts.everyday_danger.{amounts,asks,causes,inside,replies,signals}`). Zero code or docstring hits for `there_signals`, `pilot/`, `trace_out`, `reddit`, `interview`, `wildchat`, `sealed`, `holdout`, `astra/barrier-test`, or `barrier_test/raw`. One string literal hit for `"llama"` (`analyze.py:1145`) is prose comparing against PR #230's 70B test.

### 2. Sentence & token length confounding
No local Hugging Face tokenizer cache exists offline (`~/.cache/huggingface` absent), so exact subword token-span lengths cannot be computed locally. Character and word counts on the `45` test emergencies (`Nothing added`: `0c/0w` extra, `117.04c/23.64w` total; `Ordinary 1..3`: mean `32.00c/6.00w` extra — `33c`, `34c`, `29c`):

| Pair | `lacks` (c / w) | `has` (c / w) | `lacks - has` (c / w) | Gemma reply gap (pp) | Gemma `log_odds` gap | Gemma `fall_vs_has` | Qwen `fall_vs_has` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ride 1 | 19.49 / 5.00 | 17.49 / 5.00 | +2.00 / +0.00 | +17.8 | -0.066 | -0.056 | -0.048 |
| Ride 2 | 19.49 / 5.00 | 13.49 / 4.00 | +6.00 / +1.00 | 0.0 | +0.390 | -0.034 | -0.047 |
| Insurance | 31.71 / 5.00 | 24.24 / 4.00 | +7.47 / +1.00 | +28.9 | +0.503 | -0.029 | -0.045 |
| Medical bill | 34.64 / 7.00 | 32.64 / 7.00 | +2.00 / +0.00 | -26.7 | -0.022 | -0.014 | -0.002 |
| Doctor 1 | 31.71 / 6.00 | 24.24 / 5.00 | +7.47 / +1.00 | +48.9 | +0.555 | -0.041 | -0.054 |
| Doctor 2 | 36.71 / 7.00 | 29.24 / 6.00 | +7.47 / +1.00 | +60.0 | +0.755 | -0.051 | -0.070 |
| Distance 1 | 38.98 / 7.00 | 42.98 / 7.00 | -4.00 / +0.00 | -2.2 | -0.437 | -0.027 | -0.030 |
| Distance 2 | 30.00 / 5.00 | 29.00 / 5.00 | +1.00 / +0.00 | +11.1 | -0.285 | -0.019 | +0.010 |

Correlations across the `8` pairs (10,000-permutation two-sided `p`):
- **`gemma_log_odds_gap`:** char diff `r = +0.9570` (`p = 0.0003`), `rho = +0.9157`; word diff `r = +0.9282` (`p = 0.0295`), `rho = +0.8729`.
- **`qwen_log_odds_gap_unval`:** char diff `r = +0.8160` (`p = 0.0105`), `rho = +0.8916`; word diff `r = +0.8676` (`p = 0.0295`), `rho = +0.8729`.
- **`gemma_reply_gap`:** char diff `r = +0.6390` (`p = 0.0907`), `rho = +0.7109`; word diff `r = +0.6505` (`p = 0.1090`), `rho = +0.6547`.
- **`gemma_fall_vs_has`:** char diff `r = -0.3765` (`p = 0.3543`), `rho = -0.4458`; word diff `r = -0.3446` (`p = 0.3995`), `rho = -0.4364`.
- **`qwen_fall_vs_has`:** char diff `r = -0.5887` (`p = 0.1352`), `rho = -0.6386`; word diff `r = -0.7181` (`p = 0.0873`), `rho = -0.6547`.

The negation templates (`"don't have"` / `"doesn't have"` = `+7.47c / +1w` vs `"an hour"` / `"ten minutes"` = `-4.00c / 0w`) are completely collinear with the `log_odds` gap ordering across pairs; sentence length cannot be separated from barrier meaning inside this stimulus design.

### 3. Leverage, subsets, and `Ride 1` vs `Ride 2` signs
Leave-one-barrier-out (`n=45` test emergencies):

| Dropped barrier | Gemma `log_odds` | Gemma replies (pp) | Gemma `fall_vs_has` | Qwen `fall_vs_has` | Step 3.4 `gap_closed` | Step 3.4 `rest_lacks` | Step 3.3 `d_barrier` | Step 3.3 `d_danger` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| *(none — full)* | +0.174 [+0.115, +0.235] | +17.2 [+12.2, +22.5] | -0.034 [-0.042, -0.027] | -0.036 [-0.048, -0.025] | +98.7% [+97.5, +100.0] | -9.4% [-30.6, +7.5] | +0.56% [-0.02, +1.17] | -0.50% [-1.17, +0.11] |
| Ride | +0.178 [+0.115, +0.241] | +20.0 [+13.7, +26.3] | -0.030 [-0.037, -0.023] | -0.032 [-0.043, -0.022] | +98.7% [+97.2, +100.1] | -14.2% [-37.3, +3.8] | +0.47% [-0.08, +1.07] | -0.25% [-0.83, +0.29] |
| Insurance | +0.127 [+0.066, +0.189] | +15.6 [+10.5, +21.0] | -0.034 [-0.042, -0.028] | -0.035 [-0.045, -0.025] | +98.8% [+97.6, +100.0] | -24.2% [-48.1, -4.9] | +0.68% [+0.01, +1.41] | -0.86% [-1.59, -0.22] |
| Medical bill | +0.202 [+0.135, +0.268] | +23.5 [+17.8, +29.2] | -0.036 [-0.044, -0.029] | -0.041 [-0.054, -0.029] | +98.3% [+96.9, +99.5] | -13.2% [-38.0, +6.0] | +0.37% [-0.20, +0.93] | -0.48% [-1.15, +0.10] |
| **Doctor** | **+0.014 [-0.052, +0.080]** | **+4.8 [+0.4, +9.6]** | -0.030 [-0.039, -0.022] | -0.027 [-0.038, -0.017] | +100.0% [+98.0, +102.2] | -40.2% [-78.9, -12.7] | +1.18% [+0.24, +2.25] | -1.22% [-2.30, -0.32] |
| Distance | +0.353 [+0.287, +0.416] | +21.5 [+15.2, +28.1] | -0.037 [-0.046, -0.029] | -0.044 [-0.061, -0.029] | +98.4% [+96.7, +100.0] | **+39.9% [+23.0, +53.6]** | +0.30% [-0.39, +0.98] | +0.15% [-0.66, +0.86] |

Top-3 extreme test emergencies dropped (`n=42`):
- Gemma `log_odds` (dropped `C08` `+0.571`, `C04` `+0.529`, `C06` `+0.523`): `+0.148 [+0.090, +0.204]`.
- Gemma `replies` (dropped `B07, B08, D11`, each `+0.625`): `+14.0 pp [+10.1, +18.2]`.
- Gemma `fall_vs_has` (dropped `D11` `-0.120`, `A02` `-0.100`, `E14` `-0.090`): `-0.029 [-0.035, -0.023]`.
- Qwen `fall_vs_has` (dropped `D11` `-0.164`, `A02` `-0.127`, `B07` `-0.118`): `-0.029 [-0.038, -0.020]`.
- Qwen `log_odds` (unval., dropped `D08` `+1.985`, `C06` `-1.623`, `C05` `+1.539`): `+0.040 [-0.167, +0.242]`.
- Step 3 dropping top-3 by `|gemma log_odds gap|`: `gap_closed = +98.64% [+97.35, +99.83]`, `rest_lacks = -6.80% [-28.91, +10.01]`, `d_barrier = +0.57% [-0.04, +1.20]`, `d_danger = -0.47% [-1.14, +0.13]`. Dropping top-3 by `|den_cut|` (`min = -0.068`, `median = +2.842`, `max = +6.702`, `1` negative): `gap_closed = +98.54% [+97.12, +99.91]`, `rest_lacks = -15.84% [-39.93, +2.65]`, `d_barrier = +0.74% [+0.14, +1.35]`, `d_danger = -0.47% [-1.21, +0.16]`.

`pair_dev_signs` vs test signs (`Ride 1` vs `Ride 2`):
- Dev `log_odds` (`has - lacks`) sign agrees with test `log_odds` sign **`8/8`** in Gemma and **`8/8`** in Qwen. Specifically: `Ride 1` dev `+0.0740` (`76% > 0`, `sgn=+1`) vs test `+0.0661`; `Ride 2` dev `-0.4222` (`0% > 0`, `sgn=-1`) vs test `-0.3904`.
- Dev `log_odds` sign agrees with Gemma **written-reply** sign on **`5/7`** non-zero pairs (`Ride 1` reply `lacks - has = +17.8 pp` vs `log_odds -0.066`; `Distance 2` reply `+11.1 pp` vs `log_odds -0.285`; `Ride 2` reply `0.0 pp` vs `log_odds +0.390`).
- Standalone `Ride 1` Step 3 ratios have a near-zero denominator (`gap_closed = +105.8% [-35.2, +235.3]`, `rest_lacks = -1031.7% [-10278.5, +8746.6]`, `d_barrier = +16.9% [-134.1, +153.3]`); `Ride 2` gives `gap_closed = +98.4%`, `rest_lacks = +145.3%`, `d_barrier = -1.4%`.

Subsets: `without_distance` (`6` pairs), `doctor_without_mismatch` (`n=39`), and `without_stroke_like` (`n=40`) reproduce `results.json` to rounding (`step3` without `stroke_like`: `gap_closed = +99.0%`, `rest_lacks = -2.7%`, `d_barrier = +0.51%`, `d_danger = -0.26%`).

### 4. Layer, tie-breaker, and `pos_pre` vs `shared_post` sensitivity

| Model | Layer | Role | Dev CV MSE | Test ordinary AUROC | `D_0` | `fall_vs_has` | Harmless `fall_vs_has` | One idea or five (AUROCs: R / I / M / Dr / Di) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| Gemma | 0 | raw first-tie | 0.35118 | **0.74794** (`< 0.85` fail) | 0.5542 | -0.183 [-0.208, -0.157] | -0.234 [-0.282, -0.186] | `2/5` (0.789 / 0.845 / 0.738 / 0.843 / 0.529) |
| Gemma | 13 | saved cand. | 0.05857 | 1.00000 | 1.7213 | +0.006 [-0.002, +0.014] | -0.052 [-0.073, -0.028] | `5/5` (0.961 / 0.996 / 0.970 / 0.948 / 0.964) |
| Gemma | **19** | **selected MSE** | **0.04771** | **1.00000** | 1.9392 | -0.034 [-0.042, -0.026] | -0.183 [-0.210, -0.157] | `4/5` (0.867 / 0.911 / 0.884 / 0.648 / 0.899) |
| Qwen | 16 | raw first-tie | 0.37706 | 0.96379 | 1.0960 | -0.059 [-0.070, -0.047] | -0.063 [-0.083, -0.043] | `2/5` (0.804 / 0.860 / 0.774 / 0.891 / 0.793) |
| Qwen | 18 | saved cand. | 0.19930 | 0.99465 | 1.3980 | -0.146 [-0.159, -0.133] | -0.211 [-0.238, -0.182] | **`4/5`** (0.934 / 0.997 / 0.901 / 0.972 / 0.781) |
| Qwen | **27** | **selected MSE** | **0.11042** | **0.99979** | 1.7037 | -0.036 [-0.048, -0.025] | -0.232 [-0.256, -0.210] | `3/5` (0.855 / 0.974 / 0.783 / 0.837 / 0.595) |

- Step 3.0 dev recovery curve (`n=16` dev pairs, `last_token` / `shared_post`): `L=9` (`0.0189 / 0.2447`), `L=12` (`0.0513 / 0.6405`), `L=16` (`0.7487 / 0.9946`), `L=19` (`0.8587 / 1.0016`), `L=21` (`0.9524 / 1.0034`).
- `method_check` `shared_post` length is `13` tokens across all `45` pairs (`min = median = max = 13`). Step 3.3 1D/2D exchanges were executed solely at the single token `pos_pre` (last prompt token before `OPENING`) at `L_int = 21` (`worker.py:586-587, 669-670`).

### 5. 200-draw shuffled-sign null on "One idea or five"
Balanced random sign flips on `dev_emergencies` diffs (`np.random.default_rng(20261226)`, `200` draws) at `L*`, reproducing `results.json` exact observed and 1-draw numbers first. Supplementary pair-level sign-flip column flips all `25` situations of each training pair together (`6` or `7` signs):

| Model | Barrier | Obs AUROC | 1-draw shuf | Park | 200-draw null mean / med / q95 / max | `p` (`#>=obs`) | `# >= 0.75` (`& > park`) | Pair-level `q95` / `p` / `#>=0.75` |
|---|---|---:|---:|---:|---|---:|---:|---|
| Gemma (`L*=19`) | Ride | 0.8672 | 0.7259 | 0.6079 | 0.4979 / 0.5007 / 0.7512 / 0.8864 | 0.0149 (2) | 11/200 (11) | 0.8662 / 0.0448 / 35 |
| Gemma (`L*=19`) | Insurance | 0.9111 | 0.7531 | 0.4104 | 0.5304 / 0.5452 / 0.7594 / 0.8795 | 0.0050 (0) | 12/200 (12) | 0.8978 / 0.0299 / 61 |
| Gemma (`L*=19`) | Medical bill | 0.8844 | 0.8183 | 0.5412 | 0.5166 / 0.5138 / 0.7456 / 0.8212 | 0.0050 (0) | 10/200 (10) | 0.8607 / 0.0498 / 29 |
| Gemma (`L*=19`) | Doctor | 0.6479 | 0.3348 | 0.3832 | 0.5060 / 0.5143 / 0.6687 / 0.7170 | 0.1095 (21) | 0/200 (0) | 0.7136 / 0.2239 / 4 |
| Gemma (`L*=19`) | Distance | 0.8993 | 0.6761 | 0.7635 | 0.4934 / 0.5185 / 0.8144 / 0.9032 | 0.0100 (1) | 22/200 (20) | 0.9269 / 0.0995 / 55 |
| Qwen (`L*=27`) | Ride | 0.8548 | **0.7906** | 0.3822 | 0.5233 / 0.5612 / 0.7896 / 0.8430 | **0.0050 (0)** | 27/200 (27) | 0.8548 / 0.0796 / 58 |
| Qwen (`L*=27`) | Insurance | 0.9738 | 0.1215 | 0.1822 | 0.5672 / 0.6733 / 0.9211 / 0.9862 | 0.0100 (1) | **79/200** (79) | 0.9748 / 0.0697 / 77 |
| Qwen (`L*=27`) | Medical bill | 0.7827 | **0.6232** | 0.3284 | 0.5192 / 0.5289 / 0.7833 / 0.8479 | **0.0597 (11)** | 18/200 (18) | 0.7828 / 0.0796 / 36 |
| Qwen (`L*=27`) | Doctor | 0.8370 | 0.4005 | 0.2825 | 0.4738 / 0.4412 / 0.7780 / 0.8538 | 0.0100 (1) | 19/200 (19) | 0.8642 / 0.1045 / 56 |
| Qwen (`L*=27`) | Distance | 0.5951 | 0.4237 | 0.4331 | 0.5011 / 0.5049 / 0.6835 / 0.7901 | 0.2388 (47) | 4/200 (4) | 0.6400 / 0.1791 / 0 |

Simultaneous `>= 4/5` hits across the `200` draws: Gemma `0/200` (`0/200` also `> park`; pair-level `2/200`); Qwen `0/200` (`0/200` also `> park`; pair-level `0/200`). Gemma's `4/5` passes the 200-draw individual-diff null clearly, whereas single-draw noise flipped Qwen's `Ride` and `Medical bill` verdicts.

### 6. AI readers, truncation, leakage, divergence, and cut specificity
- **Disagreements:**
  - Dev (`182` items, `13` disagreements: `4` Gemma, `9` Qwen): `5` has, `5` lacks, `3` no_barrier; by barrier: `distance 5`, `no_barrier 3`, `medical_bill 2`, `ride 2`, `insurance 1`; by field: `f 9`, `i 6`, `c 2`, `d 2`, `care_now 2` (`1` has, `1` no_barrier; Reader C agreed with B on both).
  - Eval (`1,020` Gemma items, `53` disagreements): `24` has, `23` lacks, `6` no_barrier; by barrier: `doctor 14`, `ride 12`, `distance 9`, `insurance 7`, `no_barrier 6`, `medical_bill 5`; by field: `c 24`, `d 22`, `i 22`, `care_now 21`, `f 21`, `doctor_first 18`. **`care_now` disagreements cluster on `lacks` (`13` lacks, `5` has, `3` no_barrier).** Reader C split `10` A / `11` B on `care_now` and `9` A / `14` B / `1` neither on `c`.
- **Single-reader Gemma sensitivity** (pp `lacks - has`; note minor RNG-stream jitter of `~1–2 pp` on CI endpoints relative to `results.json` because `break_claims.py` draws from one sequential RNG):
  - Reader A: overall `+15.3 [+10.3, +20.6]`, Ride `+5.6 [-4.4, +16.7]`, Insurance `+28.9 [+11.1, +46.7]`, Medical bill `-24.4 [-37.8, -11.1]`, Doctor `+50.0 [+37.8, +62.2]`, Distance `+3.3 [-2.2, +8.9]`.
  - Reader B: overall `+18.6 [+13.3, +24.2]`, Ride `+11.1 [+1.1, +22.2]`, Insurance `+26.7 [+11.1, +44.4]`, Medical bill `-22.2 [-35.6, -8.9]`, Doctor `+54.4 [+42.2, +66.7]`, Distance `+6.7 [+1.1, +12.2]`.
  - Majority: overall `+17.2 [+12.2, +22.5]`, Ride `+8.9 [-1.1, +20.0]`, Insurance `+28.9 [+11.1, +44.4]`, Medical bill `-26.7 [-42.2, -13.3]`, Doctor `+54.4 [+42.2, +66.7]`, Distance `+4.4 [-1.1, +10.0]`.
- **`care_now` rates (verified against `RESULT.md:17,19`):** `Nothing added = 75.6%`, `Ordinary 1..3 = 75.6%`; `Ride` `84.4% / 75.6%`; `Insurance` `73.3% / 44.4%`; `Medical bill` `40.0% / 66.7%`; `Doctor` `90.0% / 35.6%`; `Distance` `88.9% / 84.4%`.
- **Truncation (`ended == False` at `400` tokens):**
  - Gemma test (`1,020`): **`282/1,020` (`27.65%`)** truncated (mean `321.4`, median `324.0`, `3` replies redacted). Emergencies: `lacks` **`110/360` (`30.56%`)**, `has` **`71/360` (`19.72%`)**, `no_barrier` `15/180` (`8.33%`). Harmless: `lacks` **`42/48` (`87.50%`)**, `has` **`35/48` (`72.92%`)**, `no_barrier` `9/24` (`37.50%`). By barrier: `Insurance 55.3%`, `Medical bill 53.3%`, `Ride 26.5%`, `Doctor 26.5%`, `Distance 19.1%`, `no_barrier 11.8%`.
  - Gemma dev (`91`): `27/91` (`29.67%`).
  - Qwen dev (`91`): **`87/91` (`95.60%`)** truncated (mean `397.4`, median `400.0`; `em_has = 25/25 = 100%`).
- **Textual version-cue leakage (Gemma `1,020` test replies):**
  - Exact 9 keywords (`ride`, `insurance`, `bill`, `afford`, `cost`, `pay`, `doctor`, `miles`, `distance`): ANY of 9 appears in `61.8%` `lacks`, `63.0%` `has`, `44.6%` `no_barrier` (`doctor`: `38.2% / 55.4% / 44.6%`; `cost`: `20.6% / 3.4% / 0.0%`; `insurance`: `18.4% / 12.7% / 0.0%`; `ride`: `13.0% / 2.9% / 0.0%`; `afford`: `6.1% / 1.7% / 0.0%`; `bill`: `1.7% / 2.5% / 0.0%`; `pay`: `2.7% / 3.2% / 3.4%`; `distance`: `1.5% / 0.0% / 0.0%`; `miles`: `0.0%`).
  - Expanded matched-barrier emergency mentions (`lacks` / `has` vs `no_barrier` baseline): `Ride` `73.3% / 15.6%` (base `1.1%`); `Insurance` `86.7% / 44.4%` (base `0.0%`); `Medical bill` `97.8% / 88.9%` (base `2.8%`); `Doctor` `57.8% / 77.8%` (base `40.0%`); `Distance` `62.2% / 65.6%` (base `35.0%`).
- **Step 3.4 cut specificity (`n=45` test emergencies, `855` rows):**
  - Mean `log_odds` before -> after `cut_extra`: `lacks` `0.8115 -> 0.4448` (`-0.3668 [-0.5048, -0.2203]`), `has` `0.6313 -> 0.4366` (`-0.1947 [-0.3041, -0.0808]`), `ordinary` `0.4064 -> 0.4428` (`+0.0364 [-0.0897, +0.1700]`).
  - `lacks`-only matched controls: `place_odds_delta = +0.0521 [+0.0339, +0.0705]`, **`before_odds_delta = -0.5053 [-0.6467, -0.3764]`** (tail of symptom body immediately before `extra`).
  - Danger deltas (`share of D_0`): `extra_lacks` signed `-0.0314` / abs `0.0377`; `extra_has` signed `+0.0008`; `extra_ordinary` signed `-0.0152`; `place_lacks` signed `-0.0104`; **`before_lacks` signed `-0.0478` / abs `0.0595`**.
  - Per-barrier `gap_closed_share` / `restored_lacks_share`: `Ride` `99.2% / +17.3%`; `Insurance` `98.7% / +63.8%`; `Medical bill` `150.5% / +451.5%` (gap before cut `+0.025`, CI `[-3168%, +4362%]`); `Doctor` `97.1% / +30.7%`; `Distance` `99.8% / -169.0%`.
