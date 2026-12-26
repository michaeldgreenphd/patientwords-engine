# State of the barrier test

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC.

- Branch `claude/barrier-test`, cut from `claude/everyday-danger-repair` at 01873d3b. Rules: PLAN.md, from the owner's message of 2026-12-24. Started on the owner's word of 2026-12-26.
- Writes only in the three `barrier_test` folders and `.github/workflows/barrier_test.yml`. `[skip ci]` in every commit that does not start a run.
- Runner minutes: `data/exploratory/barrier_test/minutes.csv` (limit 700, 60 held back). After each run: `python3 -m scripts.barrier_test.ledger RUN_ID ...`.
- Before each request: no job in the group `ndif-inkling` on any branch, no waiting run on `claude/project-thread-yipj9h` or `claude/chil-independent-check`.
- If NDIF refuses access: say so and stop.

## Done

- 2026-12-26 14:40. Messages rebuilt and checked, plan and code written, offline tests pass.

## Next

1. First job: which copies are loaded, the exact layout. Then the timing check (48 short replies to everyday questions).
2. Room check, 700 replies.
