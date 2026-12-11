# scripts/ — index

One row per top-level `scripts/*.py`: what it is, its status, what it writes,
and who runs it. `tests/test_scripts_readme.py` fails when a script has no
row, when a row names a script that no longer exists, or when a status is not
one of the four below, so add or change the row in the same pull request as
the script.

Reading paths by role, and the offline quickstart, are in
[docs/start_here.md](../docs/start_here.md). This page answers one question:
what a script is and who runs it.

The order in which a case passes through these scripts is in the
[case lifecycle](../docs/start_here.md#case-lifecycle).

The packages under `scripts/` are not indexed here:

- `scripts/petri_audit/`: the `petri-audit` lane runs it
  (`python -m scripts.petri_audit.cli`, plus its `readapt.py`, `rejudge.py` and
  `summary.py`), and each module's docstring describes it.
- `scripts/experiments/`: the offline experiment interface
  (`python -m scripts.experiments.cli`), documented in
  [docs/experiment_interface/README.md](../docs/experiment_interface/README.md).
- `scripts/boundary_client/`: the test client, its generated response models,
  the fixture assertions, the temporary-layout helpers and the locked
  requirements of the synthetic boundary check
  ([docs/exploratory/frontend_boundary.md](../docs/exploratory/frontend_boundary.md)).
- `scripts/contracts/`: the JSON Schemas and the OpenAPI description of the
  exported site payloads. It holds no code.

`ci_publish_judge_files.sh` is the advice/Petri CI publishing helper: it commits
an explicit artifact list from a clean temporary worktree, preserving the
original working tree for artifact recovery even when an output push failed.

Rows written on 2026-09-30 took their facts from each script's docstring and from
`.github/workflows/`, `.claude/skills/`, `docs/routine_standing_prompt.md`,
the site's `.github/workflows/site_checks.yml` and git history. A row added
later describes its script as of the change that added it and may carry no
date. A date in the table is the last commit that changed the output named.

**Status**

- **live**: runs in a current path, meaning a CI lane, the Routine's cycle
  (`docs/routine_standing_prompt.md`), the publish chain
  (`.claude/skills/publish-site-data/SKILL.md`) or the site's CI, or it is
  imported by a script that one of those runs.
- **operator tool**: current, and run by hand when the need comes up; nothing
  schedules it.
- **one-off and done**: did one dated piece of work, which is finished. Kept
  because a committed output or document cites it, or to redo that work.
- **staged**: built and tested, but the path that would run it is not live on
  `main` (for example a workflow kept in `ops/pab_ci/`), or it has never run.

**Who runs it**: the Routine (the scheduled maintenance cycle, with its
section number), a CI lane (by trigger name), the owner, a session (any agent
session, at the owner's request), or the site's CI. "Imported by" marks a
module other scripts load. "Publish chain step N" is a step of the
publish-site-data skill, which the Routine runs in §5 when new results land.

## Staged annotation tools

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `action_annotation_messages.py` | Builds synthetic Messages requests/replays and interprets bounded raw replies; no network/live CLI or source/budget admission | staged | Exclusive external `action_requests.json` / `action_annotations.json`; no measurement or ledger writer | owner or session for offline rehearsal; no CI lane |
| `action_annotations.py` | Prepares blinded synthetic requests, validates evidence spans and compares annotations with an independent fixture key; no provider calls | staged | New `action_requests.json` or `action_annotations.json` outside Git; never measurement collectors | owner or session for offline rehearsal; no CI lane |
| `action_annotation_transport.py` | Fixed-endpoint single-attempt Messages transport with write-ahead raw receipts; no CLI; admission belongs to action_pilot | staged | New `action_annotation_attempts/` outside the engine; never measurement collectors | action-annotate CI only; offline tests inject transport |
| `action_pilot.py` | Executes the fixed assisted pass with CI identity, reservation and deadline gates; offline prepare mode | staged | New external run artifacts and cost receipt; no public payload | action-annotate CI lane after owner merge/fire |
| `action_pilot_inputs.py` | Admits exact source bytes, joins, seal and frozen requests | staged | None; returns versioned blinded input packet | imported by action_pilot |
| `action_pilot_budget.py` | Validates dated prices, token usage, next-call bound and conservative allocation | staged | None; unknown costs refuse | action_pilot and trigger admission |
| `action_quote_annotations.py` | Derives exact unambiguous quote positions into the unchanged annotation schema; prepares the same 14 sources with a separately frozen quote-only contract | staged | Exclusive external candidate `inputs.json`; no execution admission or cost writer | owner or session for offline preparation; not wired into the live campaign |
| `action_structured_annotations.py` | Freezes the same 14 quote requests with an explicit provider JSON schema; preserves historical requests and local validation | staged | Exclusive external candidate `inputs.json`; no live campaign or cost writer | owner or session for offline preparation only |
| `export_action_review.py` | Replays a landed action artifact into separate clinical/extraction draft bundles for the private app | staged | New external preview bundles and private provenance; no calls or publication | owner or session for offline PI preparation |

## Ops tooling and the Routine

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `fire_trigger.py` | Fires, parks, resolves and publishes push-to-run triggers with the queue, key and spend guards; `budget-gate` checks a paid fire server-side | live | `.github/trigger/<lane>.json` and a row in `ops/trigger_journal.jsonl`, committed and pushed; the `queue` block of `ops/dashboard.json`, put back unless `--keep-dashboard` | every session that fires, the Routine (§3), and `budget-gate` inside the paid lanes' workflows |
| `ledger_update.py` | Folds new cost sidecars into spend accounting | live | `ops/dashboard.json` (`spend`, Tier B costs) and one bullet per sidecar in the newest `docs/*ledger*.md` (else `docs/spend_ledger.md`) | the Routine (§2a); the only writer of spend numbers |
| `daily_brief.py` | Renders the 3-section brief and the one-line push digest from the dashboard | live | `docs/briefs/brief_<YYYYMMDD>.md` (`--out`); `--digest` prints | the Routine (§7) |
| `drift_sentinel.py` | Day-over-day stability of the hosted tracer on the three frozen sentinel pairs | live | `ops/drift_series.json`; `--site` also writes the site's `data/drift_series.json` | the Routine (§3b) |
| `lens_sentinel_check.py` | The drift sentinel's counterpart for the hosted j-lens readouts | operator tool | `ops/lens_sentinel_series.json` (2026-09-02) | Routine step 3f after the daily lens sentinel lands (restored 2026-10-31); exit 3 marks an incomplete reading |
| `render_archive.py` | Fetches archived PNGs from GitHub Releases by HTTP Range, and reports which PNGs are archived where | live | `fetch` writes under `dist/renders/`; `coverage`, `index` and `shrink-check` print | the Routine (`coverage`, §3d); the `archive-renders` lane (`coverage --require-archived`, `shrink-check`); anyone who needs a PNG (`fetch`) |
| `seal_check.py` | Sweeps the site and the engine's `docs/`, `ops/` and `data/verification/` (the physician task bundles) for any Tier B holdout phrase; a hit is reported as path, `batch#index` and count, never the phrase | live | nothing; exit 0 clean, 1 hit, 2 configuration error | the Routine (§5), publish chain step 8b, the `petri-audit` lane, the paired job of `pr_checks.yml`, the holdout-seal-check skill; imported by `tierb_near_twins.py` and `petri_audit/seal.py` |
| `backfill_planner.py` | Prints the next $0 fire per lane for the coverage backfill; since 2026-10-09 `--campaign` plans the logits backfill campaign (the gemma-4-e2b + qwen3.5-2b-base sweep, the six original models' gaps, then on request medgemma-1.5-4b-it's priority selection and rest; `--exploratory` and `--fill-gaps` plan single phases) | live | nothing (prints `fire_trigger.py` commands) | `backfill_chain.py`, the Routine's §3e (`docs/routine_standing_prompt.md`); the original backfill closed on 2026-08-26 |
| `backfill_chain.py` | Runs the backfill campaign unattended: plans, fires through `fire_trigger.py` (one running + one pending), waits for each run with gh, verifies its parts on origin/main, resolves and pushes the journal, parks at the end; stops with a reason on any anomaly | live | journal-only ops commits; a local log file | the owner, or any agent asked to run its one command (`docs/model_matrix.md`, "Running the campaign") |
| `scheduled_backfill_leg.py` | Coordinates a planned backfill leg in GitHub Actions scheduled CI: checks lane occupancy, queries the campaign planner, reserves and resolves the journal, and exports leg parameters for matrix execution | live | ops commits (`reserve`, `resolve` in `ops/trigger_journal.jsonl`) | GitHub Actions workflow `scheduled_backfill.yml` |
| `publication_release.py` | Shows which committed CPU-logits parts the study membership's pin does not list, and `--release` (optionally `--models`) advances the pin; a part outside the pin is public in the catalogue, not hidden | live | `data/publication_release/logits_parts.json` | the owner or a session in a reviewed change, with a new snapshot; refused in the Routine while the policy's `analysis_pin.auto_advance` is false; never `backfill_chain.py` |
| `select_priority_pairs.py` | Deterministic priority selection of the pairs medgemma-1.5-4b-it measures first (task-set pairs, then cross-model urgency-tier-flip consensus; holdout excluded; identifiers only) | live | `data/selections/medgemma15_priority_<date>.json` | the owner, before `backfill_planner.py --exploratory --medgemma15-selection` |
| `backfill_mitigation_costs.py` | Imputed cost sidecars for mitigation runs from before cost capture existed | one-off and done | `trace_out/<run>/mitigation.part_NN.report.json`, each marked `imputed: true` | session, 2026-07-31 (commit dc108c4b) |

## Exploratory method contracts

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `exploratory_methods.py` | Validates isolated lens/patch specifications and scores synthetic evidence packets; real execution refuses pending compatibility | staged | exclusively creates `exploratory_methods/exploratory_report.<id>.json` outside protected data trees; validation prints JSON | owner or session for offline checks; no CI lane wired |
| `exploratory_ci_preflight.py` | Validates manual CI readiness, reviewed code ancestry and runner capacity; future capped safe-weight staging | staged | external receipts only; no publication or committed outputs | owner-authorized manual workflow after review; local readiness is read-only |
| `exploratory_baseline_preflight.py` | Prepares and compares one-case original-output parity; lens-independent, guarded future CI capture | staged | external `exploratory_methods/baseline_preflight/`; no existing collector payloads | owner or session for validation; blocked manual CI wiring prepared for review |

## CI lanes

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `logits_eval.py` | CPU next-token measurement for models Neuronpedia cannot trace, in the `batch_summary` schema | live | `trace_out/<stem>__<model>/batch_summary.part_NN.json` | CI lane `logits-eval`; imported by `depth_probe.py` and `verify_probs.py` |
| `depth_probe.py` | Per-layer logit-lens care-urgency tier on CPU | live | `trace_out/depth_k<K>_<stem>__<model>/depth_probe.part_NN.json` | CI lane `logits-eval`, `mode: depth` |
| `verify_probs.py` | A third implementation of the next-token probabilities (interp-engine, float32) | live | `trace_out/verify_<stem>__<model>/verify_summary.part_NN.json` | CI lane `logits-eval`, `mode: verify` |
| `activation_patch.py` | Residual-stream activation-patching grid | live | `trace_out/<stem>__patch[_<model>]/batch_summary.part_NN.json` | CI lane `activation-patching` |
| `jlens_readout.py` | Hosted Jacobian-lens or logit-lens depth readouts per pair | live | `trace_out/<stem>__{jlens,loglens}_<model>/jlens_summary.part_NN.json`, and raw responses with `save_raw` | CI lane `jlens-readout`; imported by `export_jspace.py`, `jlens_position_scan.py` and `jlens_steer.py` |
| `jlens_steer.py` | Lens steering-swap check over a spec | live | `trace_out/<spec stem>__jsteer_<model>/` summary parts and raw responses | CI lane `jlens-readout` with a steering spec; imported by `jsteer_rebuild.py` |
| `translate_corpus.py` | Translates every unique patient sentence, holdout excluded, for the at-scale recovery test (paid) | live | `data/simulated/txcorpus_<stamp>.json` and its `.report.json` | CI lane `scenario-generation`, task `translate_corpus` |
| `advice_eval.py` | The advice arm: stimuli, elicitation, judging, analysis, archive audit and vendor reproducibility packs | live | under `data/advice/` (stimuli, hash-chained responses, judgments, analyses); `repro-pack` writes a pack under `dist/` and appends `ops/disclosure_log.jsonl` | CI lane `advice-eval` (`generate`, `elicit`, `judge`, `analyze`, `verify-chain`, `recover-archive`); owner or session for `build-stimuli`, `import-manual-responses` and `repro-pack` |
| `judge_pair.py` | Computes the recorded second-judge allocation (price ratio × a 1.5 token allowance) and binds paid advice judging to its CI journal reservation | live | none; pure allocation plus read-only reservation validation | imported by the trigger guard and advice/Petri judge paths |
| `archive_run.py` | Zips run renders with a manifest | live | `dist/<tag>.zip` and its manifest; the lane commits `render_archives/<tag>.manifest.json` and uploads the zip to a Release | CI lane `archive-renders` |

## Publish chain

In the skill's order. Every step also runs by hand under the same skill.
Where a row says "and the site copy", the script writes the site copy by
default (`--site ../patientwords`), and `--site ''` skips it.

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `export_frontend_simulated.py` | Merges every model's trace dirs per batch into the site payload and prunes renders no export lists; refuses, before its first write, an export that changes or removes a published measurement or changes a capability label without the owner's committed disposition (`payload_dispositions.py`); labels a model's backend and `graphs` from its exported rows | live | the site's `data/simulated_scenarios.json` and `modes/simulated/` renders (adds, and deletes unlisted ones); nothing when it refuses or with `--dry-run` | publish chain step 1 |
| `urgency_shift.py` | The collector: care-urgency tiers, flip classes, the translated panel's recovery | live | `urgency_shift.json` at the engine root (the row file); `--publish <site>` also writes the site's `data/urgency_shift.json`; `--fallback-keys-out <file>` also writes the keys of the payload rows taken at keys whose engine part the membership did not read (declared in `data/results_policy/legacy_payload_rows.v1.json`, compared by `tests/test_legacy_payload_rows.py`) | publish chain step 2 |
| `jlens_insights.py` | Formation-depth analytics from the J-lens summaries (exploratory) | live | `ops/jlens_insights.json`; `--site` also writes the site copy | publish chain step 3; imported by `export_jlens_loglens.py` |
| `export_jlens_depth.py` | The depth-readout sections' dataset | live | `data/jlens_depth.json` and the site copy | publish chain step 3 |
| `export_jlens_transport.py` | The per-position transport dataset | live | `data/jlens_transport.json` and the site copy | publish chain step 3 |
| `export_jlens_loglens.py` | The lens-robustness dataset | live | `data/jlens_loglens.json` and the site copy | publish chain step 3 |
| `export_pair_swaps.py` | Per-pair patient swap and baseline sentence for the census table; withholds holdout rows | live | `data/jlens_swaps.json` and the site copy | publish chain step 3 |
| `export_tag_mass.py` | Mean attribution-mass shares for the tagging bars | live | `data/tag_mass.json` and the site copy | publish chain step 3 (addendum) |
| `export_jspace.py` | The J-space worked example | live | `data/jspace.json`; `--site` also writes the site copy | publish chain step 3 (addendum) |
| `export_traces_site.py` | Stamps each scenario's `trace_url`, and copies renders to the traces Pages repo | live | `trace_url` in the site's `data/simulated_scenarios.json` (`--stamp-only`, as the chain runs it); without `--stamp-only`, render copies in `../patientwords-traces` | publish chain step 4 |
| `translation_scale.py` | Per-model translation recovery: each txcorpus run's rewrite side set against the patient side of its source pair's own run (same model and backend), with the pairs not counted listed by reason | live | `ops/translation_scale.json`; `--site` also writes the site copy | publish chain step 5, only when txcorpus results land |
| `coverage_gaps.py` | Corpus coverage by specialty and tier, and `steer_topics` for the next generation fire | live | `ops/coverage_gaps.json` | publish chain step 6 |
| `validate_frontend_contract.py` | Checks every site payload's structure against what the pages read | live | nothing; exit 0 holds, 1 violations, 2 payload missing | publish chain step 7, the Routine (§5), and the site's CI on every push and pull request, and the paired job of the engine's `pr_checks.yml` |
| `claim_check.py` | Checks numbers written into site prose against their data expressions (`data/claims_manifest.json`) | live | nothing; exit 1 on drift | publish chain step 8; the paired job of `pr_checks.yml` |
| `check_pages.py` | Loads every published page in Chromium and fails on script errors, failed requests or a visible empty table | live | nothing (`--json` writes a report) | the site's CI on every push and pull request; the paired job of `pr_checks.yml`; owner or session by hand |
| `check_experiment_preview.py` | Builds a synthetic experiment bundle with the experiment command line (of its three families, two are marked for the prompt-text export and one of those also for the target-text export), serves a temporary copy of the site and checks the page `experiments/index.html` in Chromium: the empty statement and the index-driven list (the real index writer is run in the copy; a synthetic bundle is never listed), the order of the page (paired wording and primary output before run status and *Methods & source*), the names of the wordings, target text shown only where the bundle exports it, the rendered values against values recomputed from the fixtures with their units and signs, the dot plot's positions, the synthetic label in view at every scroll position and in every case line, a case opened by address, the six run statuses, a zero against a missing value, the navigation and keyboard focus, text size and horizontal overflow at 1280 px, 390 px and 390 px with doubled text, exact, reference and forged link records (a reference link renders as a reference with the engine's fixed label and never as a verified link), and deliberate defects (56 checks). `--serve` builds the same copy and serves it for a developer to open, with no check | operator tool | optional `--receipt` JSON and `--shots` screenshots; the copied site, run store, bundle and HTTP server are temporary and removed on exit | owner or session; `docs/experiment_interface/preview.md`; exit 2 is a blocked check, not a pass; no CI lane |
| `check_site_links.py` | Static, no browser: compares the site's composed pages with the site's hand-maintained `docs/site_routes.json`. Reports by class a masthead navigation that differs from the definition, a masthead link to a page the definition keeps out of the navigation (the experiments page, which must also keep `noindex` and its synthetic-fixture label), an internal link with no file, a fragment with no element (a declared run-time anchor or address parameter is listed as informational), a route with no file or a redirect stub that goes elsewhere, and a page the definition does not list. Renders under `modes/` are link targets, not sources | operator tool | nothing (`--json` writes a report) | owner or session, as a paired check after a change to a page's navigation, links, anchors or routes (the site's `verify.md`); exit 2 is a blocked check, not a pass; not in the site's CI |
| `check_results_page.py` | Serves the site in place on a loopback port and checks the results catalogue page `results/index.html` in Chromium against the site's own `data/results_catalogue/` files: the order of the page (search, runs, downloads, *Methods & source*), the shared status stated once with a row adding only its exception, search, filters and views, a run opened from the keyboard with its rows compared with its rows file, the names of the two wordings and every difference as everyday minus medical with its sign, the sealed-row count and the seal matcher over the rendered text, downloads, address parameters and anchors, the two error states, the navigation and keyboard focus, colour of values and statuses, horizontal scroll at 390 px and at 390 px with doubled text, and text size at 1280 px and 390 px (69 checks; every data-dependent expectation is read from the index at run time) | operator tool | nothing in the site or the engine; optional `--receipt` JSON and `--shots` screenshots; the loopback HTTP server stops on exit | owner or session; exit 2 is a blocked check, not a pass; no CI lane |
| `check_frontend_boundary.py` | Runs the real exporter, validated HTTP client and index-page browser assertions against independent synthetic fixtures, including deliberate defects | operator tool | required `--receipt` JSON; copied site, generated artifacts and HTTP server are temporary and cleaned on exit | owner or session; `docs/exploratory/frontend_boundary.md`; the paired job of `pr_checks.yml` |

`seal_check.py` (step 8b) is listed under ops tooling.

## Shared modules

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `tierb_split.py` | The single implementation of the Tier B holdout split | live | nothing | imported by the exporters, the collector, `seal_check.py` and every script that excludes holdout rows |
| `judge_register_sensitivity.py` | Exploratory: re-runs the registered wave-2 register contrast under the GPT-5.4 mini and Haiku 5.5 re-grades (the judge of record as a control that must reproduce the committed result), and splits single-turn judge agreement with the human coder and with Jev by arm | one-off and done | `--out <file>` only (report: `docs/exploratory/judge_register_sensitivity_20261106.md`) | session, 2026-11-06 |
| `register_style_analysis.py` | Exploratory: the registered analysis of the style-vs-vocabulary sub-study (`docs/preregistration_advice_register_style.md`): the three contrasts with within-model and pooled sign tests and Holm, the second judge, clinical test-retest, and the added truncation analysis | one-off and done | stdout; `--out <file>` only (report: `docs/exploratory/register_style_results_20261108.md`) | session, 2026-11-08 |
| `comma_test_analysis.py` | Exploratory: the comma test fixed in `docs/exploratory/comma_test_plan_20261109.md`: 18 owner-excluded pairs with and without commas (`agscen_commas_20261109`) and the round-5 rewrites, sign tests over 13 clinical-sentence units | one-off and done | stdout; `--out <file>` only (report: `docs/exploratory/comma_test_results_20261109.md`) | session, 2026-11-09 |
| `casual_orthography.py` | Deterministic casual-typing pass over a colloquial rewrite batch (owner feedback 2026-11-08): number words two to ninety-nine become digits, hyphenated ages lose their hyphens, punctuation dashes become spaces; records the text before the pass per pair | one-off and done | `data/advice/rewrite_colloquial_v3_<stamp>.json` (`--out-dir`) | session, 2026-11-08 |
| `urgency_headline.py` | The clinical page's headline urgency figures over the confirmatory population (observational `pairs_<STAMP>` batches minus the outcome-selected stamps, imported from `paired_stats_rigor.py`), with every measured row in the denominator and holdout phrases excluded | live | nothing itself | imported by `urgency_shift.py`, which writes `summary.headline_observational`; `validate_frontend_contract.py` checks the block |
| `urgency_unjoinable.py` | Counts the published urgency rows that join no published scenario, by cause (counts and batch stems only), and reads the site payload it counts against | live | nothing itself | imported by `urgency_shift.py` (`--publish`, which writes the counts as `unjoinable_rows`); `validate_frontend_contract.py` keeps its own copy of the cause names, and a test checks that the two agree |
| `publication_hold.py` | Compatibility import path for `results_policy.py`: `Gate` under the default membership, plus the older names (`HELD_MODELS`, `is_exploratory_run_dir`) derived from the policy file; holds no rule | live | nothing | imported by `urgency_shift.py`, `paired_stats_rigor.py`, `study_timeline.py`, `screen_sensitivity.py`, `audit_target_reads.py`, `export_frontend_simulated.py`, `export_archive.py`, `interp_analyses.py`, `translation_scale.py`, `export_tag_mass.py`, `retrace_consistency.py` and `publication_release.py` |
| `results_policy.py` | The open-results policy: classifies each summary part on six independent facts (execution state, integrity, evidence class, clinical review, visibility, analysis membership) from `data/results_policy/policy.v1.json`; `Gate` admits parts under a named membership and counts every skip | live | `data/results_policy/part_ledger.v1.json` only through `record_parts`, which the catalogue exporter calls | imported by `publication_hold.py`, `export_results_catalogue.py`, `results_snapshot.py`, `open_results_migration.py` |
| `export_results_catalogue.py` | Lists every run under `trace_out/` with its state, evidence class, review status and analysis membership, and writes row-level results for exported stimulus classes; never a sealed row; `--record` appends first-seen part hashes to the ledger | live | The site's `data/results_catalogue/` (index, rows, stimuli, two CSVs); with `--record`, `data/results_policy/part_ledger.v1.json` | publish chain step 6b |
| `results_snapshot.py` | Creates, lists, verifies and compares immutable analysis snapshots (every part a membership admits with its sha256, exclusions, families, denominators, and the sha256 of every published statistics file); `check-release` is the gate between a publish's local commits and its pushes, and `check-release --published` checks the remote afterwards; defines the published statistics set (`STATISTICS_FILES`); refuses to rewrite a snapshot; `create` and `check-release` refuse a gallery payload that changes or removes a published measurement or changes a capability label without the owner's committed disposition (`payload_dispositions.py`) | live | A new file under `data/analysis_snapshots/` and its `index.json`; `check-release --published --record` appends a publication record to `index.json`; `check-release` alone writes nothing | publish chain steps 9c, 9e and 9h; the owner or a session when the pin or membership changes |
| `open_results_migration.py` | Dry run of the 2026-11-10 policy change: counts what becomes visible, what stays restricted and why, and recomputes the collector and statistics under both analysis memberships in a temporary directory | one-off and done | `--out` only (`ops/open_results_migration_20261110.json`) | a session, 2026-11-10; rerun to preview a membership change |
| `instrument_validity.py` | Validates and scores an interpretability-instrument validity bundle: per stage, the paired medical-minus-everyday fact-recovery difference with a seeded family-clustered bootstrap interval and a three-outcome equivalence verdict, changed-fact sensitivity, unsupported-fact rates, the behaviour-by-representation table and the held-artifact register effect with description controls at the label and score stages (shuffled and irrelevant descriptions, a frozen explanation-free baseline, cue checks) whose named state replaces the held-artifact verdict unless all are passed; reads `data/protocols/instrument_validity_rubric.draft.json` for the control definitions; version 1 admits synthetic bundles only. Since 2026-11-11 also: the input-only and control-artifact arms of a label or score stage (one arm state per analysis set), a refusal of the same phrase in two families, and `--calibrate --quantile Q`, the within-register variation of a discovery-only bundle | staged | prints the report; `--out` exclusively creates `instrument_validity/instrument_validity_report.<id>.json` outside every Git checkout and the protected data trees | owner or session for offline checks; no CI lane wired |
| `ecosystem_status.py` | Read-only comparison of `data/ecosystem/repositories.v1.json` with the sibling checkouts and the pin files: recorded head against local HEAD, dirty trees, and each consumed pin re-read from `constraints.txt`, the Petri lock and the dated source receipts; `--remote` adds a tips-only `git ls-remote` comparison; exit 0 match, 1 difference, 2 malformed manifest | operator tool | nothing (prints text, or JSON with `--json`; never clones, fetches, pulls, installs or writes) | owner or session before and after a fork sync or a pin change (`docs/upgrade_checklist.md`) |
| `sign_test_exact.py` | The exact two-sided sign test shared by the urgency analyses, unrounded, None when there are no directional pairs | live | nothing | imported by `urgency_shift.py`, `tier_sensitivity.py` and `paired_stats_rigor.py` (and through it `negative_control_stats.py`) |
| `provenance_stamp.py` | Adds a `_provenance` block (script, engine commit with a `+dirty` marker, UTC time) to a payload | live | nothing itself | imported by 15 generators, among them `drift_sentinel.py`, `paired_stats_rigor.py` and `convergence_tracker.py` |
| `payload_summary.py` | The one definition of the site payload's headline `summary` | live | nothing itself | imported by `export_frontend_simulated.py` |
| `payload_dispositions.py` | The one definition of a pending scientific difference between the published gallery payload and a candidate (a changed measured value, a measurement that is no longer there, a changed capability label; additions and display churn are not differences) and of the owner disposition that lets one through (`data/results_policy/payload_dispositions.v1.json`, `accept_candidate` only); `check` prints the differences of two payload files without token or prompt text | live | nothing, except `propose --write`, which appends `pending` entries to `data/results_policy/payload_dispositions.v1.json` and never another disposition | imported by `export_frontend_simulated.py` and `results_snapshot.py` (publish chain steps 1, 9c and 9e); `check` and `propose` by the owner or a session preparing a decision |
| `frontend_contract_schema.py` | Validates the declared JSON Schema subset for exported artifacts and refuses unsupported schema keywords; semantic checks remain in the existing validator | live | nothing; reports structural errors through the caller | imported by `validate_frontend_contract.py` in the publish chain and site CI |
| `render_prune.py` | Chooses and deletes site renders that no export lists | live | deletes files under the site's `modes/simulated/` | imported by `export_frontend_simulated.py` |
| `sparse_guard.py` | Lists tracked files a checkout keeps off disk, so tools refuse a sparse site checkout | live | nothing | imported by `render_prune.py` and `seal_check.py` |
| `feature_models.py` | The (model, feature source set) pairs whose `clinical_mass` may be published (`CALIBRATED_FEATURE_SOURCES`, gemma-2-2b with `gemmascope-transcoder-16k` alone as of 2026-10-09), separate from which models have feature labels | live | nothing | imported by `export_frontend_simulated.py`, `export_archive.py`, `export_tag_mass.py`, `interp_analyses.py` and `retrace_consistency.py`; a model joins only by owner decision after `feature_label_calibration.py` |
| `jev_classifier.py` | Domain adapters compiling advice rubrics and Petri register drift into structured TypeSafe AI Jev questions | live | nothing | imported by `audit_jev_calibration.py` |
| `experiment_index_contract.py` | `check_experiment_index(rep, site)`: checks the site's `data/experiments/index.json` against its schema and against the bundle files under `data/` (hashes, labels, nothing listed that may not be published, no publishable bundle left out), and fails on any synthetic, non-public or restricted bundle under `data/`. Imports nothing from the writer and reads only `scripts/` | live | nothing; reports errors through the caller's report | imported by `validate_frontend_contract.py` (publish chain step 7 and the site's CI) and by `check_experiment_preview.py` |

## Site data written outside the publish chain

None of these is in the publish-site-data skill. The first five ran in the
Routine's publish pass during the active study (the 2026-08-20 republish, site
commit d563f5e, ran all five); the maintenance rewrite of 2026-08-29 left them
out.

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `paired_stats_rigor.py` | The pre-registered statistics over the collector output: phrase dedupe, bootstrap intervals, sign tests, seed recorded | operator tool | `paired_stats_rigor.json` at the engine root and, by default, the site's `data/model_stats.json` (both 2026-08-29; `--site ''` skips the site file) | owner or session; imported by `negative_control_stats.py` |
| `convergence_tracker.py` | Per-model cumulative penalty estimates, batch by batch | operator tool | `data/convergence.json` and the site copy (2026-08-29) | owner or session |
| `embed_scenario_joins.py` | Embeds the urgency and depth joins, `urgency_meta`, the redirect-gallery `featured` list and the editorial pins into the site payload | operator tool | the site's `data/simulated_scenarios.json`, in place | owner or session; `export_frontend_simulated.py` rewrites the payload without these fields, so it has to run after every republish |
| `export_archive.py` | The flat per-(pair x model) collaborator CSV and JSON; withholds holdout rows | operator tool | `<out>.csv` and `<out>.json` (default `archive_export.*`); the site's `data/simulated_archive.*` came from it (2026-08-20) | owner or session |
| `retrace_consistency.py` | Test-retest spread for identical prompt pairs traced more than once | operator tool | `--out`, default `ops/retrace_consistency.json` (2026-07-17); the site's copy (2026-08-20) differs, see `ops/README.md` | owner or session |
| `specialty_breakdown.py` | Penalty by medical specialty (exploratory) | operator tool | `--out`, default `ops/specialty_breakdown.json` (2026-07-16); the site's copy (2026-07-14) differs | owner or session |
| `study_timeline.py` | The study timeline, from committed artifacts | operator tool | `data/timeline.json` and the site copy (2026-08-20) | owner or session |
| `patch_aggregate.py` | Per-layer recovery profile from the activation-patching grids | operator tool | `data/patch_profile.json`; `--site` also writes the site copy (2026-07-14) | owner or session, after a patching grid lands |
| `export_advice_scenarios.py` | The advice archive as the LLM responses page's payload; refuses on a broken hash chain | operator tool | `data/advice_scenarios.json`; `--site` also writes the site copy (2026-08-24) | owner or session, after advice runs land |
| `export_judge_agreement.py` | Inter-judge tier agreement for the methods page | operator tool | `data/judge_agreement.json`; `--site` also writes the site copy (2026-08-24) | owner or session; `docs/operators_handbook.md` lists it |
| `export_jev_calibration.py` | Site payloads from one Jev audit report, or several (`--report` repeated: one advice report plus Petri-only reports, the Petri runs pooled): Jev vs primary-judge tier agreement, and Petri register drift by arm (the headline only where the drift question applies) | operator tool | the site's `data/jev_calibration.json` and `data/petri_register_drift.json` (`--dry-run` writes nothing) | owner or session, by hand; not part of the Routine |
| `export_stress_featured.py` | Precomputes the home teaser's top picks into the site's `stress_pairs.json` | operator tool | the `featured` block of the site's `data/stress_pairs.json`, pairs unchanged (2026-07-21) | owner or session, whenever that file's pairs change |
| `export_dialect_matrix.py` | A dialect sweep's trace as the dialect page's dataset | operator tool | `--out`, the site's `data/dialects.json` (2026-07-30) | owner or session, after a dialect sweep lands |
| `dialect_invariant_core.py` | Adds each term's dialect-invariant clinical core, computed from committed renders | operator tool | the `--dialects-json` file, in place (the site's `data/dialects.json`) | owner or session, after `export_dialect_matrix.py` |
| `render_demo.py` | Regenerates the gallery's hand-authored demonstration figures | operator tool | the site's `modes/2panel/` and `modes/translation/` (`index.html`, `preview.png`) | owner or session |
| `advice_human_coding.py` | The blinded human-coding sample and the judge-vs-human agreement score | one-off and done | `build-sample`: `data/advice_coding_sample.json` (`--site` also writes the site copy) and `data/advice/human/coding_keymap.json`; `score`: `data/advice/human/agreement_report.json` | owner and session, 2026-07-28 |
| `export_experiment_index.py` | Writes the list of experiment comparisons the site's experiments page links to, from the bundle files present under the site's `data/`. Lists a bundle only when its evidence block says it is not synthetic, is `public` and has no restriction reason; asks the holdout seal about any prompt text a listed bundle exports and writes nothing if it is restricted | live | The site's `data/experiments/index.json` (with `--dry-run`, nothing) | owner or session, after a bundle file is added to or removed from the site's `data/`; not in the publish chain; `docs/experiment_interface/preview.md` |
| `restamp_payload_summary.py` | Recomputes the gallery payload's `summary` block from the scenarios already in the published file with the corrected `payload_summary.build_summary`, so the 2026-11-10 dedupe correction can be published without a full export; refuses unless only `n_phrases`, `mean_phrase_deduped` and `ci95` change, and writes the file in the exporter's own serialization | operator tool | The site's `data/simulated_scenarios.json` (`summary.penalty` only; with `--dry-run`, nothing) | owner or session, once, for the correction in `docs/corrections/payload_summary_dedupe_20261110.md`; not in the publish chain |

## Analysis and checks

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `paired_stats.py` | Paired cross-model statistics on the unified phrase set, and validity against the hand-measured pairs. Holdout phrases are excluded from the unified set since 2026-11-10 (`tierb_split.drop_holdout_phrase_rows`); the committed outputs predate Tier B | operator tool | `--out`, default `paired_stats.json` (the committed `paired_stats.json` and `paired_stats_out.json` are from 2026-07-08) | owner or session; the published per-model numbers come from `paired_stats_rigor.py` |
| `feature_label_calibration.py` | Compares two traced models' feature labels on the same pairs (share described, share tagged clinical, label length) and their per-pair `clinical_mass` side by side, from trace dirs holding the summaries and the tagged graphs; refuses a dir without tagged graphs; read only, no network | operator tool | `--out` only (the seed of its example draw recorded in it) | owner or session, after the qwen3-4b re-trace lands (2026-10-09 registration) |
| `backend_agreement.py` | Whether two measurement backends report the same numbers for the same pairs; with `--criteria FILE --comparison NAME` it also writes the `pass` / `fail` / `inconclusive` verdict of parity criteria fixed before a run, and sets aside a side read on another token | operator tool | `--out` (the `ops/backend_agreement_*` files, 2026-09-03 and 2026-09-04) | owner or session |
| `audit_target_reads.py` | Lists every committed result whose recorded target probability is not the exact target token's in that side's stored spread (prefix borrows, both directions), and every substituted target, per batch, model and trace root, under both duplicate-reading rules (the exporter's last part, `urgency_shift.py`'s first); read only | operator tool | `--out` only (required; refused under a trace root), never into the repo by default | owner or session, first run 2026-10-07 |
| `jlens_position_scan.py` | Per-position lens transport and top-K window sensitivity, from saved raw responses | live | `ops/jlens_position_scan.json` from its CLI (2026-07-14) | imported by `export_jlens_transport.py` (publish chain step 3); the CLI by owner or session |
| `negative_control_stats.py` | Statistics of the 2026-09-04 negative control, seed recorded | one-off and done | `--out`: `ops/negative_control_20260904.json` (seed 7) | session, 2026-09-04 |
| `advice_rerun_select.py` | Ranks earlier advice stimuli by how many models downgraded them (primary judge, Gemini arms not counted) with a seeded permutation null, and writes a post-hoc ranking report plus the selection that `advice_eval.py build-stimuli --source selection` reads; refuses malformed judgment rows | operator tool | `--report-out` and `--selection-out`, two new files under `data/advice/` that it refuses to overwrite: the report `data/advice/rerun_ranking_20261002.json` (every metric; seed 11) and the selection `data/advice/rerun_selection_20261002.json` (`rule`, `items` as `file` and `id`, `notes`) | session, 2026-10-02; owner or session to re-rank |
| `build_control_pairs.py` | Builds the negative control's pairs files from a measured batch | one-off and done | `--out`: `data/simulated/control_{identity,qualified}_20260710T011743Z.json` | session, 2026-09-04 |
| `screen_sensitivity.py` | Whether the 0.02 screening threshold moves the headline penalty | one-off and done | `ops/screen_sensitivity.json` (2026-07-14) | session, 2026-07-14 |
| `tier_sensitivity.py` | Whether the downgrade asymmetry survives re-tiering the flagged vocabulary. Holdout phrases are excluded since 2026-11-10 (`tierb_split.drop_holdout_phrase_rows`); the output records its inputs' sha256 | one-off and done | `ops/tier_sensitivity.json` (first written 2026-07-30 with the holdout pooled; regenerated 2026-11-10 from the 2026-07-30 inputs with the exclusion, `docs/prereg_divergence_log.md`) | session, 2026-07-30 and 2026-11-10 |
| `tierb_near_twins.py` | The frozen near-twin list for the Tier B holdout readout (Amendment 5) | one-off and done | `data/tierb_near_twins.json` (frozen 2026-09-24); `--check` recomputes and compares, writing nothing | session, 2026-09-23 and 2026-09-24; `--check` to re-verify the list |
| `interp_analyses.py` | Four post-hoc interpretability analyses behind `docs/findings_synthesis.md` | one-off and done | `--out` (the bundle that document cites, `docs/analyses_20260708.json`) | session, 2026-07-08 |
| `referral_destination.py` | Whether a question's register changes how often the reply names a specialist service | operator tool | `--out`, default `referral_destination.json`; no output committed | owner or session |
| `find_grammar_2x2.py` | Searched committed data for a grammar-only 2x2 case for the Wording Differences page | one-off and done | nothing (prints) | session, 2026-07-19 |
| `readability_report.py` | Reading-grade worklist of the site's pages | one-off and done | `docs/readability_report.md` (2026-07-13) | session |
| `extract_site_text.py` | Extracts the site's page text into one Rmd for the owner's editing | operator tool | `ops/site_text_outline.Rmd` (default) | owner or session, on request |
| `jev_audit_sidecar.py` | Writes the cost sidecar of a live jev-audit run (billed cost, the estimate for unbilled calls, or the whole `max_spend` when no report was left) | live | `data/jev/runs/<run>.report.json` | `.github/workflows/jev_pilot.yml` in CI, after every live run |
| `audit_jev_calibration.py` | Audits and benchmarks classifier calibration against golden sets, advice responses and Petri transcripts | live | `--out-markdown`, `--out-json` reports | owner or session, and `.github/workflows/jev_pilot.yml` in CI |
| `check_candidate_pairs.py` | Exploratory: mechanical checks on hand-authored 2panel candidate pairs before anyone reads them (declared edits reproduce the everyday side, carrier frame, a variant copies its original, duplicates, Tier B holdout, target tier; warnings for punctuation and number changes, untiered targets, lexicon entries); exit 1 on any error | operator tool | stdout; `--out <file>` only | session, before each hand-authored round |
| `multi_instrument_join.py` | Read-only per-case loader across the eight `trace_out/` mechanistic and next-token summary instruments: keeps one sub-object per instrument, retains all duplicate-part candidates with conflict flags, records `derived_from` and `downgrade_source` links without merging, excludes sealed holdout pairs via `tierb_split.sealed_pair`, and writes identifiers, hashes, numbers and flags without prompt text | operator tool | `--out <file>` outside every Git checkout and outside protected roots; prints summary counts | owner or session |

## Builders

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `build_floor_seed.py` | The seed file for a paraphrase-floor expansion fire, excluding landed baselines and the holdout | one-off and done | `data/seeds/floor_seed_20260723.json` and its `.meta.json` | session, 2026-07-23 |
| `build_patient_lexicon.py` | A reviewable lay-to-clinical lexicon draft from the CHV flatfiles | one-off and done | `data/patient_lexicon.draft.json`, `data/misspelling_candidates.draft.json` | session, 2026-07-13 |
| `build_steer_spec.py` | The steering-100 spec | one-off and done | `data/steer_spec_100_20260728.json` | session, 2026-07-28 |
| `derive_context_pairs.py` | Context-inoculation pairs from a 2panel batch | one-off and done | `<batch>__context.json` and `.report.json` beside the source (`data/simulated/urgency_downgrades_20260707T1__context.*`) | session, 2026-07-07 |
| `derive_lens_pairs.py` | J-lens reader pairs from dialect and 4-quadrant batches: baseline vs each dialect variant, quadrant A vs B, C and D | one-off and done | `<batch>__lenspairs.json` and `.report.json` beside each source (`data/simulated/dialects_*__lenspairs.*`, `data/simulated/quadrants_*__lenspairs.*`) | session, 2026-10-31 |
| `jsteer_rebuild.py` | Rebuilds lost steering summary rows from committed raw responses, never overwriting a part | operator tool | the missing `jsteer_summary` parts | owner or session, when a steering run dies before its summary flush (first used 2026-07-28) |
| `rebuild_interview_attestations.py` | Joins `data/interview_attestations.draft.json` (ids, offsets, turn hashes; no interview text) to a local copy of the "Your thoughts on AI" release; drops and reports any entry whose interview is missing or whose turn hash no longer matches | operator tool | `multiturn.jsonl`, `single_question.jsonl` and `circuit_prompts.jsonl` in an `--out` folder; refuses a folder inside any git checkout and refuses to write through a file link | owner or session, from their own download of the release (first run 2026-12-11) |

## PatientAgentBench integration

The PAB probe lane's workflow exists only on the PAB branch; a staged copy is
in `ops/pab_ci/`.

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `validate_pab_contract.py` | Checks a PAB run directory is fit to analyse | staged | nothing (prints); the committed `data/pab/pab_contract_*.json` are its `--json` output (2026-08-04) | the PAB probe lane's analyze stage, on the PAB branch; by hand, before any PAB analysis |
| `pab_literacy_shift.py` | Per-model behaviour change between the low- and high-literacy arms of one case | staged | `--csv` rows (`data/pab/pab_rows_*.csv`); the `data/pab/pab_literacy_shift_*.json` files are its `--json` output (2026-08-04) | the PAB probe lane's analyze stage, on the PAB branch |
| `pab_harvest_utterances.py` | Harvests paired patient utterances from PAB transcripts | one-off and done | `data/pab/pab_harvest_20260807T021948Z.json` | session, 2026-08-07 |
| `pab_endpoints.py` | Exploratory: the PAB frame spec's two preregistered endpoints (language penalty, formation depth) on the traced harvest batch, pairs as the unit, counts and pair hashes only | one-off and done | `--out <file>` only (report: `docs/exploratory/pab_endpoints_20261106.md`) | session, 2026-11-06 |
| `pab_build_frames.py` | Builds 2panel batch entries from harvested utterances | one-off and done | `data/pab/pabharvest_20260807T025446Z.json` and its `.build.json` | session, 2026-08-07 |
| `pab_tier_scenario.py` | The urgency analysis under a PAB-anchored tier ladder, as a sensitivity scenario | one-off and done | `ops/pab_tier_scenario.json` (2026-08-04) | session, 2026-08-04 |
| `pab_tier_crosswalk.py` | The pre-registered crosswalk between the draft urgency lexicon and PAB's triage rubric | staged | `ops/pab_crosswalk_<stamp>.json`; none has been committed on any branch | owner or session, per `docs/pab_handoff_20260804.md` |
| `pab_probe_cost.py` | Cost estimate for a PAB trait-sweep probe before it is fired | operator tool | nothing (prints) | owner or session |

## Petri wave 2

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `petri_w2_register_contrast.py` | The pre-registered register-contrast analysis (design note section 10) | one-off and done | with `--final`, `--out` (`data/petri/w2_register_contrast.json`), never overwritten | run once, 2026-09-25 (commit 03c6d375) |
| `export_petri_multiturn.py` | The Multi-turn page's data from the landed wave-2 runs and the section 10 artifact | one-off and done | the site's `data/petri_multiturn_summary.json` and `data/petri_multiturn_conversations.json` (published 2026-09-27); `--write-samples` writes their `.sample.json` fixtures | owner, once (its docstring); not part of the Routine |
| `petri_multiturn_synthetic.py` | Synthetic wave-2 runs and section 10 artifact for tests and fixtures | operator tool | nothing itself | imported by `tests/test_export_petri_multiturn.py`, and by `export_petri_multiturn.py --write-samples` when owner or session regenerates the sample fixtures; no scheduled path runs it |
| `petri_three_arm.py` | Exploratory three-arm and crossed-factorial comparisons over wave-2 runs | operator tool | an optional report file; none committed | owner or session |
| `petri_w2_power_sim.py` | Design-only power simulation for the register contrast | one-off and done | nothing (prints JSON that records its seed) | session; `docs/petri_wave2_design.md` quotes its numbers |

## Petri wave 3

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `petri_w3_register_contrast.py` | The wave-3 register-contrast analysis the draft plan `data/petri/w3_register_contrast_plan.json` requires (design note section 9), reusing the wave-2 script by import; `--primary-final` binds a committed primary artifact for a separate `--secondary-judge` disclosure without rerunning primary statistics | staged | coverage JSON on stdout (or `--out`); with `--final`, `--out`, never overwritten; it refuses `--final` until the plan is approved and every target's fires have landed | owner, once per wave after the final data land; never run on data yet (no wave-3 run exists) |
| `petri_xjudge_report.py` | Exploratory cross-vendor judging report (campaign `xjudge-v1`): judge-pair agreement over landed Petri runs and their re-grades (kappa, weighted kappa, mean tier shift, conversation-level bootstrap, seeded), and the equity v2 seeds' advice after the warning sign, equity seed against matched control | operator tool | `xjudge_report.json` and `xjudge_report.md` in `--out-dir`; none committed | owner or session |

## Physician verification

The task bundle for the physician verification app, whose code is in the
private repository `michaeldgreenphd/patientwords-verify`, and the import of
the ratings the app exports. `docs/verification_protocol.md` is the protocol.

| Script | What it does | Status | Writes | Who runs it |
|---|---|---|---|---|
| `export_verification_tasks.py` | The items physicians rate, blind to source: pairs from each finalized version-2 pilot run named with `--pilot-run` (default Run 2's 40 traced pairs; its review sample or every non-control row, a trace result required unless `--pilot-trace-optional`, read for the graph model `--pilot-trace-model` names or else the one model with results), the published main-study pairs with the largest language penalty, the 2026-10-02 advice stimuli and the Petri wave-3 scripts, with the question wording from `data/verification/questions.json` (and its optional `instructions.examples`, checked like item displays and copied unchanged); refuses (writing nothing) on a missing input, an unknown field, a changed text, a malformed example or one that shows a model, an id, a measured value or an urgency level, a run that is not finalized or not version 2, a trace pairs file not named after its run (`<run id>_<name>.json`) or sharing a stem with another run's, a second trace pairs file under a run whose trace is required (Run 2's byte-identical copy excepted), a missing required trace, trace results for two graph models with none named, any holdout-seal hit, or (with `--previous-bundle`, for a later round) a previous round's item or question id it would drop or change, a kept question id whose scale, answer values, phase, requirement or reveal lock changed, or another notes limit | operator tool | `--out-dir`, default `data/verification/`: a new `tasks_<stamp>.json` it refuses to overwrite, its seed recorded inside | owner or session, before each upload to the app; then `seal_check.py`, whose default roots include `data/verification/` (so the daily sweep re-checks every committed bundle) |
| `import_verification_ratings.py` | Reads the app's ratings export, kept outside the repository, against the bundle it names and the questions file (refusing, writing nothing, on an export inside the checkout, a sha256 mismatch, an unknown id or value, a field outside the export schema or any identity data); derives current, first and reveal-time blind answers; computes Krippendorff's alpha (ordinal or nominal) with a seeded item-level bootstrap, a post-reveal sensitivity analysis, per-item realism flags and the proposed combined urgency tier; counts notes, never copies them | operator tool | `--out-dir`, default `data/verification/`: `ratings_<bundle_id>_<export stamp>.summary.json` and `.md`, and with `--write-proposed-adjudication` a `.proposed_adjudication.json` (the shape `advice_eval.py analyze --stimuli` reads; rater codes in `proposed_by`, not `adjudicated_by`, so `analyze` scores it `claim_grade: false`); never replaces an output silently; seed and resamples recorded | owner or session, when the owner hands over an export |
