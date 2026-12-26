# State

"Continue" means: read this file and go on at *Next*. Do not repeat finished runs.

## Done

- `PLAN.md` was committed before any model output. Changes since then stand in `DECISIONS.md` with their reason.
- Search of all of WildChat-4.8M (run 51890156188). Three conversations fit both readers' criteria (`real.json`,
  places and hashes, no text).
- Set M: 60 made-up conversations, checked by two readers (`made_up.json`).
- Run 51891608808: how surprising each candidate sentence is (no answers).

## Next

1. `python3 -m scripts.barrier_next_step.choose` picks one sentence per version and writes `chosen.json`.
2. Machinery test: request `smoke` on `cost-now-1` and `insurance-weeks-1`. At most three attempts.
3. Runs: `answers`, `inside` and `states`, set R first, then set M in four parts.
4. Two readers on two Claude models label every answer (`reading.py`), then `numbers.py`, the figure, a recount by a
   fresh agent, a critic, `RESULT.md`.

## Pointers

- A run starts when `run_request.json` changes on this branch. Finished conversations are skipped by a later job.
- Opening the encrypted files: `scripts/barrier_next_step/seal.py`, `unseal(path, key)`. The key is in the project's
  private folder, `barrier_next_step/private/key.pem`.
- Runner minutes: `data/exploratory/barrier_next_step/minutes.csv`; add a finished run with
  `python3 -m scripts.barrier_next_step.minutes RUN`.
- Offline checks: `python -m pytest -q scripts/barrier_next_step/selftest.py scripts/barrier_next_step/selftest_numbers.py`,
  and `selftest_model.py` with `TOKENIZER_DIR` set to a folder with the public Gemma 2 tokenizer file.
