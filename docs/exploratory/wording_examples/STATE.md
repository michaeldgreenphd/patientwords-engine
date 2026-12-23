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

## Running on 2026-12-23, 04:50 UTC

- Run 51234154083: only job `replies-1` left (started 03:05).
- Run 51235283516: only job `replies-2` left (started 03:12).
- Run 51249110105: chat replies after each repair, five jobs (started 04:41).

Results of a run reach the branch when all of its jobs have ended. To bring in the finished jobs of a run that is still going, push a request with `"jobs": []` and `"collect_from": [RUN_ID]`.

## Next action

1. When the runs end: pull the branch by name; run `minutes` for 51234154083, 51235283516, 51247961413 and 51249110105; run `python -m scripts.wording_examples.summary`.
2. Two blind readers code the replies: `python -m scripts.wording_examples.reading split FOLDER replies replies-1 replies-2`, then the readers, then `reading join replies`; then `python -m scripts.wording_examples.grid`.
3. The same for the repair replies.
4. Stage E: five fresh reviewers. Fix or drop.
5. Stage F: private artifact, two CHIL-style reviewers, one revision, draft pull request, memory note, Google Drive upload last.
