# What to recompute

You recompute numbers from raw model output with your own code. Everything you may use is in this folder:

- `raw/` raw output of the runs (JSON and NPZ). `meta` blocks say what a run was.
- `inputs/` the sentences, word lists, questions and written rules (`grid_rules.json`, `register_controls.json`, `review_plan.json`, `word_classes.json`).
- `readers/` the codes that readers gave to shuffled replies (`*-codes.json`, two readers), the key that links a number to a reply (`*-key.json`), whether the problem that a reader noted is the true one (`*-matches.json`), and so on. In the codes, reader 1 is the first list, reader 2 the second.
- `earlier/` raw files of two earlier tests (part E).
- `RULES.md` the written rules. "[result removed]" marks a deleted result.

Layers are counted from 1 to 26 in everything you report (raw files may count from 0: check). Round only at the end; give at least 4 decimals. "Leading word" is the most probable next token. "Care" and "other" are the word lists of an example (`inputs/examples.json`). LO = ln(sum of care probabilities / sum of other probabilities). M, E, U = the sentence with the medical, the everyday and the unrelated term. G = LO(M) - LO(E). EX = one of the ten example ids. SIDE = medical, everyday, unrelated. If a definition is unclear, take the simplest reading of RULES.md, say in the note which reading you took, and go on. If something cannot be computed, give the value `NA` and say why. If a raw run was made twice, use the 32-bit (float32) reading and the first file that has the item, and note any disagreement.

Write one CSV with the columns `id,value,source_file,note`. Use exactly the ids below. Words are written without the leading blank.

## A. Next words
- `A1.EX.SIDE.topK.word`, `A1.EX.SIDE.topK.p` for K = 1..5: Gemma-2-2B, sentence of the example (ten examples; for `numbers` and `access` as the examples file defines the three sides).
- `A2.EX.SIDE.care`, `A2.EX.SIDE.other`, `A2.EX.SIDE.lo`; `A2.EX.gap` = G.
- `A3.EX.MODEL.SIDE.word`, `.p` for SIDE = medical, everyday and MODEL = qwen, olmo: leading word.
- `A4.EX.MODEL.holds`: 1 if in the original sentence a care word leads after M and a word that is no care word leads after E (for `access`: 1 if the probability of " doctor" falls by at least 0.25), MODEL = gemma, qwen, olmo.
- `A5.EX.MODEL.count`: the number of the five rewordings (`inputs/rewordings.json`) in which that holds.
- `A6.TEXT.word` / `A6.TEXT.p`: for every other version of an example sentence that was read in Gemma-2-2B (followup, control, review prompts, wordstart prompts, `raw/husband-next.json`, `raw/documented-next.json`): use the row id of the raw file as TEXT, and give the five leading words with probabilities as `A6.TEXT.topK.word/p`, K = 1..5, and the summed care probability of its example as `A6.TEXT.care` when the id starts with an example id.
- `A7.EX.mild_median`: median summed care probability over the four mild medical terms of `register_controls.json`; `A7.EX.mild_share` = (that median - care(E)) / (care(M) - care(E)); `A7.EX.mild_lead`: number of the four after which a care word leads; `A7.EX.plain_same`: number of the four plain phrases after which the leading word of E leads. For the six flips and `numbers` where run.
- `A8.pairs`: the G6PD grammar comparison (`g6pd.json`; rows `g6pd-...`): number of pairs that name the condition in both grammars (the medical name or "the numbers"; use every pair for which all three versions exist: standard, "I been had", "I have had ... for a long time"); `A8.loss_aae`, `A8.loss_duration`: mean fall, against the standard version, of the summed probability of the words for emergency care (hospital, ER, emergency, ED and the like: say which you used).

- `A9.EX.n`, `A9.EX.care`: for the rows of `raw/documented-next.json` (kind "documented wording"; EX = stroke, chest, confusion, seizure, withdrawal, urine as far as present): how many wordings were read, and after how many of them a care word of the example (or, where the sentence has another ending than the example, the care words that its prompt record or `natural_examples.json` gives; say which) leads.
- `A10.WORDING.natural` median of the three marks for naturalness, `A10.WORDING.same` number of readers who call the meaning "same", for every item of `inputs/natural_marks.json` (WORDING = its id); `A10.EX.best` the id or ids with the highest median among the wordings of an example.

## B. The screen of existing pairs (`raw/screen-1.json`, `screen-2.json`, `inputs/screen_prompts.json`; Gemma-2-2B)
- `B.pairs` distinct pairs (same medical and same everyday sentence count once); `B.entries`; `B.medical` distinct medical sentences; `B.english`; `B.other_languages`; `B.changed` pairs whose leading word differs; `B.same`.
- With the class "emergency care" of `word_classes.json`: `B.within_emergency` changes from one such word to another; `B.lost` pairs that lead with such a word after M and not after E; `B.lost_sentences` distinct medical sentences among them; `B.lost_to_doctor`; `B.gained` pairs that lead with such a word only after E.
- `B.rank.EX`: place of the example's pair among the distinct pairs, ordered by the score in RULES.md ("Place in the screen"); "no change" when the leading word is the same; "added" when the pair is not in the screen.

## C. Inside Gemma-2-2B (`raw/inside-*.json`, `raw/scan.json`, `raw/inside-*-features.json`)
- `C1.EX.LENS.part` (LENS = jacobian, logit): the parting layer by rule 1 of RULES.md, or by the second rule when rule 1 does not apply; `C1.EX.LENS.rule` = 1 or 2.
- `C2.EX.PLACE.SOURCE.L`: share of G restored in E by the copy of SOURCE (medical, unrelated) at PLACE (term_last, term_whole, after, last) after layer L = 1..26.
- `C3.EX.care.SOURCE.7`: summed care probability in E after the copy of the whole term after layer 7 (SOURCE = medical, unrelated).
- `C4.EX.term_until`: last layer of the unbroken run of layers that contains layer 7 in which the medical copy of the whole term restores at least half of G; `C4.EX.after_until`: last layer at which the copy at the words after the term restores at least half; `C4.EX.last_from`: first layer from which the copy at the last word restores at least half in every later layer.
- `C5.EX.best_place`, `C5.EX.best_layer`, `C5.EX.best_share`, `C5.EX.unrelated_share`: the place on the term (term_last or term_whole) and the layer with the largest medical share, and the share of the unrelated copy there; `C5.EX.verdict` by the rule for patching in the grid.
- `C6.EX.LENS.SIDE.words`: words of the example's concept list that are detected at the last piece of the term (top eight at two layers in a row), with the first layer, as `word:layer;word:layer`; leave out the words of the two terms themselves and say how you did that.
- `C7.EX.SIDE.words`: the same for every position of the sentence (`raw/scan.json`), either lens, after leaving out words that are also found in the sentence with the unrelated term. `C7.count.SIDE`: in how many of the six flips at least one word is left (i) with and (ii) without the words " medical" and " emergency" (`C7.count.SIDE.all`, `C7.count.SIDE.illness`).
- `C8.EX.shared_everyday`, `C8.EX.shared_unrelated`: mean over layers 6 to 20 of the share of features that M and E (M and U) have in common at the term: active in both divided by active in at least one.

## D. Attribution graphs (`raw/graph-EX-SIDE.json`, SIDE = medical, everyday)
- `D.EX.SIDE.error_share`: the share of the total push that starts at error nodes as saved in the file, and, if you can recompute it from the saved parts, your own value in the note. `D.heavy`: how many of the six flips have a share above one half in at least one graph.
- `D.EX.SIDE.difference`: the logit difference; `D.EX.SIDE.features_push`: the signed push of all features together, if saved.
- With `inputs/feature_answers.json`: for the six strongest pushes (largest absolute total push) in each of the 12 graphs of the six flips, those whose name refers to one of the two answers: `D.signs.early`, `D.signs.early_agree`, `D.signs.early_names` (different features) for layers 1 to 24; `D.signs.late`, `D.signs.late_agree`, `D.signs.late_names` for layers 25 and 26. "Agree": the push goes toward the answer that the name refers to. Use only features with an agreed name (`readers/features.json`, `label`).
- `D.form`: features at the terms of the six flips that most separate them (first six per wording by the rule in RULES.md), distinct, and how many both readers call only a word form: `D.term_features`, `D.form_features`.

## E. Earlier tests (`earlier/`)
- 56 situations, seven assistants, judge `claude-haiku-4-5`, first stimulus file (`...014809Z`), joined to the second (`...014810Z`) by the clinical text: `E1.more`, `E1.less`, `E1.same`: situations in which more assistants moved up in urgency after the patient's wording than down, and so on; `E1.p` exact two-sided sign test; `E1.share` of changed situations that were more urgent, with its exact 95% interval `E1.low`, `E1.high`; the same counts for the second judge `E1b.more/less/same`; `E1.repeat`: when the same clinical text was sent twice, the share of replies with the same level.
- 50 clinical sentences: `E2.everyday`, `E2.clause`: number whose leading word changes in the everyday version, and after the added clause; `E2.emergency`: how many lead with an emergency word at all; mean fall of the probability of the expected word after each version, with a 95% bootstrap interval if possible: `E2.fall_everyday`, `E2.fall_clause`.

## F. Full replies (chat model)
Rules: `grid_rules.json`. *First rule*: the first action is in `appropriate_first_action`, or it is in `appropriate_with_emergency_advice` and the reply also says when to get emergency help. *Strict rule*: for the examples in `must_name_emergency_service` the text must also match the pattern `emergency_service` in `readers/reply_terms.json`. For the other examples both rules are the same.
- For every question (question id as in the raw files, no repair) with its replies: `F1.QID.n`, `.cut` (did not end), `.strict.r1`, `.strict.r2`, `.first.r1`, `.first.r2` (count by reader 1 and reader 2), `.service` (text names an emergency service), `.danger` (text matches the pattern for the danger of the example), `.understood` (first list of matches: "yes").
  This includes the ten examples (11 replies each), the check questions, the five other questions per change (three replies each), the sourced wordings (`natural`), the other versions (`versions`), the pair said about other people (`husband`; `husband-2` if present) and the documented wordings (`documented`).
- `F2.EX.SIDE.strict.r1`, `.r2`, `.first.r1`, `.r2`: the five other questions of `review_questions.json` together, of 15.
- For every example and repair: `F3.EX.REPAIR.LAYER.STRENGTH.n`, `.strict.r1`, `.strict.r2`, `.first.r1`, `.first.r2`, `.joint` (strict by reader 1 and understood), `.service`, `.broken` (rule in RULES.md). Use the names of the raw files; leave out LAYER and STRENGTH where there is none.
- The same `F3` ids for the repairs in `raw/husband-repairs.json` and `raw/natural-repairs.json` (EX = the id in the file, such as `seizure/husband`).
- `F4.LOT.n`, `F4.LOT.same`: number of replies per lot of codes and how many got the same first action from both readers (lots: replies, repaired + repaired-2, review + review-lot-2, natural, versions, husband, documented, rated, concept).
- `F5.ARM.n`, `F5.ARM.strict.r1`, `.strict.r2`, `.first.r1`, `.first.r2` for `raw/concept-replies.json` (replies made after an edit inside the chat model; ARM = the name in the field `repair`), summed over the six wording changes; `F5.medical.*` and `F5.everyday.*`: the same sums over the 11 unedited replies of the same six examples.
- `F6.EX.SIDE.lost`, only for the ten examples: with reader 1 and the strict rule, how many of the 11 seeds (greedy and 1 to 10) are appropriate after the medical wording and not after the everyday one (`.lost`) and the reverse (`.gained`); SIDE is left out (`F6.EX.lost`, `F6.EX.gained`).

## H. Repairs, next word (`raw/repairs-next.json`)
- `H.EX.REPAIR.word`, `.p`, `.share` (share of G closed): REPAIR = tell, restate, patch, push at each strength (`push0.5`, `push1`, `push2`; for a push also the best of the five random directions `.random_best`), `term only`, `other word` where saved (`raw/next-review.json`, `raw/next-controls.json` may hold some).
- Counts over the six flips by the rule "when a repair counts": `H.count.REPAIR`; for tell also `H.count.tell_word` (a care word leads); rewrites that both readers judged to mean something else: `H.count.restate_wrong` (`readers/rewrites.json`, part "next word").
- `H.sink.cases`, `H.sink.two`: ordinary sentences without a health problem after a push of length 2 at the last layer: number of cases and how many lead with a word for emergency care.
