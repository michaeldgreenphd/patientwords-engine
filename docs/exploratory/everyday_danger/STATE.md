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

## Next

1. Job 2: `kind: ndif`, `task: replies` for Inkling, Gemma and Qwen (`scripts/everyday_danger/replies.py`), first asked for
   in run 51518499227; then blind reading by fresh agents (SCORING.md section 3, `cards.py`, `decks.py`, `score.py`), group
   counts, 20 new replies for each situation in group 3.
2. Job 3: `PLAN_KNOWS.md` is written. Ask for `task: inside` (parts `messages` and `questions`) and for the reply arms
   `meaning` and `meaning_here` with five draws. The place before the first step needs the reading of Job 2 first.
3. Job 4: write `PLAN_FIX.md` before the first run.
