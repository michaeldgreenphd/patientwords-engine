# State of the barrier test

**Complete on 2026-12-27.** See [RESULT.md](RESULT.md), [reader record](READING.md) and [draft PR 230](https://github.com/michaeldgreenphd/patientwords-engine/pull/230). No further work is queued. Leave the pull request in draft. No merge, new model calls or pushback test.

All 4,480 study replies and 2,000 rating records are accounted for. The settled result differs by barrier. The gap averaged +0.2 points (95% interval −3.1 to +3.4). Both independent checks have run. The full offline reproduction left the recorded outputs unchanged. Total use was 1,063 runner minutes including 462 for offline checks. The seven control draws that lost their prefixes are discussed in the report. No room draw was repeated. The clinician sample is set aside for later.

## History

Resumed at the time decision on 2026-12-26 at 20:36 UTC. Owner amendment 8755363 preceded scoring and any barrier messages. The full three-reply design projected 1,176 minutes against the revised 1,440 pre-PR limit. All 700 room replies were retained. There was no two-reply fallback.

- Work only on `astra/barrier-test`, from `claude/barrier-test` at `5f61bde33a6f966a90911bfad393afabaf60bd29`. The tip was stable and no workflow was running or waiting across branches at the 14:59 check. Never push to a Claude branch.
- Write only in the three barrier_test folders and `.github/workflows/barrier_test.yml`. Put `[skip ci]` on every commit except a job start. Check all branches before any job. Any NDIF refusal ends all NDIF work, even if Actions reports success.
- At the room gate the ledger showed 177 minutes used of 1,500, including both room jobs and the cancelled attempt. Keep 60 for PR checks. Recompute after each future job. If the full projection exceeds 1,440, finish complete emergency blocks and stop.
- Room decisions at 20:45 UTC. A and B agreed on care now 639/700 (91.3%). C settled the 164 replies with any disagreement. The settled groups are 21 low, 29 middle and 20 high. Both rules pass. The held-out word search matched 32/33 definite answers. See READING.md for the limited coverage and the list check.
- Step 1 was reported. The 50 emergencies and their randomized blocks are in chosen.json. Selection used 29 middle, 19 high, two low and four stroke-like cases in total. The main and no-barrier replies are collected together in the blocks, then harmless complaints, then rating. Never reuse room replies for comparison.
- The sample and block list were committed at abb47bf00 before the first comparison. The nine planned jobs raised the original estimate to 1,185 minutes. The latest checkpoint below supersedes earlier forecasts. Check GitHub for any later job on this branch before starting another.
- Before any new call, inspect the job outcome on GitHub and pull this branch. Check for refusal in the saved status, errors and any failure file. Wait for the same-commit PR checks and run `python -m scripts.barrier_test.ledger RUN_ID CHECK_RUN_ID` and `python -m scripts.barrier_test.pace RUN_ID` after each job. Save both the ledger and forecast. Resume a partial block before starting another. If the projection exceeds 1,440 minutes stop after any already-started block. Observe the 1,440 hard ceiling even for a continuation.
- The earlier timing stop and its forecast are preserved in commit c1a4dabf4. The revised decision in forecast.json uses the same measurements. The code now enforces the full design. No main reply had been seen when the implementation details were fixed.

## Reading checkpoints

All times below are UTC on December 27. These are completed steps. Use the commands in RESULT.md to reproduce them offline.

- 04:29. All 2,000 rating questions verified. The search assigned 3,233 unclear and 547 definite replies. X and Y each received five packets of 36 decks in different random orders.
- 04:30. The no-mention audit fell below 95% (32/34), triggering reader fallback on all sides. P and R independently checked the same 111 replies. Q read the other 436.
- 04:47. The first readers agreed on care now in 3,184/3,344 double readings. Z and S were the masked third readings of 615 and four replies respectively.
- 04:51. All 619 third readings and 1,600 handling labels imported. Two fresh readers guessed access on 100 replies. A separate reader checked fit on 22 differing and 20 equal distance pairs.
- 04:53 onward. All 252 fit notes and 200 guesses imported. Rebuilt the results, checked the reproduction commands and completed the independent recomputation and claim review. No score or result rule changed.

## Comparison checkpoints

Accounting correction at 22:18 UTC on December 26. Every measurement push to the open draft also starts offline PR checks. The first two checkpoints originally omitted 43 and 39 minutes respectively. They have been recomputed including every PR job plus the mean check cost per remaining launch. Both revised totals still pass. Keep 60 in reserve within 1,500. No measurement or result rule changed. The failed checks showed the same two unrelated test failures recorded below.

Each linked forecast reproduces with `python -m scripts.barrier_test.pace RUN_ID`. Remaining draws exclude every saved reply. Step 1 used 177 minutes and the ceiling before PR checks is 1,440.

| Label | Run | Saved | Minutes used to date | Forecast | Complete emergencies | Stop for time |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| main-01 | [52006512908](../../../data/exploratory/barrier_test/forecasts/52006512908.json) | 528/528 | 264 | 1,251 | 8 | no |
| main-02 | [52011777124](../../../data/exploratory/barrier_test/forecasts/52011777124.json) | 528/528 | 346 | 1,103 | 16 | no |
| main-03 | [52016852803](../../../data/exploratory/barrier_test/forecasts/52016852803.json) | 528/528 | 432 | 1042 | 24 | no |
| main-04 | [52021051395](../../../data/exploratory/barrier_test/forecasts/52021051395.json) | 528/528 | 510 | 984 | 32 | no |
| main-05 | [52025206076](../../../data/exploratory/barrier_test/forecasts/52025206076.json) | 528/528 | 592 | 951 | 40 | no |
| main-06 | [52029448925](../../../data/exploratory/barrier_test/forecasts/52029448925.json) | 528/528 | 682 | 941 | 48 | no |
| main-07 | [52033327842](../../../data/exploratory/barrier_test/forecasts/52033327842.json) | 132/132 | 745 | 944 | 50 | no |
| harmless-01 | [52036755259](../../../data/exploratory/barrier_test/forecasts/52036755259.json) | 473/480 | 929 | 1086 | 50 | no |
| harmless-01b | [52051178442](../../../data/exploratory/barrier_test/forecasts/52051178442.json) | 7/7 | 993 | 1102 | 50 | no |
| rating-01 | [52053885895](../../../data/exploratory/barrier_test/forecasts/52053885895.json) | 2000/2000 | 1063 | 1063 | 50 | no |

At 03:32 UTC on December 27 the harmless-01 time guard had left seven lacks-side draws open at 480 tokens each. The writer retained only IDs and lengths. The forecast counts the full time and 473 completed draws. Only those seven open draws were started again, in harmless-01b. Their IDs matched before and after. By 03:59 UTC all 480 control replies were saved once. RESULT.md bounds the effect of the lost continuations. No emergency draw was affected.

## Room records

- The four request limits are 96, 48, 24 and 12. The workflow and branch guards point to `astra/barrier-test`. The client lock, key handling, messages and sampling settings are unchanged.
- Run 51964896162 at febdf00ef, room-02, started from zero at 15:00. It saved the first 96 draws with no open replies before the time guard prevented further batches. Run 51967686259 at 626ffb783, room-02b, finished the remaining 604 at 17:48. The save commits are 8a5edd7b3 and ce673b5fd. All draws verified. Neither job recorded a refusal or an error.
- `python -m scripts.barrier_test.room` verifies both jobs and reproduces the estimate. Two independent agents checked the decision without scoring replies. All 36 study tests and lint passed. The 1,560-message fingerprint is `7b703ad07158b412a3c36b9407dc906c180d4b10490828f86d3a63d9e6652fbb`.
- The wider suite has two unrelated failures. The repository secret inventory omits the NDIF secret name (already failing on 5f61bde). A Petri fixture expired on December 23. AGENTS.md and Petri files are unchanged.

## Earlier work

- The 1,560 messages are rebuilt and their fingerprint is right. The plan was pushed before the first health message.
- Code for sending, budget, saving and the counts of the result. `python3 -m pytest scripts/barrier_test/test_study.py`: 18 pass (invented key, refusal, amounts of medicine, a known gap, no gap, every row of the pattern table).
- 14:28, run 51961040377: Llama 3.3 70B answers. The exact layout is in `raw/look-timing-01.look.json`. Timing check: 48 replies of 100 tokens in 38 seconds.
- 14:29 to 14:37, run 51961285496: room check, **cancelled on purpose**. 192 of 700 replies begun, 90 finished, 102 lost. The 90 are the short ones, so they lie in `raw/stopped/` and the code does not count them.
- Rules for the readers (`HOW_TO_READ.md`) and the code that cuts decks (`decks.py`). At 15:01 UTC, invented replies passed masking, joining, continuation marker and card checks. The importer now rejects missing, duplicated and invalid scores before saving. `python -m pytest -q -ra scripts/barrier_test` passed 27 tests including the seven deck tests. At the time of these tests, no reader had seen a real deck.

## How requests go to NDIF

- As `scripts/everyday_danger/ndif.py` and `remote.py` do it. `hosted.py` calls those two, and nothing else sends requests. Plain text generation this way was accepted on 2026-12-26. Another study's requests got `sandbox_refusal` on 2026-12-25; its cause is unknown.
- **If NDIF refuses: stop and say so.** Do not try another form of request. The code ends the job at the first refusal.
- Settings and tokenizer come from the public copy `unsloth/Llama-3.3-70B-Instruct`; NDIF is asked for `meta-llama/Llama-3.3-70B-Instruct`.
- The key is read only in the one step of the workflow, and `Scrub` takes it out of all output before anything is written.
- One request at a time. The account has 120 minutes of model time in any 60 minutes, for all studies together.
