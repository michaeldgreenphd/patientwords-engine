# State

"Continue" means: read this file and go on at *Next*.

- 2026-12-26 03:35 UTC: plan, search code and workflow written. No model output exists.

## Next

1. Trial of the search on two files, then the full search (8 jobs), then two readers per candidate.
2. Write set M (60 made-up conversations), have it checked, score the candidate sentences for surprise.
3. Machinery test on two conversations of set M, then the full runs.

## Pointers

- Opening the encrypted files: `scripts/barrier_next_step/seal.py`, `unseal(path, key)`. The key is in the project's
  private folder, `barrier_next_step/private/key.pem`.
- Runner minutes: `data/exploratory/barrier_next_step/minutes.csv`; add a finished run with
  `python -m scripts.barrier_next_step.minutes RUN`.
- Offline checks: `python -m pytest -q scripts/barrier_next_step/selftest.py`.
