# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv` (186 used before run 51523352736).
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-24, 06:28 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done for the lead branch, the four later files and the Codex branch; compared with the current private version (2,847 rows, no printed number is wrong; definitions and rules to fix are on the private side). Next: public table without manuscript text |
| 2 | Boring explanations: plan, tests, disputes, labels | plan `22164c62`, tests in `JOB2_TESTS.md`. Next: attack, defend and judge the serious objections; labels in `VERDICTS.md` |
| 3 | Five blind readings of every reply | done: `JOB3.md`, `MOST_DISPUTED.md`, codes in `data/exploratory/independent_check/job3/` |
| 4 | Every citation against its source; closer work | done for the current version (41 citations; private). Next: one list with the fixes |
| 5 | Mock review, two rounds | round 1 done (private). Round 2 after the lead saves its next version |
| 6 | Private submission drafts and an anonymous package | not started |
| 7 | At least 15 ideas, two critics each, three chosen | done: `IDEAS.md` |
| 8 | Killing tests, then depth | plans in `plans/`. Plans B and C ended by their own criteria (run 51515619920). Plan A: run 51523352736 (directions, naming test) is at work |
| 9 | Second private page | not started |

## Next step

1. Run 51523352736: read the directions against the criteria of plan A, code the naming test with two fresh blind readers, write `plans/RESULTS.md`.
2. The dispute round of Job 2, then `VERDICTS.md`.
3. First draft of `HANDOFF.md` on the same day.
