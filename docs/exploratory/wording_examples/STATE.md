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

- Checks after the second review: runs 51276018476 and 51295295923 (`raw/controls-*.json`, `raw/reworded-*.json`, `raw/scan.json`, `raw/next-review.json`), read blind in two lots (`reading/review.json`, `reading/review-lot-2.json`), `reviewed.json` (entries 42 to 46).
- The one revision of the paper is written and compiled. Three fresh readers checked 574 numbers and claims; one counting error was found and fixed (entry 48).

- The private artifact was saved again with the revised paper on 2026-12-23, 10:17 UTC, and once more after this file's last commit.
- Draft pull request 219 opened against `astra/cs221m-weekend`. Its checks fail on one older test that is not part of this branch (entry 49).
- Project memory note written.

## Running

Nothing. All model runs are finished: 2,165 of 3,000 runner minutes, failed jobs included. The pull request checks took 43 minutes for the first commit; the commit that holds this line adds about as many, so the total is about 2,250.

## Next action

1. Google Drive upload, the last action of the run. If the final message does not name the folder, check Google Drive before uploading again.
2. Then nothing is left for this run. Open points are the owner's: a clinician's check, a check by a speaker of African American English, coauthors, the expired test of entry 49.
