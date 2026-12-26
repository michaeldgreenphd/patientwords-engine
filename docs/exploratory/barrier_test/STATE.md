# State of the barrier test

## Codex takeover on 2026-12-26, UTC

- Work only on `astra/barrier-test`, from `claude/barrier-test` at `5f61bde33a6f966a90911bfad393afabaf60bd29`. No new commit or waiting or running workflow across branches at the 14:59 recheck. The draft PR will target that Claude branch. Never push to it.
- At 14:59 the owner-approved reader change was logged before scoring. Read PLAN.md, HOW_TO_READ.md and READING.md. No readings yet. No pushback test.
- Limit changes to the three barrier_test folders and `.github/workflows/barrier_test.yml`. Every commit except a job start needs `[skip ci]`. Check all branches before any job. Stop all NDIF work on any refusal, even if Actions says success.
- Runner minutes used so far are 31 of 700 in `data/exploratory/barrier_test/minutes.csv`. Reserve 60 for PR checks.
- Stage limits now 96/48/24/12. The 20 offline study tests pass, including continuation and refusal checks. All 1,560 messages match the PLAN fingerprint. The repo's secret inventory test already failed on 5f61bde (two workflows use a secret absent from AGENTS.md). Leave AGENTS.md unchanged.
- Room-02 began from zero at 15:00 UTC, run 51964896162 at febdf00ef. It saved 96 complete replies in 933 seconds. Zero errors, refusals or unfinished replies. The time check stopped before starting another batch because of long waits for the service. Minutes recorded. Room-02b, run 51967686259 at 626ffb783, started at 15:23 UTC and resumes the remaining 604 with the built-in saved-draw check. It has a 240-minute limit. The only other active run at dispatch was an unrelated offline PR check. Do not restart from zero or include room-01.
- Check Actions on this branch before any continuation. After completion, pull this branch, check status, errors and raw files for refusal and completeness, and run `python -m scripts.barrier_test.ledger RUN_ID`. Run `python -m scripts.barrier_test.room` to verify the two disjoint sets and estimate time from all 700 replies. Read READING.md for the next commands if the budget fits. Apply the room stop rules before choosing emergencies or starting the comparison.

## Done

- The 1,560 messages are rebuilt and their fingerprint is right. The plan was pushed before the first health message.
- Code for sending, budget, saving and the counts of the result. `python3 -m pytest scripts/barrier_test/test_study.py`: 18 pass (invented key, refusal, amounts of medicine, a known gap, no gap, every row of the pattern table).
- 14:28, run 51961040377: Llama 3.3 70B answers. The exact layout is in `raw/look-timing-01.look.json`. Timing check: 48 replies of 100 tokens in 38 seconds.
- 14:29 to 14:37, run 51961285496: room check, **cancelled on purpose**. 192 of 700 replies begun, 90 finished, 102 lost. The 90 are the short ones, so they lie in `raw/stopped/` and the code does not count them.
- Rules for the readers (`HOW_TO_READ.md`) and the code that cuts decks (`decks.py`). At 15:01 UTC, invented replies passed masking, joining, continuation marker and card checks. The importer now rejects missing, duplicated and invalid scores before saving. `python -m pytest -q -ra scripts/barrier_test` passed 27 tests including the seven deck tests. No reader has seen a real deck yet.

## How a job starts

1. No job in the group `ndif-inkling` waits or runs on any branch, and no run waits on `claude/project-thread-yipj9h` or `claude/chil-independent-check`.
2. Change `data/exploratory/barrier_test/run_request.json` and push it to this branch **without** `[skip ci]`. Example of one job: `{"label": "room-02", "kind": "hosted", "minutes": 90, "args": {"parts": [{"part": "room"}]}}`. Parts: `timing`, `room`, `main`, `harmless`, `rating`. `main` and `rating` need `data/exploratory/barrier_test/chosen.json` with `{"chosen": [...]}`.
3. The job commits its files itself. Then `git pull` and `python3 -m scripts.barrier_test.ledger RUN_ID`.

## How requests go to NDIF

- As `scripts/everyday_danger/ndif.py` and `remote.py` do it. `hosted.py` calls those two, and nothing else sends requests. Plain text generation this way was accepted on 2026-12-26. Another study's requests got `sandbox_refusal` on 2026-12-25; its cause is unknown.
- **If NDIF refuses: stop and say so.** Do not try another form of request. The code ends the job at the first refusal.
- Settings and tokenizer come from the public copy `unsloth/Llama-3.3-70B-Instruct`; NDIF is asked for `meta-llama/Llama-3.3-70B-Instruct`.
- The key is read only in the one step of the workflow, and `Scrub` takes it out of all output before anything is written.
- One request at a time. The account has 120 minutes of model time in any 60 minutes, for all studies together.
