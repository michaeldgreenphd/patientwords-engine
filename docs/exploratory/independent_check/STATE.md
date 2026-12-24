# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv` (885 used; the runs are finished).
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-24, 19:15 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done: `JOB1.md`. 2,847 numbers, none printed wrong. The two newer versions of the paper were checked as well (private) |
| 2 | Boring explanations: plan, tests, disputes, labels | done: `JOB2_PLAN.md`, `JOB2_TESTS.md`, `VERDICTS.md` |
| 3 | Five blind readings of every reply | done: `JOB3.md`, `MOST_DISPUTED.md` |
| 4 | Every citation against its source; closer work | done (private) |
| 5 | Mock review, two rounds | done (private). The second round read the paper of 24 December, 14:27 UTC |
| 6 | Private submission drafts and an anonymous package | done. The package fits the paper of 24 December, 16:06 UTC (private) |
| 7 | At least 15 ideas, two critics each, three chosen | done: `IDEAS.md` |
| 8 | Killing tests, then depth | done: `plans/RESULTS.md`, plans A to G, critics and dead ends. A recount of the study on `claude/everyday-danger-repair` stands there too |
| 9 | Second private page | first version made: https://claude.ai/artifact/W4dd7SdHkGkRC52ZNkgY4f. An independent check of its numbers comes next |
| | First private page (BREAK) | made: https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq. To be updated with the second round, plans F and G and the paper of 16:06 UTC |
| | `HANDOFF.md` | second version of 24 December, 18:56 UTC, for the paper of 16:06 UTC. The lead thread has it |

## Next step

1. First private page: fixes, reviews and claims for the paper of 16:06 UTC.
2. Two fresh checkers on both pages.
3. If the lead thread saves a newer paper before 26 December, 14:00 UTC: build the package again and check what changed.
4. Project notes, then the last message.
