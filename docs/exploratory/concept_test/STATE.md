# Exploratory condition test

Branch `astra/chil-concept-test` was created on GitHub at `06f9531283861f13217244870767d3b51723889f` (PR #219). Draft target is `claude/project-thread-yipj9h`. No site output or study collector.

## Done

- 2026-12-23 21:20 UTC. Confirmed public via GitHub before branch creation. Read repository rules and the worked examples, methods, decisions and results. Checked the primary J-lens report, answer-direction critique, independent replication and NNsight tutorial. Identified the three published lens files and SHA-256 digests.
- Confirmed the fixed-expiry Petri failure on the unchanged base. First check of `gemini/chil-sources` found no ref. Recheck before the Stage 3 freeze, by 2026-12-24 18:00 UTC.
- Froze [the plan](PLAN.md), word lists, readout choices, control seeds, reader prompts, source hashes and lens pins before requesting any job. Baseline quick and workflow checks passed (174 passed, three non-push workflows skipped).
- Added the read-only workflow and request validator. actionlint 1.7.9 and all 13 offline request tests passed. The existing workflow checks had 71 passes and three expected skips. No request file yet.
- Implemented Stage 0. Offline tests passed (16) including nonorthogonal swaps, tie and failure rules, control norms, rank deficiency and workflow checks. Verified every preselected token on the three published vocabularies.

## Jobs and next action

Stage 0 [run 51442782574](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51442782574), request `cfafbed52`. Used 0 minutes settled, at most 79 pending of 3,000. Next verify the uploaded files and all lens and self-copy checks, record minutes and freeze settings. No health inference yet.
