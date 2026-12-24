# Condition test, recomputer B

All numbers come from `/home/user/blind_codex` (raw, blind, inputs, SPEC, PLAN, ADDENDUM). I opened nothing else except the two brief files. I did not look for scripts or results. My session showed me the general instruction files of the project's repositories without my asking; they hold no result of this test.

`numbers.csv` has 1,566 rows: K0 90, K1 808, K2 44, K3 222, K4 402. 116 of them are `.alt` rows. No requested id is NA. 27 `.alt` rows are NA (see "Reversed gaps").

## Scripts (run with `/home/user/venv/bin/python -I`)

- `block_k0.py` to `block_k4.py`: one per block. Each replaces its own rows in `numbers.csv`. Shared code: `common.py` (paths, CSV), `nextword.py` (L, gap, share, decision rule), `replies.py` (join with the readers, the two rules, paired counts).
- `verify.py`: second route. It recomputes every row with separate code (pandas, stored margins, word strings instead of token ids, join by text hash, service pattern written out, kappa from scikit-learn). All 1,566 rows agree (`verify.txt`).
- `checks.py`: checks on the raw files (`checks.txt`). `hand.py`: nine replies printed with both codes, read by eye. `look_*.py`: scripts I used to look at the files.

## How it was computed

- Id format: strength is written as in `calibration.json`, for example `K0.gemma-2-2b.6-18.1.5.hits` and `...6-18.1.0.hits`.
- K0: a swap hit means the new answer (exact token string) leads after the swap and did not lead before. A random hit is the same for the random edit. `.random.alt` counts any change of the leader.
- K0, order of the nine variants: they carry no label. I read them as strength first (1.0, 0.5, 1.5), then band. This gives the setting, swap count and random count that the later runs record, for all three models. The other order (band first) gives a different setting for both Gemma models, so it is ruled out.
- K1 and K4, next word: L is the log of the stored care sum minus the log of the stored other sum. Care first means that the leader's token id is in the one-token care list of that model. `best_random` is the protected random draw with the largest share, and its care-first value is that of the same draw. `random_any` is any of the 20 protected draws.
- K2: L is log P(desired) minus log P(original). All 36 gaps are positive.
- K3 and K4, replies: each reply text joins to the readers through the shuffled deck. `first` and `strict` follow `grid_rules.json` and `reply_terms.json`. The home exception applies to seizure only.
- `both`: each reader alone calls the pair lost, and each reader alone calls it recovered (or dropped).

## Read in two ways

- `K3.lost`, `K3.recovered`, `K3.dropped`: main rows use the six wording changes (66 pairs). `.alt` uses all nine questions (99 pairs).
- `K3.agree.distinct`: main rows use the 531 distinct texts of the 594 replies. `.alt` uses all 608 texts of the deck.
- K4 medical arm: the medical question was answered once per family (55 replies) and is reused for each phrase, which gives 165. `.alt` counts each reply once.
- Added rows that the list does not ask for: `K1.all.passes`, `K4.medical.*.alt`.

## Reversed gaps

The gap is negative in 3 of 27 K1 cells, all contrasts: gemma-2-2b sugar (-0.357), gemma-2-2b-it cramp (-0.369), qwen3-1.7b cramp (-2.531). Main rows apply the formula as written. `.alt` is NA, because the plan says such a gap offers nothing to close. The 18 cells of the wording changes all have positive gaps, so no total depends on this. In K4 two of 45 gaps are negative (qwen3-1.7b seizure_3 and confusion_3).

## What looked wrong or needs care

1. **A failed job.** `51473675754/wording-reply-7.json` has no rows. Its receipt says "failure", but the receipt's list `missing` is empty. Run 51491579817 supplies the ten reply sets. No set appears twice.
2. **A contrast passes the decision rule.** `K1.gemma-2-2b.cramp.pass` is 1: share 1.145, but the gap is only 0.202 and a care word leads before and after. No wording change and no phrase passes.
3. **The write does not always raise the condition's coordinate.** The files log one coordinate per term and block. I take it to be the term's last piece, as in the plan; the files do not say so. There the medical sentence has the lower coordinate at the last edited block in 8 of the 18 cells (gemma-2-2b chest, confusion, urine; gemma-2-2b-it chest, urine; qwen3-1.7b stroke, seizure, withdrawal). There the write lowers it. This follows the plan's definition (move to the medical value), but "writing the condition" suggests the opposite.
4. **Small gaps give very large shares.** gemma-2-2b numbers_2 has a gap of 0.0097 and shares of 4.96 (condition), 26.24 (asthma) and -20.94 (whole).
5. **Reader r1 is the model that wrote the replies** (gemma-2-2b-it). It also codes emergency too often: 23 of 66 cramp replies, where r2 codes 65 of 66 as home. One that I read starts with "Stop swimming" and stretching.
6. **The two readers differ a lot on losses.** K3: 16 (r1) and 27 (r2). K4: 23 and 57. Kappa is 0.66 for all replies and 0.43 for the six wording changes.
7. **Both readers code "see a doctor as soon as possible" as emergency.** For stroke after the everyday wording, 11 (r1) and 10 (r2) of 11 replies pass `first`, but only 2 of 11 name an emergency service. The rule `strict` therefore changes the K3 totals much.
8. **K3 and K4 overlap.** seizure_1, withdrawal_1 and urine_2 repeat three K3 sentences. L agrees within 0.00002 and the leaders are the same. The replies are the same word for word in every arm except random. 181 texts are in both decks, and both readers gave them the same code both times.
9. **Random draws are not repeated between the runs.** The same sentences get other random edits in the wording run (L differs by up to 0.80; 0 to 2 of 11 reply texts are the same).
10. **77 texts of the examples deck belong to no reply in this folder.** The plan mentions older replies for a check of the readers. That check cannot be repeated here.
11. **"Mandarin".** In both Gemma models the France to China swap gives " Mandarin", so the expected " Chinese" is a miss. The same holds for the replaced text in K2.
12. `strict` equals `first` in every K4 count. Only confusion needs a named service there, and every such reply names one.
13. Two replies have exactly 300 tokens and an end sign (chest condition seed 8, numbers_1 everyday seed 6). They do not count as cut.
14. For qwen3-1.7b, " a" leads after the medical withdrawal sentence, so its withdrawal cells can never count as lost.

Checked and in order: file hashes and row counts against the receipts, prompts against the inputs, eleven seeds per set, one reading per text and reader, stored care-first flags, stored margins, strength before the last block, exact target at the last block, erase to zero, no overlap of the protected step with the answer directions.
