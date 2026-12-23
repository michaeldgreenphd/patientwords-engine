# Exploratory condition test

Branch `astra/chil-concept-test` was created on GitHub at `06f9531283861f13217244870767d3b51723889f` (PR #219). Draft target is `claude/project-thread-yipj9h`. No site output or study collector.

## Done

- 2026-12-23 21:20 UTC. Confirmed public via GitHub before branch creation. Read repository rules and the worked examples, methods, decisions and results. Checked the primary J-lens report, answer-direction critique, independent replication and NNsight tutorial. Identified the three published lens files and SHA-256 digests.
- Confirmed the fixed-expiry Petri failure on the unchanged base. First check of `gemini/chil-sources` found no ref. Recheck before the Stage 3 freeze, by 2026-12-24 18:00 UTC.
- Froze [the plan](PLAN.md), word lists, readout choices, control seeds, reader prompts, source hashes and lens pins before requesting any job. Baseline quick and workflow checks passed (174 passed, three non-push workflows skipped).
- Added the read-only workflow and request validator. actionlint 1.7.9 and all 13 offline request tests passed. The existing workflow checks had 71 passes and three expected skips. No request file yet.
- Implemented Stage 0. Offline tests passed (16) including nonorthogonal swaps, tie and failure rules, control norms, rank deficiency and workflow checks. Verified every preselected token on the three published vocabularies.
- Stage 0 [51442782574](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51442782574) finished. Three verified ZIPs, 36/36 prompts, zero native and self-copy error. Base 8/12 (blocks 6–18, α 1.5), chat 9/12 (6–18, α 1), Qwen 10/12 (11–26, α 1). All random counts 0/12. [Frozen choices](../../../data/exploratory/concept_test/calibrated.json) use zero-based blocks. All pass. The 24 offline checks include the geometry, input, collector and relative-path freeze regression.
- Stage 1 implementation checked. All 27 offline tests pass, including the eight panels, both copy directions and exact whole-token scoring with protection for split words.
- Stage 2 generator ready. All 29 local tests pass, including 54 original question–arm combinations, cached prompt parity, replay scope and question sharing.
- Blind reader code and receipt checks pass locally (32 tests). Two reader models see shuffled reply text only. The audit covers the prior 275 coded replies. Companion checks on 2d0ff933 passed for contract, claims, seal and 23 pages.
- Stage 1 analysis checks the protected write against all 20 draws, all leader changes and copy/position integrity. All 37 offline tests pass, including threshold equality, negative gaps and erase sign.
- The scheduler now verifies arms and cross-job overlaps, including reader intervals. It ran without installed packages on the Stage 1 request. All 38 offline checks pass.
- Stage 1 [51444093595](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51444093595) finished. All six ZIPs and 27 rows verified, all self and batch differences zero. Across the six examples, lost leads were 6, 5, 2. Naming restored 5, 5, 1 and copying restored 6, 5, 1. Protected writes passed 0/6 in each model. Base cramp passed on a small gap with an unchanged care leader. Erase comparisons moved cramp leaders for base and Qwen. The source branch existed at 4a9240dd but the JSON was absent at 21:49 UTC.
- Scoring reuses the prior first and stricter rules with a joint follow-up flag for home steps. Both readers, greedy outcomes, gains, losses and all seeds stay distinct. Checked deck, code and chat alignment failures with synthetic fixtures. All 42 local tests passed.
- Exported Stage 0 and 1 tables, 324 and 5,292 rows, plus nine figure files. Native leaders match PR #219 on 27/27 Gemma and 27/27 Qwen prompts. All 702 ordered base lens top eights match. An independent CSV calculation reproduces the decision, all 46 local tests pass, and the table rebuild passes --through 1 --check.
- Started [the handoff](HANDOFF.md) with protocol choices, data dictionary, calibration and historical agreement. All 11 interim files rebuilt exactly and all local Markdown links resolved.
- Added the 18 model–example counts, per-case checks, cache and protection diagnostics, and a separate check for same-seed recoveries on which both readers agree. All 46 checks and repo-wide lint passed. The 11 interim outputs still match.
- 2026-12-23 22:20 UTC. Found the source file at [7c1a4354](https://github.com/michaeldgreenphd/patientwords-engine/commit/7c1a435483d1f7f93cd7864f81aabc0bd98c0933). Verified its Git blob and SHA-256. Checked 33 records, froze all 15 sourced phrases across five families, including three exact repeats and four disputed meanings. No effect filter. The 18 adapted rows remain in the original. See the handoff for article and G6PD handling. All 48 tests pass. No Stage 3 job requested yet.
- Validated the Stage 3 matrices offline for all 45 model–phrase pairs and 80 unique answer batches. The combined CSV separates the source's meaning labels from our reply readers. All 49 offline checks pass.
- Full offline suite at 14ec39e2 outside the sandbox Git marker completed with 8,907 passed, 33 skipped, one known Petri expiry. The extra disclosure sweep was clean. Two Stage 2 ZIPs verified byte for byte, 13 batches saved, zero cache disagreement. The final build will be tested again.

## Jobs and next action

Stage 2 replies [run 51447001769](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51447001769) in progress. 82 of 3,000 minutes settled, at most 1,084 pending. Next verify all 54 batches, then run both readers. Stage 3 is frozen at 7c1a4354 and awaits the Stage 2 results.
