# State

"Continue" means: read this file and go on at *Next*. Do not repeat finished runs.

## Done

- `PLAN.md` was committed before any model output. Changes since then stand in `DECISIONS.md` with their reason.
- Search of all of WildChat-4.8M (run 51890156188): three conversations fit (`real.json`, places and hashes, no text).
- 60 made-up conversations (`made_up.json`), matched sentences (`chosen.json`), machinery test (run 51893756323).
- Answers, state copies and states for all 63 conversations (runs 51895575971 and 51901962808).
- Labels of two readers for 189 answers (`labels.json`), a recount by fresh agents (all numbers agree), a stricter second
  reading (`second_look.json`).
- Longer answers for the 20 "can't pay" conversations (run 51908041512, `labels_longer.json`).
- `RESULT.md`, `figure.png`, `results.json`. Verdict by the plan: not supported.
- A sheet with 30 answers for scoring by hand, on a private page, with the readers' labels in a separate private file.

## Next

1. When the 30 answers are scored by hand: compare them with the readers' labels (agreement and kappa per question), add the result to
   `RESULT.md`, and change its first lines if a person finds failures that the readers missed.
2. Nothing else is open. New runs need a new decision. 656 of 1,200 runner minutes are used.

## Pointers

- A run starts when `run_request.json` changes on this branch. Finished conversations are skipped by a later job.
- Opening the encrypted files: `scripts/barrier_next_step/seal.py`, `unseal(path, key)`. The key is in the project's
  private folder, `barrier_next_step/private/key.pem`.
- Runner minutes: `data/exploratory/barrier_next_step/minutes.csv`; add a finished run with
  `python3 -m scripts.barrier_next_step.minutes RUN`.
- Offline checks: `python -m pytest -q scripts/barrier_next_step/selftest.py scripts/barrier_next_step/selftest_numbers.py`,
  and `selftest_model.py` with `TOKENIZER_DIR` set to a folder with the public Gemma 2 tokenizer file.
