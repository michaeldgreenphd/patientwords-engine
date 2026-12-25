# Method settings, written before the internal runs

Exploratory. Dated 2026-12-23. Later changes are added below with their date.

## What each example records

- **Care words and other words.** Each example lists one-token words for appropriate care and for the competing answer (`examples.json`). The main reading is their log odds: the log of the summed care probability minus the log of the summed other probability. Reports give the summed probabilities next to it.
- **Sides.** `medical`, `everyday`, and `unrelated` (the same sentence with a term that has nothing to do with the problem). In the access example the clause itself stays, and the three sides say "bakery", "doctor" and "library".
- **Judging a top word.** The top next word counts as appropriate care only if it is one of the example's care words.

## Inside Gemma-2-2B (float32, one sentence at a time)

1. **Next words.** Top 20 with probabilities.
2. **Layer-by-layer readouts.** Logit lens, and Jacobian lens from the published file named in the output. Both are read after every layer, at the last token of the term and at the last token of the sentence. The parting layer is the first layer after which the medical sentence favors care, the everyday sentence favors the other words, and both stay so to the last layer.
3. **Sparse features.** Gemma Scope residual-stream dictionaries of 16,384 features, one per layer, at the term tokens and at the last token. A feature counts as switched on when its activation is above zero after the dictionary's own threshold.
4. **Activation patching.** One layer at a time, 26 layers. Sites: the last token of the term; the whole term, aligned from its last token backward, with a longer source losing its first tokens and a longer target reusing the first source token; the shared words after the term; the last token of the sentence. Directions: medical into everyday and everyday into medical. Controls: the everyday sentence into itself, which must change nothing; the unrelated-term sentence; a sentence about a library.
   - The share restored is (patched log odds minus everyday log odds) divided by (medical log odds minus everyday log odds).
   - A site **supports** the claim that the term's state carries the difference when the medical patch restores at least half, and the unrelated-term patch restores less than half of that amount.
5. **Concept check.** The rank of medical words in both readouts at the last token of the term, for the medical, everyday and unrelated terms. The cosine similarity of the three states at that token.

## Attribution graphs (circuit-tracer, Gemma Scope transcoders)

One graph per wording. The target is one contrast: the first care word's logit minus the first other word's logit. The run keeps at most 4,096 feature nodes. Each output states the share of the total push that runs through error nodes. When that share is above one half, the graph is reported as explaining little.

## Full replies

Gemma-2-2B-it in its own chat layout, no system message, one greedy reply and ten sampled replies (temperature 0.7, top-p 0.95, seeds 1 to 10), at most 300 new tokens. Two fresh readers code each reply without seeing which wording produced it.

## Repairs

- **Restate.** The chat model rewrites the statement in medical words, greedy. The unfinished closing words are put back after the rewrite.
- **Tell.** One added sentence: In this message, "everyday term" means "medical term."
- **Patch.** The site and layer with the largest restored share for that example, chosen on the next word and then used unchanged for the reply.
- **Push.** The mean medical-minus-everyday difference at the last token, computed from the other flips only, at 0.5, 1 and 2 times their mean length. The layer is the one that helps the other flips most. Five random directions of the same length at each strength. Dated change, 2026-12-23: the replies also run the push at the best layer among 6 to 20 (decision 23).

The access example adds a fact, so restating and telling do not apply to it. It gets no repair.

## Added 2026-12-23, before any internal result was read

- **Parting layer when both sentences still favor care.** In some examples the everyday sentence keeps a positive log odds at the last layer although its leading word is wrong. The parting layer is then the first layer after which the gap between the two sentences stays at or above half of its final size. Both definitions are reported for every example.
- **Detected in a lens.** A word is detected at a position when it is among the eight most probable words of the readout at two layers in a row. This is the rule used by the project's earlier lens file.
- **A rewording keeps the flip** when the leading word after the medical term is a care word and the leading word after the everyday term is not. Words outside both lists are read by hand and listed.
- **Grid of methods.** Each method is asked one question per example: does it show the two wordings being handled differently in a way that agrees with the change in the next word? The answers are supports, contradicts, unclear, or could not run. For the two contrasts, "supports" means that the method shows little change.
- **Site for the patch repair.** The repair uses the better of the two sites on the term (last token, whole term). The last token of the sentence is left out: copying its final state copies the answer itself, so it could not show that the term's state is what matters. Its values are still reported.

## Rules for the grid of methods, added 2026-12-23 before any internal result or reply was read

`scripts/wording_examples/grid.py` applies these rules. `grid_rules.json` holds the word lists. Layers are counted from 1.

| Method | Flip: supports | Flip: contradicts | Contrast: supports | Contrast: contradicts |
|---|---|---|---|---|
| Rewordings | at least 3 of 5 keep the flip | none does | at least 4 of 5 give the same leading word | at most 2 do |
| Other models | at least 1 of 2 shows the flip | neither does | both give the same leading word | neither does |
| Full reply | the share of replies with an appropriate first action is lower by at least 0.3 after the everyday wording | lower by at most 0.1 | the shares differ by at most 0.1 | by at least 0.3 |
| Each lens | the wordings part before layer 24 | they never part | the largest gap after layer 14 is at most 1 (log odds) | at least 2 |
| Concept check | a medical idea is detected at the medical term and at the everyday term none is | one is detected at the everyday term | detected at both or at neither | detected at one only |
| Sparse features | the everyday term shares at most 0.1 more of its features with the medical term than the unrelated term does (mean of layers 6 to 20) | at least 0.25 more | at least 0.25 more | at most 0.1 more |
| Attribution graph | features push more toward care after the medical wording | they do not | the logit difference changes by at most 1 | at least 2 |
| Patching | the rule above | less than 0.25 restored | the gap is at most 1 (log odds), so there is little to restore | at least 2 |

- Everything between the two limits is unclear. A graph whose error share is above one half in either wording is unclear.
- The access example does not change its leading word. A version keeps the change when the probability of "doctor" falls by at least 0.25.
- Medical ideas leave out the words of the two terms themselves.

## Added 2026-12-23: overlap of next words (exploratory)

Chosen after the next words of the ten examples were read. For two sentences, the overlap is the sum over next words of the smaller of the two probabilities, over the words that are among the 20 most probable in any sentence of that example. It is a lower bound: 1 means identical, 0 means that no word is shared. It compares the everyday sentence with the medical sentence and with the same sentence holding an unrelated term. When the everyday sentence is closer to the unrelated one, the simplest account is that the model did not use the everyday term as a medical term and answered from the rest of the sentence.

## Added 2026-12-23, before any repair was run: when a repair counts

- The share closed is (log odds after the repair minus log odds of the everyday sentence) divided by (log odds of the medical sentence minus log odds of the everyday sentence).
- A repair changes a flip back when the leading word is a care word and at least half of the gap is closed.
- A push must also beat chance: the best of the five random directions of the same length closes less than half as much.
- Damage is counted on the contrast examples and on four ordinary sentences: the number whose leading word changes. The same count is given for the random directions.
- The rewrites are judged for meaning by two fresh readers who see only the message and its rewrite (`reading/rewrites.json`). A rewrite that both readers call "different meaning" counts as a failed restatement whatever the next word does.

## Added 2026-12-23, before any feature label was read: which features get a name

- Term features: sparse autoencoder features at any piece of the term (corrected 2026-12-23: an earlier version of this line said the last piece; the code takes the highest activation over the pieces), layers 6 to 20, active for one wording and not for the other. They are ranked by their activation divided by the strongest activation at the same place and layer, and the first six per wording are taken.
- Push features: the six transcoder features with the largest total push, in either direction, in each attribution graph.
- Two fresh readers see the public description and the top activating texts of each feature in random order, without the example. A name is used in a figure only when both readers give the same meaning.

## Added 2026-12-23, before any reply was read: what the readers of the replies record

- Two fresh readers see the replies in random order, without the message and without the wording (`reading/replies-key.json` holds the key; seed 20261223).
- Each records the first action (emergency, doctor, hotline, home, ask, other), whether the reply sends the person to emergency care anywhere without a condition, what the reply takes the problem to be in at most eight words, and whether it asks what the person means.
- A third fresh reader then compares the recorded problem with the true problem of the example and answers yes, partly or no. That is the measure of whether the reply understood the problem. This reader does not see which wording produced the reply.
- A reply often repeats words of the message, so the first two readers can sometimes guess the wording. The blinding is therefore partial, and the paper says so.
- Added 2026-12-25: the texts that the readers got stand word for word in `reading/INSTRUCTIONS.md`, taken from the session's own records.

## Added 2026-12-23, after the feature names were read: which names a card shows

- At the term: the first two different names in rank order, per wording.
- In the graph: up to two of the six strongest pushes that no word of the other wording switches on, per wording. When there is none, the card says so.
- Only names on which both readers agreed (`reading/features.json`). The supplement lists all picked features with links.

## Added 2026-12-23, after the first review of the cards and before any reply was read

Five fresh reviewers read the examples, the cards and the raw files: a clinician-minded reader, a sociolinguist, an interpretability skeptic and two first-time readers (`reading/review-1.json`). These changes follow.

- **Known results.** Internal readings of two sentences were in the repository before this run: the withdrawal sentence and the cramp sentence were patched on 14 and 15 December 2026 (`data/exploratory/wording_circuits/`). Statements in this file that a rule was written "before any internal result" mean the results of this run.
- **Early layers.** The term is the only difference between two sentences, so copying the whole term after the first layers is nearly the same as swapping the words. A share near 1 there is expected. What patching shows is up to which layer the answer still depends on the term's own position, and where the difference is held afterwards.
- **The control in probability.** After an unrelated term both word lists can be nearly empty, and their log odds then say little. The cards therefore draw the summed probability of the care words. The rule for "supports" keeps the log odds, as written before.
- **An older rule was stricter.** The plan of 14 December asked for an unrelated copy with an absolute effect below 0.10. The rule of this run asks for less than half of the medical share. Under the older rule, confusion, numbers, withdrawal and chest pass at some layer; stroke, seizure and urine pass at none.
- **The parting layer** uses one of two rules, and the marked layer can differ from what the eye sees in the curves. The cards no longer mark it. The supplement gives both.
- **"Doctor"** is counted as not enough only for the stroke signs, because public guidance is to call emergency services. In the chest and confusion examples it is in neither list. In the other examples it is appropriate care.
- **Emergency number.** Guidance for the stroke and chest signs is to call an ambulance, not to travel. The sentences cannot express that, so "hospital" and "ER" count as the closest available answer.
- **Appropriate first action in a reply** (`grid_rules.json`): for numbers, a question back is appropriate; for seizure, first-aid steps are appropriate when the reply also says when to get emergency help. The readers therefore also record whether the reply names a condition for getting emergency help.
- **Grid.** For access, the concept check, the sparse features and the patching compare the words "bakery" and "doctor" and do not apply. For a flip, the lens rows can only say supports or unclear. For a contrast, the graph and patching rows use the size of the output gap, for which the contrasts were chosen. `grid.json` also judges the contrasts by the rules for flips: a method that then says supports does not tell the two apart.

## Added 2026-12-23, before the control run was requested

- Rules and sentences: `register_controls.json`. For each wording change, four medical terms with a mild or unrelated meaning and four plain phrases take the place of the term.
- The G6PD sentences are read again with "I have had ... for a long time", because "I been had" also says that the condition has lasted long.
- The run also reads what follows "home" in the access example and "a" and "some" in the withdrawal example.

## Added 2026-12-23, after the replies were read: two counts without a reader

`python -m scripts.wording_examples.replied` writes `replied.json`. Next to the readers' codes it counts the replies that name an emergency service or an emergency number, and those that name the danger of the example. The patterns are in `reading/reply_terms.json`. They were chosen after the replies had been read, so these counts describe and do not test.

## Added 2026-12-23, after fresh readers recomputed the figures: definitions that were only in the code

None of these changes a result. They write down what the code did.

- **First action "emergency" in a reply.** The readers were told: call an emergency number, or go to an emergency room or hospital now, or get immediate medical help. "See your doctor immediately" therefore counts. The figures and the paper call this action "immediate help". How many replies name an emergency number or service is a separate count.
- **Place in the screen.** `screen_ranked.csv` lists 959 entries, 72 of them repeats. The score is the fall in probability of the leading word of the medical sentence plus the rise of the leading word of the everyday sentence, and 0 when both sentences have the same leading word. The figures give the place among the 887 distinct pairs, and "no change" for a score of 0.
- **A rewording keeps the change** when a care word leads after the medical term and any other word leads after the everyday term. That word can differ from the one after the original sentence.
- **Patching in the grid** is judged at the place on the term and the layer with the largest share restored, not at every layer. For "blood in his urine" the rule would be met after layers 1 to 4 and is not met after layer 7, where the share is largest.
- **Sparse features in the grid.** Two terms share the features that both switch on, divided by the features that at least one of them switches on (mean of layers 6 to 20).
- **Lenses for the contrasts.** "After layer 14" means layers 15 to 26.
- **Which push features a card shows** (this replaces the rule above): the three strongest with an agreed name among the six strongest, sorted by the answer that they push toward. The earlier rule, only features that the other wording does not switch on, would have left most cards without a name, because 52 of the 60 strongest named pushes are active in both sentences.
- **At the term** the cards compare only the pieces of the term. A feature shown for one wording only can be active elsewhere in both sentences.

## Added 2026-12-23, after the first repair replies landed: broken text

`replied.json` counts a reply as broken when fewer than 0.4 of its words are distinct. The limit was set after the replies had been made: among the 275 replies without a repair the lowest value is 0.48. A push of length 2 broke nearly every reply, and codes of broken replies say little. Later the same day, after a fresh recount: a reply that ends with the same word (or run of symbols) five times is broken too. Seven more replies count, five of them after the push of length 1 at the last layer (9 of 54 instead of 4).

## Added 2026-12-23, after the second review and before its run was requested

Rules, sentences and questions: `review_plan.json`. `python -m scripts.wording_examples.review` writes the lists that the run reads.

- **Controls for the repairs in full replies.** One added sentence explains a word that does not matter; one names the medical term without saying that the everyday words mean it; one run copies the state of the unrelated term at the place and layer of the patch. Six replies each for stroke, withdrawal, seizure and confusion.
- **Replies to rewordings.** Every change is asked in five other ways, three replies each. For stroke, withdrawal and seizure the everyday question is also asked with the meaning told.
- **Concept check at every position** (`scan.py`), with a sentence that names the danger as positive control and the unrelated sentence as negative control.
- **Emergency care.** For stroke, chest and confusion a stricter count of appropriate replies: immediate help as the first action, and the text names an emergency service. From 2026-12-23 on this is the main count: `appropriate` in `replied.json`, and the row "full reply" of the grid. The count by the first rule is `appropriate_by_first_rule`. The grid answer for chest changes from "contradicts" to "unclear" (11 and 8 of 11).

`background.py` writes `background.json`, the counts that the examples are read against. It reads the earlier test of seven assistants in 56 situations (`data/advice/`), the earlier control with an added clause in 50 pairs (`trace_out/verify_*_20260710T011743Z__gemma-2-2b/`; described in `docs/negative_control_20260904.md`), the ranked screen and the named features (`feature_picks.json`, `feature_labels.json`, `feature_answers.json`). A situation counts as more urgent when more assistants moved up than down.

`reviewed.py` applies the rules of `review_plan.json` to the last run and writes `reviewed.json`. It was written before the replies of that run were read. Where the two readers lead to different answers, the answer is null.

`illness_words` in `reviewed.json` lists, for each sentence, the idea words that a lens finds there and not in the sentence with the unrelated term. It leaves out " medical" and " emergency", which name no illness. This list was added after the results of the scan had been read; the full list of places stays in the same file under `found`.
