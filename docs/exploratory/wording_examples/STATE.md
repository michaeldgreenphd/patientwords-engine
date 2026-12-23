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

- The four questions that ran out of time: run 51256693558 (`raw/replies-3.json`).
- Replies read blind and compared with the true problem: `reading/replies.json`, `replied.json`, reply row of `grid.json` (entries 35 and 36).
- Fresh readers recomputed 872 figure numbers from raw output: `reading/review-2.json`, entry 38.
- First full draft of the paper saved as a private artifact on 2026-12-23, 05:46 UTC.

## Running on 2026-12-23, 06:05 UTC

- Run 51249110105: chat replies after each repair, five jobs (started 04:41, limit 120 minutes). Expect the mark "failed" at the last save.
- Run 51259899628: the pushes that did not fit in the first run, four jobs (started 05:50, limits 45 to 60 minutes; entry 37).

Results of a run reach the branch when all of its jobs have ended. To bring in the finished jobs of a run that is still going, push a request with `"jobs": []` and `"collect_from": [RUN_ID]`.

## Next action

1. When both runs end: pull by name, run `minutes` for both, list which conditions are missing, read the repair replies the same way under the name `repaired`.
2. Two CHIL-style reviewers, one revision, the artifact updated, draft pull request, memory note, Google Drive upload last.
