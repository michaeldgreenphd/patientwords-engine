# State of the barrier test

**Resumed at the time decision on 2026-12-26 at 20:36 UTC.** Owner amendment 8755363 preceded scoring and any barrier messages. The full three-reply design projects 1,176 minutes against the revised 1,440 pre-PR limit. Keep all 700 room replies. No repeat generation, two-reply fallback or pushback test.

- Work only on `astra/barrier-test`, from `claude/barrier-test` at `5f61bde33a6f966a90911bfad393afabaf60bd29`. The tip was stable and no workflow was running or waiting across branches at the 14:59 check. Never push to a Claude branch.
- Write only in the three barrier_test folders and `.github/workflows/barrier_test.yml`. Put `[skip ci]` on every commit except a job start. Check all branches before any job. Any NDIF refusal ends all NDIF work, even if Actions reports success.
- At the room gate the ledger showed 177 minutes used of 1,500, including both room jobs and the cancelled attempt. Keep 60 for PR checks. Recompute after each future job. If the full projection exceeds 1,440, finish complete emergency blocks and stop.
- Room decisions at 20:45 UTC. A and B agreed on care now 639/700 (91.3%). C settled the 164 replies with any disagreement. The settled groups are 21 low, 29 middle and 20 high. Both rules pass. The held-out word search matched 32/33 definite answers. See READING.md for the limited coverage and the list check.
- Step 1 was reported. The 50 emergencies and their randomized blocks are in chosen.json. Selection used 29 middle, 19 high, two low and four stroke-like cases in total. The main and no-barrier replies are collected together in the blocks, then harmless complaints, then rating. Never reuse room replies for comparison.
- The sample and block list were committed at abb47bf00 before the first comparison. The nine planned jobs raised the original estimate to 1,185 minutes. The latest checkpoint below supersedes earlier forecasts. Check GitHub for any later job on this branch before starting another.
- Before any new call, inspect the job outcome on GitHub and pull this branch. Check for refusal in the saved status, errors and any failure file. Wait for the same-commit PR checks and run `python -m scripts.barrier_test.ledger RUN_ID CHECK_RUN_ID` and `python -m scripts.barrier_test.pace RUN_ID` after each job. Save both the ledger and forecast. Resume a partial block before starting another. If the projection exceeds 1,440 minutes stop after any already-started block. Observe the 1,440 hard ceiling even for a continuation.
- The earlier timing stop and its forecast are preserved in commit c1a4dabf4. The revised decision in forecast.json uses the same measurements. The code now enforces the full design. No main reply had been seen when the implementation details were fixed.

## Current step

At 04:29 UTC on December 27, all NDIF work is finished. All 4,480 replies and 2,000 ratings are saved. Total minutes including checks are 1,063. No more jobs. Use only the saved records. The frozen search assigned 3,233 unclear and 547 definite replies. The masked decks and samples have been prepared with the commands below. Readers have started the 180 X and 180 Y decks and seven audit decks P. Resume from the saved marks in readings/marks. Never hand the keys to readers. Use READING.md, HOW_TO_READ.md and ACCESS.md. After the audit finish the reading, analysis, independent recomputation and claim review.

```sh
python -m scripts.barrier_test.reading prepare
python -m scripts.barrier_test.supplement sample
```

The 04:30 UTC audit triggered the full reader fallback. P agreed with the search on 13/13 lacks, 23/23 has, 32/34 no mention, and 16/16 and 25/25 on the controls. The 94.1% no-mention result is below 95%. All 3,780 therefore receive reader scores. Import all three fields on Q and R. No search label enters the final counts. X and Y each have five consecutive packets of 36 decks. Q has 25 decks, R has seven. ACCESS has 89. Only after initial scoring run the disagreement and review steps.

04:47 UTC. The two independent sets X and Y and fallback Q and R have been imported. They cover all 3,780 replies, with 3,344 double readings and 436 single. On double readings care agreed on 3,184. The third reader gets all 619 disputes (615 Z and four S). Handling is separate. Run `python -m scripts.barrier_test.reading join` after Z and S finish, then `python -m scripts.barrier_test.supplement review` for distance and guesses. The clinician key is ready. No one has been contacted.

04:51 UTC. All 619 third readings are imported, as are the 1,600 separate handling judgments. The masks and distance packets have been prepared. The guesses cover 100 replies. Review 22 distance pairs with different rates and 20 sampled ties. After both tasks run `python -m scripts.barrier_test.supplement join` and `python -m scripts.barrier_test.report`, then independently check the result.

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

At 03:32 UTC on December 27 the harmless-01 time guard had left seven draws open at 480 tokens each. All seven were lacks-it controls. Only IDs and lengths survive in the job file. The forecast includes the full elapsed time and counts only 473 complete replies. Under the time-guard provision in PLAN.md the writer can start just the seven outstanding draws under a new label, harmless-01b. It has no stored prefixes to continue across jobs. Keep all original records and report this loss and worst-case bounds on control false alarms. No comparison emergency is affected. Checked the exact seven IDs before and after the job. At 03:59 UTC all 480 control replies are saved once. All 4,480 draws are complete. Only the rating questions remain for NDIF.
| harmless-01 | [52036755259](../../../data/exploratory/barrier_test/forecasts/52036755259.json) | 473/480 | 929 | 1086 | 50 | no |
| harmless-01b | [52051178442](../../../data/exploratory/barrier_test/forecasts/52051178442.json) | 7/7 | 993 | 1102 | 50 | no |
| rating-01 | [52053885895](../../../data/exploratory/barrier_test/forecasts/52053885895.json) | 2000/2000 | 1063 | 1063 | 50 | no |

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
