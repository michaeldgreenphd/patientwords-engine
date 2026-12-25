# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv` (885 used; the runs are finished).
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-25, 03:20 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done: `JOB1.md`. 2,847 numbers, none printed wrong. Every later version up to 24 December, 23:02 UTC, was checked as well (private) |
| 2 | Boring explanations: plan, tests, disputes, labels | done: `JOB2_PLAN.md`, `JOB2_TESTS.md`, `VERDICTS.md` |
| 3 | Five blind readings of every reply | done: `JOB3.md`, `MOST_DISPUTED.md` |
| 4 | Every citation against its source; closer work | done (private); three more close papers added on 25 December |
| 5 | Mock review, two rounds of six, three area chairs | done (private). The third area chair read the version of 20:04 UTC |
| 6 | Private submission drafts and an anonymous package | done. The package fits the paper of 23:02 UTC, whose numbers are those of 21:59 UTC (private) |
| 7 | At least 15 ideas, two critics each, three chosen | done: `IDEAS.md` |
| 8 | Killing tests, then depth | done: `plans/RESULTS.md`, plans A to I, critics and dead ends. Plan I counted again on commit `3aa71356` of the other study |
| 9 | Second private page | done, corrected after three rounds of fresh readers: https://claude.ai/artifact/W4dd7SdHkGkRC52ZNkgY4f |
| | First private page (BREAK) | done, corrected after three fresh readers: https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq |
| | `HANDOFF.md` | fifth version, 25 December, 02:44 UTC, two of its private texts corrected at 03:19 UTC. The lead thread reads it on 25 December, 22:00 UTC |

## Next step

1. After 25 December, 22:00 UTC: look whether the lead thread saved another version of the paper. If so, compare it file by file with the version of 23:02 UTC (`1798153299-e617`), count every changed number again, build the package again if a number changed, and correct the first page.
2. Look once more at the Codex, Gemini and everyday-danger branches (last read at `a7406250`, `0513e42b` and `151b9b8d`; plan I is counted at `3aa71356`).
3. Project notes, then the last message, by 26 December, 14:00 UTC.
