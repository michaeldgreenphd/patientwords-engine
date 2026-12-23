# Exploratory condition test

Branch `astra/chil-concept-test` was created on GitHub at `06f9531283861f13217244870767d3b51723889f` (PR #219). Draft target is `claude/project-thread-yipj9h`. No site output or study collector.

## Done

- 2026-12-23 21:20 UTC. Confirmed public via GitHub before branch creation. Read repository rules and the worked examples, methods, decisions and results. Checked the primary J-lens report, answer-direction critique, independent replication and NNsight tutorial. Identified the three published lens files and SHA-256 digests.
- Confirmed the fixed-expiry Petri failure on the unchanged base. First check of `gemini/chil-sources` found no ref. Recheck before the Stage 3 freeze, by 2026-12-24 18:00 UTC.

- Froze [the plan](PLAN.md), word lists, readout choices, control seeds, reader prompts, source hashes and lens pins before requesting any job. Baseline quick and workflow checks passed (174 passed, three non-push workflows skipped).

- Added the read-only workflow and request validator. actionlint 1.7.9 and all 13 offline request tests passed. The existing workflow checks had 71 passes and three expected skips. No request file yet.

## Jobs and next action

No measurement request or jobs yet. Used 0 of 3,000 runner minutes. Count each job, including failures, rounded up. Reserve time for the draft PR checks. Next implement and verify calibration. Only then push a separate Stage 0 request.
