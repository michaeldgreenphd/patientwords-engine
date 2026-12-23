# State of the worked-examples run

Exploratory. This file records what is done, run identifiers, minutes used, workflow names and the exact next action. It holds no manuscript text.

- Branch: `claude/project-thread-yipj9h` (the branch name given to this session), cut from `astra/cs221m-weekend` at `c74dde22`.
- Workflow: `.github/workflows/wording_examples.yml`. Request file: `data/exploratory/wording_examples/run_request.json`.
- Runner minutes: `data/exploratory/wording_examples/minutes.csv` (limit 3,000). Update it with `python -m scripts.wording_examples.minutes RUN_ID` after each run.

## Done

- Repository rules read. Repository confirmed public on 2026-12-23.
- Model files listed (runs 51228867544, 51229179971). Source search and related work finished (`related_work.csv`).
- Screen: 887 distinct pairs, 271 changes of the leading word (run 51230085814). Examples, rewordings, questions and `METHODS.md` committed before any internal run.
- Next words, rewordings and two more models; lenses, sparse features, patching, concept check (`results.json`).
- All 20 attribution graphs. Runs 51240978993, 51244591623 and 51247961413 brought the last ones in.
- Repair plan and next words after every repair: run 51244804264, `repairs.json`. Rewrites judged by two readers: `reading/rewrites.json`.
- Word starts completed (run 51245748194, `raw/next-starts.json`).
- Feature names: `feature_picks.json`, `feature_labels.json`, two blind readers in `reading/features.json` (168 of 178 agreed).
- Grid of methods by examples without the reply row: `grid.json`.
- First adversarial review with five fresh readers: `reading/review-1.json`. Fixes are entries 27 to 31 of `DECISIONS.md`.
- Control run 51253965762: mild medical terms, plain phrases, long duration (`controls.json`, entry 32).
- Chat replies: runs 51234154083 and 51235283516 (`raw/replies-1.json`, `raw/replies-2.json`, 25 questions with 11 replies each). GitHub marks both jobs as failed because of an error in the last save; the replies are whole (entry 33).

## Running on 2026-12-23, 05:35 UTC

- Run 51249110105: chat replies after each repair, five jobs (started 04:41, limit 120 minutes). Expect the mark "failed" at the last save.
- The run of the current `run_request.json` (`replies-3`): four questions about the meaning of a term.

Results of a run reach the branch when all of its jobs have ended. To bring in the finished jobs of a run that is still going, push a request with `"jobs": []` and `"collect_from": [RUN_ID]`.

## Next action

1. Two blind readers code the replies (`reading split`, readers, `reading join replies`), a third compares the problem they name with the true problem; then `python -m scripts.wording_examples.grid`.
2. When run 51249110105 ends: pull by name, run `minutes`, read the repair replies the same way under the name `repaired`.
3. A fresh reader recomputes every number in the figures from raw output.
4. Paper saved as a private artifact, two CHIL-style reviewers, one revision, draft pull request, memory note, Google Drive upload last.
