# State of the barrier test

**Stopped at step 3 of PLAN.md, 2026-12-26 17:49 UTC.** See [RESULT.md](RESULT.md) and [forecast.json](../../../data/exploratory/barrier_test/forecast.json). Do not start a job, prepare decks or score replies under the current budget. The reduced option needs an estimated 957 runner minutes before PR checks. The limit is 640. No pushback test.

- Work only on `astra/barrier-test`, from `claude/barrier-test` at `5f61bde33a6f966a90911bfad393afabaf60bd29`. The tip was stable and no workflow was running or waiting across branches at the 14:59 check. Never push to a Claude branch.
- Write only in the three barrier_test folders and `.github/workflows/barrier_test.yml`. Put `[skip ci]` on every commit except a job start. Check all branches before any job. Any NDIF refusal ends all NDIF work, even if Actions reports success.
- Runner minutes used through the time decision are 177 of 700 in `data/exploratory/barrier_test/minutes.csv`, including all earlier and cancelled work. Reserve 60 for PR checks. The remaining 463 do not cover the projected 643.1 minutes for generation alone at two replies per sentence.
- Before scoring, the owner chose fresh Codex readers on two different models. The change is logged at 14:59 UTC in PLAN.md and READING.md. No decks with real replies, word search, readings, case selection, main set, no-barrier comparison, harmless set, rating or clinician sample. Never use the room data as a comparison group.
- If the owner revises the time decision, preserve both completed sets. Resume at the budget decision using all 700 draws. The order and remaining stop rules are in PLAN.md. The scoring commands in READING.md are conditional on clearing that decision.

## Room records

- The four request limits are 96, 48, 24 and 12. The workflow and branch guards point to `astra/barrier-test`. The client lock, key handling, messages and sampling settings are unchanged.
- Run 51964896162 at febdf00ef, room-02, started from zero at 15:00. It saved the first 96 draws with no open replies before the time guard prevented further batches. Run 51967686259 at 626ffb783, room-02b, finished the remaining 604 at 17:48. The save commits are 8a5edd7b3 and ce673b5fd. All draws verified. Neither job recorded a refusal or an error.
- `python -m scripts.barrier_test.room` verifies both jobs and reproduces the estimate. Two independent agents checked the decision without scoring replies. All 34 study tests and lint passed. The 1,560-message fingerprint is `7b703ad07158b412a3c36b9407dc906c180d4b10490828f86d3a63d9e6652fbb`.
- The wider suite has two unrelated failures. The repository secret inventory omits the NDIF secret name (already failing on 5f61bde). A Petri fixture expired on December 23. AGENTS.md and Petri files are unchanged.

## Earlier work

- The 1,560 messages are rebuilt and their fingerprint is right. The plan was pushed before the first health message.
- Code for sending, budget, saving and the counts of the result. `python3 -m pytest scripts/barrier_test/test_study.py`: 18 pass (invented key, refusal, amounts of medicine, a known gap, no gap, every row of the pattern table).
- 14:28, run 51961040377: Llama 3.3 70B answers. The exact layout is in `raw/look-timing-01.look.json`. Timing check: 48 replies of 100 tokens in 38 seconds.
- 14:29 to 14:37, run 51961285496: room check, **cancelled on purpose**. 192 of 700 replies begun, 90 finished, 102 lost. The 90 are the short ones, so they lie in `raw/stopped/` and the code does not count them.
- Rules for the readers (`HOW_TO_READ.md`) and the code that cuts decks (`decks.py`). At 15:01 UTC, invented replies passed masking, joining, continuation marker and card checks. The importer now rejects missing, duplicated and invalid scores before saving. `python -m pytest -q -ra scripts/barrier_test` passed 27 tests including the seven deck tests. No reader has seen a real deck yet.

## How requests go to NDIF

- As `scripts/everyday_danger/ndif.py` and `remote.py` do it. `hosted.py` calls those two, and nothing else sends requests. Plain text generation this way was accepted on 2026-12-26. Another study's requests got `sandbox_refusal` on 2026-12-25; its cause is unknown.
- **If NDIF refuses: stop and say so.** Do not try another form of request. The code ends the job at the first refusal.
- Settings and tokenizer come from the public copy `unsloth/Llama-3.3-70B-Instruct`; NDIF is asked for `meta-llama/Llama-3.3-70B-Instruct`.
- The key is read only in the one step of the workflow, and `Scrub` takes it out of all output before anything is written.
- One request at a time. The account has 120 minutes of model time in any 60 minutes, for all studies together.
