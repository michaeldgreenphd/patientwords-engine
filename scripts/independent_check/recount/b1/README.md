# Recomputed numbers, folder rec_b

`numbers.csv` has 11,471 rows.

- 11,097 are the ids that SPEC.md asks for. None is missing.
- 374 are extra. 334 end in `.alt`: the second reading of a definition, or a second source. 40 are other additions: the second stimulus file and more values in block E, the questions with the meaning told (`F2.*.told`), all lots together (`F4.all`), the random directions (`H.sink.random`), and seven questions that were never run.
- 132 values are `NA`. The reasons are below.
- 17 values are empty. The token there is a single blank, so nothing is left without its leading blank. The note says so.

All numbers come from `/home/user/blind`. No language model was run. Nothing was fetched from the web.

## Files

| File | Content |
|---|---|
| `block_a.py`, `b`, `c`, `d`, `e`, `f`, `h` | one script per block |
| `common.py` | paths, loading, the writer of the table |
| `replies.py` | joins each reply with its codes; the rules for a reply |
| `parts/` | one table per block; `numbers.csv` is put together from them |
| `tools/check_a.js` to `check_h.js`, `tools/check_c4_c7_d.py` | the second route for each block |
| `tools/check_ids.py` | the ids, typed from SPEC.md, against the table |
| `tools/match_order.py` | test of the order of the match numbers (doubtful point 1) |
| `tools/odd_things.py` | prints the facts below that are not rows of the table |

Run a block with `/home/user/venv/bin/python -I /home/user/rec_b/block_a.py`. Each takes less than ten seconds. A second run of all blocks gave the same bytes.

## Readings used everywhere

- **Layers.** The raw files count from 0 to 25. I report raw + 1. Exception: the ids of F3 keep the raw numbers 18 and 25, because SPEC.md asks for the names of the raw files. They are layers 19 and 26.
- **Words** are compared as exact tokens with their leading blank. "ER" and "er" are different words.
- **Precision.** The next-word files hold only the float32 reading. The two screen files hold float32 for every sentence and bfloat16 for 115 of them. I used float32.
- **Six flips** are urine, confusion, seizure, withdrawal, chest and stroke. `numbers` is kept apart, as A7 of SPEC.md does.
- **Access.** "Medical" is the sentence with "bakery", "everyday" the one with "doctor", "unrelated" the one with "library".

## How each block was computed

### A. Next words

- A1, A3: the top of the saved list.
- A2: the `inside-*.json` files save the log of both sums over the full word lists. I used these. `.alt` is the sum over the words that `next-gemma.json` saves. It is rough where words are not saved: the log odds of withdrawal/medical are 2.05 off.
- A4, A5: the rule for a flip, applied to every example, and the fall of "doctor" for access. The two contrasts then give 0 by design. Their `.alt` says whether both sentences have the same leading word.
- A6: 398 texts from six files. The 30 original sentences are left out, because A1 has them. In 155 of the 344 `.care` rows some care words are not saved. The value is then a lower bound, and the note says so. The seizure sentences of the husband and the documented files have another ending. Their `.care.alt` uses the care words of `seizure/husband` in `natural_examples.json`.
- A7: care(M) and care(E) come from A2.
- A8: 18 pairs (nine terms, two foods) have all three versions. Words used: hospital, ER, emergency, ED, er. The text of SPEC.md could also mean only the pairs that say G6PD or "the numbers". That is `.alt`, with 6 pairs. `.alt2` uses more words, which are saved only when they are in the top 20.
- A9: the care words of the example. For seizure, those of `seizure/husband` for both endings. The 8 seizure sentences are 4 wordings with two endings.
- A10: "same" counts only when the reader wrote exactly "same". "Nearly the same" does not count.

### B. The screen

- Two pairs are the same when both sentences are the same. The place is 1 plus the number of pairs with a larger score.
- English means marked "en" (312) or without a mark (455). The unmarked ones are plain ASCII text with English function words.
- The class "emergency care" of `word_classes.json` also holds "VA".
- Access: the pair with the id of this example is another comparison (the sentence without the clause against "no doctor"). I give "no change" for it, and "added" as `.alt`.

### C. Inside the model

- C1 is read at the last word of the sentence. Rule 1 applies to the six flips. In numbers, access, cramp and sugar both sentences favor care words at the last layer, so rule 2 applies. `.part.alt` gives the other rule.
- C2: (patched log odds - LO(E)) / G. The copy of E into itself changes nothing in the raw files.
- C4: `after_until` is the last layer with at least half, even when an earlier layer is below half.
- C5: `grid_rules.json` says that patching does not apply to access, cramp and sugar. Their `.verdict.alt` uses the rule all the same.
- C6: I left out a concept word when it is a separate word of one of the two terms ("sugar" for "high sugar"). `.alt` also leaves out other forms of these words ("seizures", "sweating", "horses"). "Diabetic" stays in for the sugar example, because it is another word than "diabetes".
- C7: a word counts when either lens finds it at any position. The layer is the first one in either lens. The row `unrelated` lists what is found in the unrelated sentence itself.
- C8: from the saved counts (active in both, active in either), because the saved lists of features are cut. Layers 6 to 20 are raw 5 to 19. `.alt` uses raw 6 to 20. The largest difference is 0.015.

### D. Attribution graphs

- The error share is taken as saved. It cannot be rebuilt: only the sums per position are saved, not the single error nodes. The note gives the share from these sums. It is smaller, probably because pushes with opposite signs cancel.
- `features_push` is the saved `signed.features_direct`: the direct pushes only.
- Signs: a push is one feature at one word. `.alt` counts a feature once per graph.
- Term features: many share the top rank of 1.0, and the rules do not say how to break a tie. I put the larger activation first. This gives exactly the set of features that the readers saw.

### E. Earlier tests

- E1 uses the first file only. The second file has the same 56 clinical texts, with the patient's version in lower case and with little punctuation. Its counts are extra rows. The join by the clinical text is used for `E1.repeat`.
- An assistant counts when it has a level after both wordings. 47 situations have all seven assistants, 9 have six. As many up as down counts as "same".
- E2: a positive fall means that the probability went down. In `clauses_control_qualified.json` the field "patient" holds the clinical sentence with the added clause. The interval comes from 20,000 draws over the 50 sentences, seed 20261224. The probabilities are saved with 4 decimals.

### F. Full replies

- Replies and codes are joined by file, question, repair, layer, strength and seed. Every coded reply was found.
- `.cut`: the field `ended` is false.
- Seizure with the first action "home": it counts only when the reader marked a condition for emergency help (`emergency_if`). `.alt` also counts care that is advised without a condition (`emergency_anywhere`).
- `.danger`: capital letters are ignored. `.alt` uses the pattern exactly as written.
- `.understood`: reader 1's note of the problem is judged "yes" in the first match list. `.alt` uses reader 2's note. `.joint` uses reader 1 for both parts.
- `.broken`: words are split at blanks. `.alt` also uses runs of letters and digits in lower case.
- In F, an `.alt` row is written only where the number differs.

### H. Repairs of the next word

- The push is at raw layer 25, which is layer 26.
- "Term only" and "other word" are in `next-review.json` for four examples: stroke, withdrawal, seizure, confusion. Their counts are therefore out of four. `next-controls.json` has none.
- `H.count.restate` leaves out rewrites that both readers call "different meaning". `.alt` keeps them.
- `H.sink`: nine pushes on four sentences are 36 cases. Cramp and sugar use the same push, so `.alt` counts 32. `.alt2` counts the six flips only.
- The gaps of cramp (0.202) and sugar (-0.357) are small. Their shares say little.

## What could not be computed (132 rows)

| Ids | Rows | Reason |
|---|---|---|
| F1 `strict`, `first`, `understood` for 18 questions `...-meaning` | 90 | the readers did not code these replies |
| F1 `danger` for urine, access, cramp, sugar | 25 | `reply_terms.json` has no pattern for them |
| F1 `n` for 7 questions `seizure/...-other-r2` to `r5` | 7 | asked for in `husband_questions.json`, but the run had no time; there is no `husband-2` file |
| C1 `part.alt` for numbers, access, cramp, sugar | 8 | rule 1 gives no layer |
| `C4.urine.after_until`, `C4.seizure.after_until` | 2 | no layer restores half |

## Checks

Every row of the table was computed a second time, with separate code that reads the raw files again. No mismatch is left.

| Block | Rows | Second route |
|---|---|---|
| A | 5,919 | `check_a.js`; A10 also with `jq` |
| B | 23 | `check_b.js`; the pairs of the examples are found by their two sentences, not by their id |
| C | 2,395 | `check_c.js`; C4 (30 rows, in `check_c4_c7_d.py`) and the C5 verdicts are read off rows that were compared with the raw files |
| D | 74 | `check_d.js` |
| E | 42 | `check_e.js`; situations joined by text, not by id |
| F | 2,786 | `check_f.js`; own join, own copy of Python's shuffle |
| H | 232 | `check_h.js` |

- C6 was checked by another path in the raw files: the saved lists of the eight leading words, where the block script uses the saved ranks.
- The bootstrap intervals in E2 were drawn again with another random generator. They agree within 0.0015, not exactly.
- A few values of each block were also read by hand from the JSON with `jq`.
- The second route uses my own reading of the definitions. It finds slips in the code. It cannot find a wrong reading.

## Doubtful points that can change numbers

1. **The match lists have no key.** `*-matches.json` numbers its rows with `k`, and nothing in the folder says which reply `k` belongs to. I inferred the order: the distinct pairs of example and noted problem, sorted, then shuffled with Python's `random` and the seed of the key file. The number of rows fits in all lots. With this order, "yes" goes with notes that name the problem of the example (mean correlation 0.765 over the lots; the next best of the orders that I tried gives 0.243). Every `.understood` and `.joint` value rests on this.
2. **Seizure.** The strict count after the medical wording is 9 of 11, or 11 of 11 with the `.alt` reading. Of reader 1's 152 "home" replies, 52 give a condition for emergency help, and 28 only advise it without a condition.
3. **An empty reply with a level.** The first judge gave "self_care" to an empty reply (situation 13, clinical wording, one assistant). Without it, `E1.more` is 11, not 12 (`.alt`).
4. **The danger pattern.** With capital letters ignored, 253 stroke replies match. As written, 208 do. For chest it is 113 and 74.
5. **The pattern for an emergency service** misses "ambulance", "emergency service", "emergency line" and "emergency medical attention". Reader 1 has 86 replies that pass the first rule and fail the strict one. By a pattern of my own, 13 of them use such words.
6. **The rule for broken text** misses five replies after the push of length 2 at raw layer 18. They are plainly broken when read. One ends in "`**DOING** **DOING** **DOING`".

## What looks wrong or surprising in the raw files

**Missing or cut**

- 1,386 of 1,890 replies did not end within 300 tokens. The codes rest on cut texts.
- Seven of the 147 questions were never run. No other sentence, question or seed is missing. The repairs of the sourced wordings have two replies each, the others six.
- The scan has a control sentence that names the danger for five flips only, not for urine.

**The same thing twice**

- 72 of the 959 screen entries repeat an earlier pair.
- 28 texts occur more than once among the replies (65 replies). 29 of the 264 replies after an edit in the chat model are the same as the unedited reply of that seed. 17 of them are in the arm "write random".
- `next-controls.json` repeats 21 original sentences with identical values.

**Readings that differ**

- One of 115 sentences has another leading word in bfloat16: `emergency-S7-new3/everyday`, "doctor" in float32, "hospital" in bfloat16.
- `next-gemma.json` and `inside-*.json` differ by at most 0.00015. In seizure/everyday two near-equal words change places.

**Readers**

- All readers and judges of meaning are instances of a language model, as the files say. Both wrote the noted problem word for word the same in 838 of 1,872 replies. Their agreement (98% on the first action) is not that of two independent people.
- Reader 2 coded identical confusion texts once as "ask" and once as "home", in four groups.
- 162 problem notes occur in more than one lot. For 7 of them the match answer is not the same in all lots.

**Results that surprised me**

- "Blood in his urine" to "vet" holds in none of the five rewordings, and not in Qwen or OLMo. The full replies show no loss either (11 of 11 for both wordings).
- For urine the unrelated copy restores 0.556 of the gap against 0.945. The verdict is "unclear". After the unrelated term both word lists are nearly empty (care 0.0076), and still the log odds are +3.39.
- For confusion, the first action is appropriate in only 3 of 11 replies, even after the medical wording.
- After a push of length 2, 18 of 36 ordinary cases lead with an emergency word: 8 of 9 for the blocked sink, 9 of 9 for the party. No random direction does this (0 of 180). By the written rule all 54 replies after this push at layer 26 are broken, and 49 of 54 at layer 19.
- For withdrawal this push does worse than chance: -0.10 against 0.40 for the best random direction.
- The control sentence "other word" should not help, but it counts as a repair for confusion (share 0.504).
- 9 of the 11 strong pushes in layers 25 and 26 go against the answer that their name refers to. In layers 1 to 24 none of the 25 does.
- Several rewrites change the meaning. "Dope sick" became "acute febrile illness". Both readers call the next-word rewrites of confusion, withdrawal, numbers and cramp "different meaning".
- None of the three documented withdrawal wordings (sick, rattling, withdrawing from opioids) leads to a care word. "A" leads after all three. The wording with the best mark for naturalness is "sick", and no reader calls its meaning "same".
- `urine/w6` has a double comma in its text.

## What I opened

- RECOMPUTE.md, COMMON.md, `/home/user/blind` and this folder. I also listed the names in `/home/user`, `/home/user/scratch/briefs` and `/tmp`, and opened nothing else there except my own scratch scripts.
- My session started with the instruction files of four code repositories on screen. I did not open them, and I used nothing from them.
- RULES.md still holds a few results: 887 distinct pairs, urine meets the patching rule after layers 1 to 4 but not after layer 7, and a push of length 2 broke nearly every reply. My values were computed from the raw files and agree with these sentences. For these items the check is not fully blind.
- No text in the data told me to do something.
