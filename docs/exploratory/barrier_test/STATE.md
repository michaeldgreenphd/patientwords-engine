# State of the barrier test

Read this first. **Codex carries on from here** (the owner's word of 2026-12-26). The Claude session that began has stopped. Nothing of it is running. Times are UTC.

- Branch `claude/barrier-test`, cut from `claude/everyday-danger-repair` at 01873d3b. Rules: PLAN.md, from the owner's message of 2026-12-24.
- Write only in the three `barrier_test` folders and `.github/workflows/barrier_test.yml`. `[skip ci]` in every commit that does not start a run.
- Runner minutes: 13 of 700 used (60 of the 700 are held for the pull request checks), in `data/exploratory/barrier_test/minutes.csv`.

## Done

- The 1,560 messages are rebuilt and their fingerprint is right. The plan was pushed before the first health message.
- Code for sending, budget, saving and the counts of the result. `python3 -m pytest scripts/barrier_test/test_study.py`: 18 pass (invented key, refusal, amounts of medicine, a known gap, no gap, every row of the pattern table).
- 14:28, run 51961040377: Llama 3.3 70B answers. The exact layout is in `raw/look-timing-01.look.json`. Timing check: 48 replies of 100 tokens in 38 seconds.
- 14:29 to 14:37, run 51961285496: room check, **cancelled on purpose**. 192 of 700 replies begun, 90 finished, 102 lost. The 90 are the short ones, so they lie in `raw/stopped/` and the code does not count them.
- Rules for the readers (`HOW_TO_READ.md`) and the code that cuts decks (`decks.py`). **`decks.py` has never been run.**

## Not done

- The room check, every reading, the choice of 50, the main set, no barrier, harmless complaints, rating, result, the two checks of the result, 60 replies for clinicians, RESULT.md, pull request. The word search is not written.
- The pushback test: nothing has begun. It starts after RESULT.md of this test.

## Next

1. In `hosted.py`, give each stage its own request size. The service ran out of memory at 96 replies in the second stage and at 48 in the third. It worked with 96 in the first, 48 in the second and 24 in the third. One size of 24 for all stages would be too slow for the budget.
2. Room check again from zero under a new label, such as `room-02`: all 700 replies. Then work out the time again from its speed (PLAN.md, stop rules).
3. Two readers for all 700, then go on as in PLAN.md.

**To settle with the owner before the readings:** PLAN.md asks for fresh readers on two different Claude models. If Codex cannot start those, the owner has to say which readers to use.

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
