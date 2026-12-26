# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv` (885 used; the runs are finished).
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-26, 01:22 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done: `JOB1.md`. 2,847 numbers, none printed wrong. Every later version up to 26 December, 00:19 UTC, was checked as well (private) |
| 2 | Boring explanations: plan, tests, disputes, labels | done: `JOB2_PLAN.md`, `JOB2_TESTS.md`, `VERDICTS.md` |
| 3 | Five blind readings of every reply | done: `JOB3.md`, `MOST_DISPUTED.md` |
| 4 | Every citation against its source; closer work | done (private). All nine faulty passages are changed in the paper, and six of the eight close papers that we named are cited. Seven entries of the reference list are left |
| 5 | Mock review, two rounds of six, three area chairs | done (private). The third area chair read the version of 20:04 UTC |
| 6 | Private submission drafts and an anonymous package | done. Drafts and package fit the paper of 26 December, 00:19 UTC (private). The drafts were corrected after a fresh check |
| 7 | At least 15 ideas, two critics each, three chosen | done: `IDEAS.md` |
| 8 | Killing tests, then depth | done: `plans/RESULTS.md`, plans A to I, critics and dead ends. Plan I counted again on commit `3aa71356` of the other study |
| 9 | Second private page | done, corrected after three rounds of fresh readers: https://claude.ai/artifact/W4dd7SdHkGkRC52ZNkgY4f |
| | First private page (BREAK) | done, brought up to the paper of 26 December, 00:19 UTC: https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq |
| | `HANDOFF.md` | handed over on time (fifth version, 25 December, 02:44 UTC). The sixth version of 26 December says which of its points the paper has taken. It was corrected once after a fresh check |

## Next step

All nine jobs are finished. If Michael writes "continue", repeat nothing from the table.

1. The paper waits for Michael: ethics office, authors, clinicians' round, licence, own checks. The first private page lists them by date. The lead thread keeps the version of 26 December, 00:19 UTC, until then. It has logged points 7 to 9 of the handover for its next edit.
2. If a newer version of the paper than 1798244341-7202 exists, compare it file by file with that one, count every changed number again, and build the package again if a number or a table text changed.
3. The next experiment on the new direction needs Michael's yes, because the free minutes of this check are used up. The second private page describes it.
