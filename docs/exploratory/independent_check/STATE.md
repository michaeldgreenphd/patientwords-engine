# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv` (518 used before the run of plan E).
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-24, 11:57 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done: `JOB1.md`. 2,847 numbers, none printed wrong |
| 2 | Boring explanations: plan, tests, disputes, labels | done: `JOB2_PLAN.md`, `JOB2_TESTS.md`, `VERDICTS.md` |
| 3 | Five blind readings of every reply | done: `JOB3.md`, `MOST_DISPUTED.md` |
| 4 | Every citation against its source; closer work | done for the current version of the paper (private) |
| 5 | Mock review, two rounds | round 1 and the replies to it are done (private). Round 2 after the lead saves its next version |
| 6 | Private submission drafts and an anonymous package | first drafts done (private). Next: a fresh test of the package from an empty folder |
| 7 | At least 15 ideas, two critics each, three chosen | done: `IDEAS.md` |
| 8 | Killing tests, then depth | plans B and C ended; plans A and D read (`plans/RESULTS.md`); plan E written, its run waits until no run of the lead or Codex waits |
| 9 | Second private page | not started |

## Next step

1. Start the run of plan E (`build/run_request.json`, prepared list in `messages/`), then read it with `read_wide.py` and a new script for the odds.
2. Merge the corrections to the manuscript on the private side, publish the first private page, write `HANDOFF.md`.
3. Replies for plan E with the minutes that are left, two fresh critics for each result, then Job 9.
