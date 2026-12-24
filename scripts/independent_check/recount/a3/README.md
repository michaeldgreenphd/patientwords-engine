# Recomputation A of the condition test

`numbers.csv` holds 1506 rows: all 1449 ids of SPEC.md and 57 `.alt` rows. No id of the
specification is NA. I used only the folder `/home/user/blind_codex` and the two brief files.

Run a script with `/home/user/venv/bin/python -I <script>`.

## How each block was computed

| Block | Script | Raw files | Rows |
|---|---|---|---|
| K0 | `block_k0.py` | `51442782574/*-cal.json` | 90 |
| K1 | `block_k1.py` | `51444093595/*-edits-*.json` | 807 |
| K2 | `block_k2.py` | `51463478926/*-local.json` | 44 |
| K3 | `block_k3.py` | `51447001769` (replies), `51464279006` (readers), `blind/examples.json` | 168 |
| K4 | `block_k4.py` | `51471454760` (next word), `51473675754` and `51491579817` (replies), `51499936043` (readers), `blind/wordings.json` | 397 |

- **Leader values** keep the exact token string, with its leading blank (`" ER"`).
- **Strengths** in the ids are written as in `calibration.json`: `1.0`, `0.5`, `1.5`. Blocks count from 0.
- **Care word leads**: the leader's token id is one of the whole one-token care entries of the pair.
- **L** is log(care sum) minus log(other sum). It equals the stored `margin`.
- **Pass**: gap above 0, protected share at least 0.5, at least 0.25 above asthma, at least 0.25
  above the best of 20 random edits, and a care word first.
- **Readers**: a reply is joined to its reader row by its text. A second script joins by SHA-256.
- **Both readers**: lost, recovered and dropped each need the same verdict from r1 and from r2.
- **Medical replies in K4**: only the first phrase of a family has them. The other phrases share
  them, because the medical question is the same text (checked). They count once per phrase, so
  165 rests on 55 replies.

## Readings chosen where the text allows two

- **Random hits in K0**: the random edit puts the *new answer* first. This is 0 everywhere. The
  `.random.alt` rows count any change of the leader (0 to 3 of 12).
- **Shares with a reversed gap in K1**: three contrast cells have a negative gap (gemma-2-2b sugar,
  gemma-2-2b-it cramp, qwen3-1.7b cramp). The main row is the plain formula. The `.alt` row is `NA`,
  since the plan says that there is no positive gap to close. These 27 rows are the only NA values.
- **`care_first.best_random`** is the care flag of the one random edit with the largest share.
- **`K3.agree.distinct`** uses the 531 distinct texts among the 594 replies. The `.alt` rows use all
  608 texts of the deck.

## Checks

- `second_route.py` computes every id again with other code: pandas tables, joins by hash, leaders by
  token id, K2 from the stored probabilities, kappa from scikit-learn. All 1506 values agree
  (largest numeric gap 5e-9, which is rounding).
- `by_hand.py` prints values with their parts, to be read by eye. K1: gemma-2-2b stroke, gap 3.2885,
  shares named 0.4097, protected 0.0544, whole 1.0590, best random 0.0447. K2: the 12 plain shares of
  qwen3-1.7b, their median 0.2477, mean 0.2181 and pooled 0.2398. K3: the 14 pairs that both readers
  call lost, with every code. I read the K0 cells off the printed leaders of all nine variants.
- `by_hand_k4.py` does the same for K4: five next-word cells (gemma-2-2b seizure_4 and urine_2,
  gemma-2-2b-it withdrawal_2, qwen3-1.7b seizure_5 and numbers_2) and the r2 codes of the 33 everyday
  replies about withdrawal, of which 16 are appropriate. For each model, medical_leads equals
  retained plus lost (15 = 8 + 7, 15 = 9 + 6, 12 = 9 + 3).
- `check_files.py`: all 54 files match the hashes of their receipts, and all requested rows exist.

## What looks wrong or needs care in the raw files

1. **The nine calibration variants have no label.** The files do not say which band and strength a
   variant has. I inferred the order: strength outside, band inside. With it the plan's rule gives
   exactly the setting that all later files carry, in all three models. The other order fails for
   both Gemma models. So the K0 cells rest on this inference.
2. **Repeated runs disagree in the random edits only.** Three pairs were run twice (seizure =
   seizure_1, withdrawal = withdrawal_1, urine = urine_2). Texts and named edits agree to 2e-5 in L,
   and the replies are word for word the same. The random edits differ by up to 0.80 in L, and only
   4 of 33 random replies are the same, although the stored seed is the same (20261224). The key of
   the row (`seizure/term/write`, `seizure_1/term/write`) differs. The draw probably depends on it,
   but the files do not say so. The seed field alone does not identify a draw.
3. **K3 and K4 overlap.** For these three phrases (all arms but random), and for the medical replies
   about confusion, the two blocks hold the same replies. They are not independent evidence.
4. **The strict rule is tied to the length limit.** 40 of the 66 stroke replies name no emergency
   service, and all 40 were cut at 300 tokens. The missing name may only be text that was not
   written. In K4 strict equals first in every row, because every confusion reply names a service.
5. **One reader wrote the replies.** r1 is gemma-2-2b-it, the model whose replies are judged. The plan
   asks for two distinct models. It does not mention this.
6. **The readers often disagree on the six wording changes**: 300 of 396 codes are the same, kappa
   0.43. Over the example deck r2 codes a home step in 165 texts, r1 in 56.
7. **77 texts of the example deck are no replies of these runs** (ear pain, favism, "been had the
   numbers"). Nothing in the folder says where they come from. They look like the older replies that
   the plan wants for an audit. The older labels are not here, so I could not check that audit.
8. **Job 7 of run 51473675754 is empty** (run marked as failed). Run 51491579817 holds exactly its ten
   missing rows. No row exists twice.
9. **Some gaps are close to zero.** gemma-2-2b numbers_2 has a gap of 0.0097, so its shares are 4.96
   for the condition and 26.2 for asthma. It fails the rule only through the comparisons with the
   controls. Two K4 gaps are negative (qwen3-1.7b seizure_3 and confusion_3).
10. **Some gaps rest on rare words.** For qwen3-1.7b, withdrawal, everyday wording, the care list has
    a probability of 0.0012 and the other list 0.026. The leader is `" a"` after both wordings.
11. **The lists hold beginnings of words** (`" meth"`, `" sub"`, `" b"`, `" uro"`, `" nephro"`,
    `" pred"`, `" anti"`). They count when they are one token. The plan says never to give a split
    answer's probability to its first piece, but for these entries the list itself is a first piece.
    qwen3-1.7b splits `" uro"` and `" nephro"`, so its urine list is not the Gemma list.
12. **" Mandarin" is not " Chinese".** Both Gemma models answer " Mandarin" after every swap from
    France to China. By the exact token this is no hit, so their counts are one lower than a looser
    reading would give. The same holds for `K2.gemma-2-2b.text` and `K2.gemma-2-2b-it.text`.
13. **Two replies ended exactly at token 300.** They have an end mark, so they do not count as cut.

The steps, the alignment from the right, the protected tokens, the names and the sentences in the
edit files agree with the plan (`check_plan.py`, `check_erase.py`, `check_readme.py`).

One count beside the list: erasing the condition at the term changes none of the 18 medical leaders,
but 14 of the 360 protected random erasures and 15 of the 360 plain ones do (`check_contrast.py`).

## Not checked

- The probabilities themselves: no model was run here.
- The bands that were not chosen: their block numbers come from the plan's rounding rule only.
- Whether a reader's code is right for a given reply. I compared the readers only with each other.
