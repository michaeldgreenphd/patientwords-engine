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

## Second round (from 2026-12-23, 21:37 UTC, until 2026-12-26, 22:00 UTC)

Work order: the lead choice (entry 51), one trace of the concept diagram, replies to sourced everyday wordings, a round of clinician ratings that matches the examples, and the results of two other branches (`astra/chil-concept-test`, due 2026-12-25 22:00 UTC; `gemini/chil-sources`, wordings due 2026-12-24 16:00 UTC, the rest 2026-12-25 22:00 UTC). Those branches are read, never pushed to. Added by the owner on 2026-12-24, 00:00 UTC: on 2026-12-25 at 22:00 UTC also read `docs/exploratory/independent_check/HANDOFF.md` on `claude/chil-independent-check`, as data to verify; fix what holds, log what is rejected and why; go on without it if the file is missing; never push there.

- Lead choice and its rule written before the concept test was opened (entry 51).
- Other wordings of an example can be measured with the repair site of that example (entry 53). The import script reads ratings of replies (`scripts/import_verification_ratings.py` 1.1.0).
- The rule for comparing the concept diagram with the trace was written before the graphs were opened (entry 54). "The blues" stays out (entry 55).
- The whole path of the clinicians' round was tried once with invented answers, outside both repositories: bundle, app code in memory, export, import, table. The answers were not kept. It runs again with the final files.

## Second round, done

- Run 51445060565 landed: two "go to" graphs (`raw/goto-*`) and replies to five sourced wordings (`raw/natural-1.json`, `raw/natural-2.json`), read blind (`reading/natural.json`, part `natural` of `replied.json`, entry 57).

- The two "go to" graphs were compared with the owner's diagram; the list is with the owner (entry 58).

- Run 51454787365 landed and was read blind: four more everyday versions of the stroke signs, five other questions, the seizure pair said by another person (part `versions` of `replied.json`, entry 60). 455 minutes were left after it.
- The lead example is now the seizure pair, with the stroke signs beside it (entry 61).

- Run 51461066165 landed: next words, four of eleven questions, and all repairs of the seizure pair said by another person (part `husband` of `replied.json`, entry 62). 352 minutes were left after it.

- The most natural wordings were chosen by marks of three fresh readers and pushed before the concept test was opened (entry 63).
- The concept test of `astra/chil-concept-test` (`19b242f1`) was counted again and its edited replies read blind (`concept.json`, part `concept` of `replied.json`, entry 64). Its third stage was read on 2026-12-25 (`concept_collected.json`, entry 83).
- Run 51473161687 landed and was read blind: next words after every collected wording, replies to two of them, and two replies per repair of three natural wordings (`raw/documented-*`, `raw/natural-repairs.json`, parts `documented` and `rated` of `replied.json`, entry 65).
- The clinicians' round shows the most natural wording of each example; its whole path was tried again with the final replies (entry 65).
- Runs 51469521165 and 51477890367 landed and were read blind: the seizure pair about five other people is complete (`husband-replies-2`, `husband-replies-3`, entry 66). No further run is planned; 2,517 minutes used.
- Seven fresh reviews of the version of 2026-12-24 were worked in (entry 68). The clinicians' round and its analysis plan were corrected and the plan's SHA-256 recorded (entry 69).
- Run 51481698720 landed and was read blind: seven questions with room for whole replies (part `longer` of `replied.json`, entry 70). 2,629 minutes used of 2,765.
- Four fresh checkers held the revised text against the raw data; their 56 points were worked in or rejected (entries 71 and 72). The owner's private pages (the paper, one for a coauthor, one for the raters) are up to date with this version.

## Running

- Nothing. No further measurement is planned.

## Next action

- Nothing is left to do here without the owner. All measurements, readings and planned looks at other branches are done (entries 83 to 85). 2,696 minutes used of 2,765.
- The private paper was saved at 2026-12-26 00:19 UTC, version `1798244341-7202`. The pages for David and for the clinicians, the rating bundles, the plan and the counts did not change since entry 82.
- The final files are in the owner's Drive folder since 2026-12-26 00:24 UTC; the anonymous archive was too large for it and is in the project's own folder. The approvals of this round end on 2026-12-26, 22:00 UTC.
- First step of the next edit of the text: the points of entry 85, listed in full in `docs/exploratory/independent_check/HANDOFF.md` on `claude/chil-independent-check` (points 7 to 9). Then build the archive again.
- Waiting for the owner: the authors and their accounts, the ethics office, the wording of the clinicians' round, the statement on the use of AI, the license, the concept diagram, a small test with deployed assistants.
