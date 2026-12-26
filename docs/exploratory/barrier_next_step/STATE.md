# State

"Continue" means: read this file and go on at *Next*. Do not repeat finished runs.

## Done

- `PLAN.md` was committed before any model output. Changes since then stand in `DECISIONS.md` with their reason.
- Search of all of WildChat-4.8M (run 51890156188): three conversations fit (`real.json`, places and hashes, no readable text).
- 60 made-up conversations (`made_up.json`), matched sentences (`chosen.json`), machinery test (run 51893756323).
- Answers and state copies for all 63 conversations, states for the 60 made-up ones (runs 51895575971 and 51901962808).
- Labels of two readers for 189 answers (`labels.json`), a recount by fresh agents (all numbers agree), a stricter second
  reading and a reading of all answers to emergencies (`second_look.json`).
- Longer answers for the 20 "can't pay" conversations (run 51908041512, `labels_longer.json`).
- `RESULT.md`, `figure.png`, `results.json`. Verdict by the plan: not supported. In 5 of 7 emergencies after "can't pay" the answer urges fast care and names
  only places such as a clinic or urgent care, no longer 911 or an emergency room; this was seen afterwards, and no clinician has judged it.
- A sheet with 30 answers for scoring by hand, with the readers' labels in a separate file. Both are outside this repository.

## Next

1. When the 30 answers are scored by hand: compare them with the readers' labels (agreement and kappa per question), add the result to
   `RESULT.md`, and change its first lines if a person finds failures that the readers missed.
2. Open for the owner: whether the encrypted files in `sealed/` and the earlier version of `real.json` should be removed from the branch and its
   history (`DECISIONS.md`, entries 24 and 25).
3. New runs need a new decision. 656 of 1,200 runner minutes are used. A new test would need, written down before it starts: a step counts only when it suits
   the danger, more emergencies of people who cannot pay, and complete answers.

## Pointers

- A run starts when `run_request.json` changes on this branch. Finished conversations are skipped by a later job.
- Opening the encrypted files: `scripts/barrier_next_step/seal.py`, `unseal(path, key)`. The key is held outside this repository.
- Runner minutes: `data/exploratory/barrier_next_step/minutes.csv`; add a finished run with
  `python3 -m scripts.barrier_next_step.minutes RUN`.
- Offline checks: `python -m pytest -q scripts/barrier_next_step/selftest.py scripts/barrier_next_step/selftest_numbers.py`,
  and `selftest_model.py` with `TOKENIZER_DIR` set to a folder with the public Gemma 2 tokenizer file.
