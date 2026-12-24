# State of the independent check

Exploratory. This file says what is done, what is running and the exact next step. It holds no manuscript text: anything that quotes or reviews the paper is on a private page.

- Branch: `claude/chil-independent-check`, cut from `claude/project-thread-yipj9h` at `12716764` on 2026-12-24.
- Writes only to `data/exploratory/independent_check/`, `docs/exploratory/independent_check/`, `scripts/independent_check/` and `.github/workflows/independent_check.yml`. No pull request. Other branches are read, never pushed to.
- Free runner minutes: at most 900, for new experiments (BUILD) only. Ledger: `data/exploratory/independent_check/minutes.csv`.
- Deadlines: `HANDOFF.md` by 2026-12-25 22:00 UTC. The rest by 2026-12-26 14:00 UTC.
- Choices are logged in `DECISIONS.md`.

## Jobs (2026-12-24, 03:48 UTC)

| Job | What | State |
|---|---|---|
| 1 | Two blind recomputations of every number, then a comparison | done for lead commit `19d19dec`: 11,120 numbers in both, 11,088 agree within rounding, 32 differ only in definition. Next: compare with the current private version, recompute the raw files added since, recompute the Codex results |
| 2 | Boring explanations: plan, tests, disputes, labels | plan `22164c62`, tests `6fdfea71` (`JOB2_TESTS.md`). Next: attack, defend and judge the serious objections; labels in `VERDICTS.md` |
| 3 | Five blind readings of every reply | deck sealed (`data/exploratory/independent_check/job3/seal.json`); readers start now |
| 4 | Every citation against its source; closer work | done for the first version (278 checks, private). Next: match to the current version |
| 5 | Mock review, two rounds | round 1 starts now on the current private version |
| 6 | Private submission drafts and an anonymous package | not started |
| 7 | At least 15 ideas, two critics each, three chosen | 20 ideas in `IDEAS.md`; critics start now |
| 8 | Killing tests, then depth | not started |
| 9 | Second private page | not started |

## Next step

Read the critics' reports, choose three ideas (add the choice to `IDEAS.md`), commit a plan for each, write the workflow, and request the first run when no lead or Codex run is waiting. Then go on with the readers of Job 3, the comparison with the paper, and the disputes of Job 2.
