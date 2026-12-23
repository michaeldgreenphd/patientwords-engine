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

- Replies after each repair: runs 51249110105, 51259899628 and 51267741170 (`raw/repairs-*.json`, 810 replies), read blind in two lots (`reading/repaired.json`, `reading/repaired-2.json`), counts in `replied.json` (entries 39 to 41).

## Running

Run 51276018476 landed whole except 14 rewordings, which were requested again at 09:20 UTC as `reworded-5..8` (DECISIONS 45). 2,073 of 3,000 runner minutes were used before that request. Its rules: `review_plan.json`, DECISIONS 42 and 43.

## Next action

1. The replies of `reworded-1..4` and `controls-1..2` are read (lot `review`). Read `reworded-5..8` blind (lot `review-lot-2`; `review-2.json` is another file); then run `replied`, `reviewed`, `grid`.
2. One revision of the paper with the points of both reviewers. Update the artifact.
3. Draft pull request, memory note, Google Drive upload last.
