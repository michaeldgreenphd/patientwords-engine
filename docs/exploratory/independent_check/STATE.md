# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv`.
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | running since 2026-12-24 01:20 UTC on the raw files of lead commit `19d19dec` (`scripts/independent_check/blind_folder.py`, `RECOMPUTE_SPEC.md`) |
| 2 | Boring explanations: plan, tests, disputes, labels | plan committed at `22164c62` (`JOB2_PLAN.md`); four workers run its tests; two readers rate every sentence for A7 and A8 (`sentences_deck.py`) |
| 3 | Five blind readings of every reply | deck being built |
| 4 | Every citation against its source; closer work | running: four workers on the sources, one on newer or closer work |
| 5 | Mock review, two rounds | waits for the next saved version of the private paper |
| 6 | Private submission drafts and an anonymous package | not started |
| 7 | At least 15 ideas, two critics each, three chosen | a search of the last six months is running |
| 8 | Killing tests, then depth | not started |
| 9 | Second private page | not started |

## Next step

When the workers of 01:20 UTC are back: compare the two recomputations with the paper (Job 1), join the ratings to the next words (A7, A8), check the decisive tests by a second route, then attack, defend and judge each serious objection. If the work was cut off: the workers' folders are on a container that may be gone; start them again from `RECOMPUTE_SPEC.md` and `JOB2_PLAN.md`.
