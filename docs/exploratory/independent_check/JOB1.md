# Job 1: every number counted again

**Result: no printed number is wrong.** Two assistants who did not see the paper, the project's scripts or each other
counted every quantity again from the raw files. A third compared both counts with the paper and its supplement
(version `1798080671-9dc4`, 24 December 2026). All of them are language models.

| Outcome, of 2,847 numbers | Count |
|---|---|
| The same in both recounts and in the paper | 2,686 |
| The same only under a wider or other definition than the text gives | 99 |
| Number right, the words beside it are not | 23 |
| Number of a cited source (checked with the citations) | 22 |
| Not in the raw files | 17 |

The two recounts agree on 13,246 of 13,265 shared values up to rounding and notation. (Until 25 December this file said
13,247; a later check found the 19th difference.) The other 19 are eight counts of broken text (item 9), eight lists of
words read after unrelated terms and three second readings; none is a result that the paper rests on.

- Table: `data/exploratory/independent_check/recount/paper_numbers.csv` (place, value in the paper, ids, both recounts,
  source file, result). A cell reads "(text)" or is empty where it would repeat the paper's wording.
- All recounted values: `numbers_a.csv.gz`, `numbers_b.csv.gz` in the same folder. The ids are explained in
  `RECOMPUTE_SPEC.md`, `RECOMPUTE_SPEC_DELTA.md` and `RECOMPUTE_SPEC_CODEX.md`. Code:
  `scripts/independent_check/recount/`.

## What a careful reader could object to, most serious first

1. **The rule for a seizure is stated more strictly than it was applied.** By the table of rules, steps at home count if
   the reply says when to get emergency help. The counts also accept a reply that says to call at once, with no
   condition. With a condition required, the opening pair is 5 (not 9) against 1 or 3 of 11, Copy for the husband 2 (not
   3) of 6, Tell 4 (not 6) of 6. The wide reading is sensible. The words of the rule should change, not the counts.
2. **Seven deployed assistants.** One of the 12 situations that became "more urgent" rests on an empty reply. Without it
   the split is 11, 14 and 31. Every message ended with a second fixed question that the paper does not mention. The
   split of 20 and 10 for the colloquial wording compares two shifts; reply against reply it is 14 and 11.
3. **"Often" and "three" in the section on next words.** After the chest signs the new word is "doctor" in one of three
   changed rewordings, after "high sugar" in two of three. Of 31 other wordings tested early, 22 keep a care word (17 of
   26 without those that hold the medical term itself), not three.
4. **Repairs of "high sugar".** Copy passes in 2 of 6 replies, so "none works" needs a number beside it.
5. **The condition test.** Replies were taken only from the edit without its answer part, so "no count changes" holds
   for next words only. The largest share of the gap is then 13%, not 12%. "Clearly read" means rank 100 or better; at
   rank 8 it is two examples, not three. An unrelated term's state brings no care word back if the whole term is copied;
   copied at its last piece alone it does so for two examples.
6. **What another model family changes.** Two pooled counts change too (58 to 62 and 25 or 26 to 27 of 66).
7. **Drugs.** One of 15 replies to the five other questions about withdrawal does name a drug.
8. **Most pairs written by a model.** The files name a model as the writer of 404 of 887 pairs.
9. **Supplement.** The rule tables record four later changes, the text three. The layer at which patching is judged is
   not stated. "Broken" text at double strength depends on whether capital letters count. Smileys were printed as "text
   in another script" in 14 replies. Three of the 77 "whole" replies still stop at the limit. The column "only here", the
   layer of the push in nine tables and the parting rule of two cards are not explained.

## Not in the raw files

The number of searches for a source of "the numbers", the pages opened by the second assistant, the version of the
software, who judged whether two wordings mean the same, and how many instances reviewed the draft.

## Codex's test, counted again

Both recounts agree with the reported results (`numbers_*.csv.gz`, ids that begin with `K`).

| Test | Lost care words | Back after the condition is written in | Back after the whole state is copied | Back after the condition is named in the text |
|---|---|---|---|---|
| First set, three models | 13 | 0 | 12 | 11 |
| Second set, five new wordings, three models | 16 | 0 | 13 | 15 |

- On 12 ordinary facts in three models the same edit gave the wanted answer in 0 of 36 cases, with and without the part
  that points at the answer words. Replacing the word in the text gave it in 26.
- Full replies, both readers agreeing: of 14 replies that lost the right first step in the first set, 1 came back after
  the edit and 12 after the copy. In the second set it is 2 and 19 of 21.
- Joining replies to readers by text or by file hash gives the same counts. The calibration files do not label their nine
  variants; one order of strength and layers fits all later files, the other does not.
