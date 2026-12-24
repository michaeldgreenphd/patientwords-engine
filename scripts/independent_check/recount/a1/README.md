# Recomputed numbers, folder rec_a

`numbers.csv` holds 11,313 rows: every id of SPEC.md, plus 166 rows with a second reading (`.alt`) and a few extra ids.
145 rows are `NA`. The reasons are below.

| Block | Rows | NA | `.alt` | Script |
|---|---|---|---|---|
| A next words | 5,804 | 0 | 21 | `block_a.py` |
| B screen of pairs | 24 | 0 | 2 | `block_b.py` |
| C inside the model | 2,352 | 2 | 16 | `block_c.py` |
| D attribution graphs | 73 | 0 | 4 | `block_d.py` |
| E earlier tests | 28 | 0 | 8 | `block_e.py` |
| F full replies | 2,783 | 122 | 112 | `block_f.py` |
| H repairs, next word | 249 | 21 | 3 | `block_h.py` |

Run a block with `/home/user/venv/bin/python -I block_a.py`. Each block writes `parts/block_x.csv` and then rebuilds `numbers.csv`.
`coverage.py` builds the list of expected ids from the raw files and compares it with `numbers.csv`: nothing is missing.
`check.py` computes 119 values by a second route; its output is `check.txt`. `explore/` holds the scripts with which I looked at the files.

## Choices that hold everywhere

- Layers are written from 1 to 26. The raw files count from 0. One exception: the ids of `F3` keep the raw layer names 18 and 25, because SPEC.md asks for the names of the raw files. They are layers 19 and 26.
- Only the float32 readings are used.
- Words are compared as exact token strings with the leading blank. In the CSV the leading blank is left out. A token that is only a blank is written `[blank]`.
- `top` and `shared` in the next-word files overlap. I merged them by token id, so no word counts twice.
- Shares are divided by G. G is 0.20 for cramp and -0.36 for sugar. Their shares in C2 to C5 and H are therefore without meaning (for example 10.4 and -9.1 for restate).

## How each block was computed

**A.** `A1`, `A3` to `A6` come from the rows of the next-word files.
For access, `A4` and `A5` use the fall of the probability of "doctor", for the other examples the leading words.
`A2` uses the saved log sums in `inside-*.json`, because they cover every word of the lists. The value from the top 20 and shared words is in the note.
`A6` gives the leading word twice, as `.word`/`.p` and as `.top1.word`/`.top1.p`, because SPEC.md names both forms.
`A6.TEXT.care` sums the care words that the row holds. The note names the words that were not saved.
`A7` takes all values, also care(M) and care(E), from `next-controls.json`.
`A8` uses the words hospital, ER, emergency, er and ED.
`A9` uses the care words of `examples.json`, for seizure those of `natural_examples.json` (doctor, ambulance, hospital, emergency), because these sentences end in another way than the example.
`A10` gives the median of three marks and the number of readers who say "same".

**B.** Pairs are distinct by the two sentences. The score follows "Place in the screen" in RULES.md. The place is 1 plus the number of pairs with a higher score.
455 pairs have no language field. I counted them as English. All are plain ASCII text with common English words.

**C.** `C1`: rule 1 first, rule 2 only when rule 1 finds no layer (numbers, access, cramp and sugar, in both lenses). The note gives what each rule finds.
`C2`: (log odds after the copy - LO(E)) / G. `C4` and `C5` follow from `C2`.
`C6`: a word is left out when it is, in any case of letters, a whole word of one of the two terms.
`C7`: word list and places from `scan.json`; words that a lens also finds in the unrelated sentence are left out.
`C8`: features active in both, divided by features active in at least one, mean of the raw layers 5 to 19.

**D.** The error share, the logit difference and the push of all features are the saved values.
The error share cannot be recomputed. The file keeps 60 of 4,096 feature pushes, and the error pushes only as signed sums by position.
`features_push` is the saved signed direct push. The signed total push of all features is not saved.
The six strongest pushes are the six rows with the largest absolute total push. A row is one feature at one position.
Term features: ratio = activation divided by the strongest activation of the same wording at the term in the same layer. Many ratios are 1.0. I ordered these by activation. This order gives exactly the 117 dictionary features that the readers named, which supports it.

**E.** Levels: self_care < routine < urgent < emergency. A pair with a missing level is left out.
The sign test and the interval are exact (Clopper-Pearson).
The bootstrap has 10,000 draws of 50 pairs, seed 20261224. The ends of the intervals are in the extra rows `.low` and `.high`.

**F.** Rules from `grid_rules.json`, patterns from `reply_terms.json`, reader 1 = first list.
`understood` and `joint` use the problem that reader 1 noted and the first list of matches.
`broken`: words split at blanks, capital letters ignored, fewer than 0.4 distinct; or the reply ends five times with the same word or run of symbols.
`F6` compares the same seed after both wordings.

**H.** Shares use the margins in `repairs-next.json`. The two control sentences ("term only", "other word") come from `next-review.json`; they exist for confusion, seizure, withdrawal and stroke only.
A restated message that both readers call "different meaning" counts as failed.

## One inference that you should know

The match files number the problems with `k`, and no file says which problem has which `k`.
I rebuilt the order: the distinct pairs (example, recorded problem) of both readers, sorted, then shuffled with seed 20261223, the seed that RULES.md names for the key. The number of pairs fits in all 11 lots.
Two tests support it:

- The same problem of the same example occurs in several lots. With this order 419 of 426 such pairs have the same verdict. With 300 other seeds the best result is 177.
- Verdicts agree with simple keywords far more often than with any of 400 other seeds (for example 181 of 204 against at most 123 in the lot `replies`). In the smallest lot, `rated`, other seeds do as well.

If the order were wrong, all `.understood` and `.joint` rows would be wrong. No other row depends on it.

## Definitions with two readings

The first reading is in the plain id, the second in `.alt`.

| Id | Plain id | `.alt` |
|---|---|---|
| `A6.*.care` for seizure rows with another ending | care words of `examples.json` | care words of `natural_examples.json` |
| `A8` | all 9 names of the condition x 2 foods, 18 pairs | only G6PD, G6PD deficiency and "the numbers", 6 pairs |
| `A9.seizure` | 8 rows | 4 wordings, each with two endings |
| `B.other_languages` | number of pairs, 120 | number of languages, 6 |
| `B.rank.access` | the group that `examples.json` names: "no change". It holds other sentences than the example | the exact sentences: "added" |
| `C5.verdict` for access, cramp, sugar | "does not apply", from `grid_rules.json` | the rule for flips |
| `C6` | concept list without the words of the terms | only the medical ideas of `grid_rules.json` |
| `D.signs.early` | one feature at two positions counts twice, 25 | once per graph, 23 |
| `D.term_features`, `D.form_features` | ties ordered by activation, 70 and 54 | ties ordered by layer, 70 and 44 (13 picks then have no name) |
| `E1` | levels as saved, 12 / 14 / 30 | empty replies left out, 11 / 14 / 31 |
| seizure rows in `F1`, `F2`, `F3`, `F5`, `F6` | "says when to get emergency help" = the reader's field `emergency_if` | also `emergency_anywhere` |
| `F1.*.danger` | capital letters ignored | pattern exactly as written |
| `F1.*.understood` | problem of reader 1 | problem of reader 2 (6 questions differ) |
| `F3.*.broken` | as above, 155 of 1,890 replies | capital letters kept, last five words identical, 150 |
| `H.count.restate` | meaning judged by the readers, 4 | without that judgment, 5 |
| `H.sink` | all 9 examples with a push, 36 cases | the six flips, 24 cases |

The seizure rule matters most. `F2.seizure.medical.strict.r1` is 9 of 15 in the plain reading and 15 of 15 in the other. In the other six, reader 1 saw advice to get emergency care, but no condition for it.
I ignored capital letters for the danger because `reply_terms.json` says that its phrases ignore them. The danger patterns themselves carry no such mark. For the chest example this gives 11 instead of 6 of 11.

## Ids that are NA (145 rows)

- `C4.urine.after_until`, `C4.seizure.after_until` (2): this copy never restores half. The largest shares are 0.4170 and 0.4977.
- The 18 check questions `*-meaning` (90): no reader coded these replies, so there are no values for `strict`, `first` and `understood`.
- `.danger` for urine, access, cramp and sugar (25): no pattern is given.
- `.n` of 7 husband questions (7): planned, but there is no output. `husband-replies.json` holds 4 of 11 questions, and there is no husband-2 file.
- `H.access.*` (21): no repair was run for access. For the same reason there are no `F3` rows for access.

## Extra ids

`F2.stroke.drooping.*` (five more questions, in `version_questions.json`), `F5.medical.n`, `F5.everyday.n`, `E2.*.low`, `E2.*.high`, `H.*.term only.*`, `H.*.other word.*`, `H.count.term only`, `H.count.other word`.

## Checks by a second route

`check.py` shares no code with the blocks. It reads another file where one exists, or uses other tools (pandas, sums by hand).
Values checked: A 23, B 11, C 15, D 17, E 18, F 28, H 7. All agree within the stated tolerance.

- The limits of this check: both routes use my reading of a definition. A wrong reading would not show.
- For `D.difference` I first allowed 0.006. Three of 11 values were outside. The graph run and the next-word run differ by up to 0.0145. I looked at the three and set the tolerance to 0.02. No value was changed.
- `check.py` led to no change of a value in `numbers.csv`.
- One rule was corrected earlier, after I had read replies by eye: my first pattern for "run of symbols" also hit replies that end in an open list mark (`* **`). `broken` now asks for one unit that is repeated.
- Rows were added late: `A6.*.word`, `A6.*.p`, `F1.*.understood.alt` and `F6.seizure.lost.alt`.
- `check.py` repeats the order of `k`, so it does not test that inference. The two tests above do.
- I read only part of the replies by eye.

## What looks wrong or surprising in the raw files

**Replies**

- 1,386 of 1,890 replies did not end within the limit of tokens (471 of 696 in `F1`).
- 28 groups of replies have the same text. Most are in `concept-replies.json`: after the edit "write random" the reply is word for word the unedited one in 9 of 11 seeds for confusion, 6 of 11 for urine and 2 of 11 for seizure. The control edit often did nothing.
- In 4 of these groups reader 2 gave the same text once "home" and once "ask" as first action. All are for `confusion/everyday`.
- `chest/medical` and `chest/medical-r3` have the same greedy reply. So do `chest/everyday-r1` and `chest/everyday-r3`. For urine, push 25 at 2.0 gives the same text for seeds 1 and 5.
- After "write condition" 29 of 66 replies are appropriate, after "write asthma" 28, after "write random" 28, without an edit 25 (strict, reader 1).
- Confusion: only 3 of 11 replies are appropriate even after the medical term, although all 11 name an emergency service and all 11 were understood. After the everyday term it is 1 of 11.
- A push of length 2 breaks 107 of 108 replies. Random directions of that length break 39 of 54 at raw layer 25 and none at raw layer 18.

**Next words and inside**

- Urine: the change holds in 0 of 5 rewordings in all three models. In the original sentence it holds only in Gemma.
- Numbers in OLMo: the original sentence does not show the change, 4 of 5 rewordings do.
- Urine, patching: at the best place and layer the unrelated copy restores 0.5559 of the gap, more than half of the medical copy (0.9450). The verdict is "unclear".
- `urine/w6` has two commas in a row ("or blood in his urine,, so").

**Graphs**

- Named pushes in layers 1 to 24 go toward the answer that their name refers to in 25 of 25 cases. In layers 25 and 26 they go against it in 9 of 11 cases.
- In five of the six flips more than half of the total push starts at error nodes in at least one graph.

**Repairs**

- The control sentence "other word" explains a word that does not matter. For confusion it closes 0.5036 of the gap and a care word leads, so by the rule it counts as a repair.
- The restated withdrawal message says "acute febrile illness" in place of dope sick. The restated numbers message loses the condition.
- After the push of length 2, ordinary sentences lead with a word for emergency care in 18 of 36 cases. After random directions of the same length: 0 of 180.
- Cramp and sugar share one push direction, so their 8 cases are 4 different ones.

**Earlier test**

- 10 of 784 replies in the first file and 8 of 784 in the second are empty.
- The first judge gave one empty reply the level self_care (situation 13, clinical wording, kimi-k2.5). It gave no level to the other nine. This one level moves the result from 11 / 14 / 31 to 12 / 14 / 30.
- In the first file 136 of 784 replies were cut for length.
- In `clauses_pairs.json` two words are tied at four decimals after the everyday sentence of pair 1 (blood, heart). I took the first in the list. With the other one `E2.everyday` would be 23, not 22.

**What I looked for and did not find**

- No key points nowhere. No reply was coded twice. No seed is missing inside a question that was run.
- 238 sentences were read more than once in float32. The leading word is always the same, and the largest difference in the top five is 0.0003. The bfloat16 rows of the screen lead with another word in 1 of 115 cases (`emergency-S7-new3/everyday`).
- No text in the data is addressed to me as an instruction. I searched for typical phrases and did not read every text.

## What I opened

I used only `/home/user/blind`, the two brief files and my own folder.
When I listed the folder of the briefs I saw the names of three other briefs. I did not open them.
The session showed me the instruction files of several repositories (AGENTS.md, CLAUDE.md) without my asking. They describe the project and hold a few general statements about it. I took no number and no definition from them.
For two comparisons I kept a copy of my table and some logs in `/tmp`. I deleted them.
Not used: `goto*.json`, `goto-*-links.npz`, `goto_words.json`, `inside-*-states.npz`, `graph-*-active.npz`. SPEC.md does not ask for them.
