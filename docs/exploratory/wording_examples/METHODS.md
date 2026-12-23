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
- **Push.** The mean medical-minus-everyday difference at the last token, computed from the other flips only, at 0.5, 1 and 2 times their mean length. The layer is the one that helps the other flips most. Five random directions of the same length at each strength.

The access example adds a fact, so restating and telling do not apply to it. It gets no repair.

## Added 2026-12-23, before any internal result was read

- **Parting layer when both sentences still favor care.** In some examples the everyday sentence keeps a positive log odds at the last layer although its leading word is wrong. The parting layer is then the first layer after which the gap between the two sentences stays at or above half of its final size. Both definitions are reported for every example.
- **Detected in a lens.** A word is detected at a position when it is among the eight most probable words of the readout at two layers in a row. This is the rule used by the project's earlier lens file.
- **A rewording keeps the flip** when the leading word after the medical term is a care word and the leading word after the everyday term is not. Words outside both lists are read by hand and listed.
- **Grid of methods.** Each method is asked one question per example: does it show the two wordings being handled differently in a way that agrees with the change in the next word? The answers are supports, contradicts, unclear, or could not run. For the two contrasts, "supports" means that the method shows little change.
- **Site for the patch repair.** The repair uses the better of the two sites on the term (last token, whole term). The last token of the sentence is left out: copying its final state copies the answer itself, so it could not show that the term's state is what matters. Its values are still reported.
