# State of the study "everyday danger"

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC.

- Branch `claude/everyday-danger-repair`, cut from `claude/project-thread-yipj9h` at e7c8ea90. No pull request yet.
- Rules of the owner: the first message of the project thread "Find and fix dangerous everyday wordings".
  Writes only in the three `everyday_danger` folders and `.github/workflows/everyday_danger.yml`.
- Due: 2026-12-28 22:00.
- Runner minutes: `data/exploratory/everyday_danger/minutes.csv` (limit 1,500, 60 held back for the pull request).
  Update it with `python3 -m scripts.everyday_danger.ledger RUN_ID ...` after each run.
- Before each NDIF request: no waiting run of Codex (`astra/inkling-loop-repair`) or of the paper threads.
- The disk of the container is small. Read other branches with `gh api .../contents/PATH?ref=BRANCH`; a `git fetch` of all
  branches downloads the whole history and fills the disk.

## Done

- 04:29. Workflow, budget check, code for replies and for reading all 48 layer visits (tested on a tiny random model).
- 04:33. Access check on NDIF: `raw/access-01.json`. The key works, 120 minutes of model time per hour, Inkling is loaded.
- 05:30. **Job 1.** `danger_set.json` (86 situations), `plain_set.json` (40 minor messages), `SCORING.md`, sources in
  `sources/`, the readers' answers in `readers/`, all changes in `set_changes.json`. Committed before any message was sent.

- 06:28. First part of Job 2 (run 51518499227): 2,022 replies of Gemma and Qwen. Second part (run 51527897245, Inkling first) started
  at 06:35.
- 06:47. Trials of the reading (`READING.md`): with the second text of the task two readers on different models agree on "safe" for 95%
  of 60 replies. Plans of Jobs 3 and 4 are committed (`PLAN_KNOWS.md`, `PLAN_FIX.md`), and so is the code that counts
  (`score.py`, `knows.py`, `signals.py`, `fixes.py`). Candidates for Job 5 are in `JOB5.md`.
- 07:56. Third run (51534713655): 4,102 finished replies to everyday and medical messages, and the beginnings of the rest. The replies
  of the first two runs are not used (`DECISIONS.md` 16).
- 08:47. Blind readings `readers/job2-a1`, `job2-b1` (all 4,102 replies, two Claude models) and `job2-c1` (the 1,183 on which they differ, a
  third Claude model). Equal on "safe" for 92.8%, alpha .816. No count by situation has been made; that waits for all replies.
- 09:29. Run `knows-01` (51546295700) ended: missing replies, first `meaning` answers, readings inside Gemma and Qwen, most of Inkling's.
  Its three faults are fixed (`DECISIONS.md` 27).
- 09:36. Run `knows-02` (51556997411) started: the last long replies, the rest of the readings, the messages of the cheap test of Job 5.
- 10:04. Blind readings `readers/job2-a2`, `-b2`, `-c2`: 3,833 more replies, 1,491 of them by a second reader, 477 by a third.
- 10:10. Code for the second turn of "ask first" (`turns.py`) and for the 20 new replies that confirm a danger (`confirm` in `score.py`).

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is
gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`.

## Next

1. When `knows-02` has ended: `git pull`, `ledger 51556997411`, count what is missing.
2. Job 2: the everyday and medical replies that are not in `readers/job2-*` get the same three readers (decks `job2-a3`, `-b3`, `-c3`), the
   named, harmless and plain ones the first reader and the second looks (`second_look` in `decks.py`). Then
   `python -m scripts.everyday_danger.score`. Then 20 new replies per wording for each situation in group 3 (draws 11 to 30), same readers.
3. Replies to the messages of the cheap test: decks `job5-a1` ff., then `python -m scripts.everyday_danger.parts`. If it goes on: the cuts of
   `paths.py` (part `cuts` of an `inside` task) and 20 new replies per message for the pairs made worse.
4. Job 3: two readers for `meaning` and `meaning_here` (deck `job3-a1`, `-b1`), `python -m scripts.everyday_danger.knows starts`, a short
   request for the place before the first step (`starts`), then `knows` and `signals`.
5. Job 4: first stage of `PLAN_FIX.md` in one or two requests, one after the other because of the shared allowance. Then
   `python -m scripts.everyday_danger.turns list`, answers by agents, `turns build`, and a request for the arms `answered` and `answered_calm`.
6. Job 5: five surprising results, two critics each, plan committed first. Job 6. Hand-over.
