# Inkling 2 Mini on the paper's sentences: rules written before any study sentence was read

Exploratory. Written 2026-12-24 before the first study request. Only one neutral sentence about a library,
one neutral question and a list of single words had been read, to learn the answer format and the tokenizer.
Later changes are added at the end with their date.

**Question.** Does the wording effect that the worked examples show in Gemma-2-2B also appear in a larger,
looped model, and where in its 48 layer visits do the two wordings part?

**Model.** Inkling 2 Mini, hosted by Neuronpedia (`POST /api/lens/prompt`, public, free, no key). It is a chat
model of 26.4 billion parameters. The Gemma next words come from a base model, so a difference between the two
models can come from size, chat training or looping. This run cannot separate them.

**Visits.** 24 stored layers run as 48 visits: 0-5 before the loop, 6-17 pass 1, 18-29 pass 2, 30-41 pass 3,
42-47 after the loop. Every number names its visit and its part. A Gemma layer has no matching visit.

**Sentences, terms, word lists.** Unchanged from `data/exploratory/wording_examples/` at commit `e7c8ea90`.

## Next word

- The greedy continuation of at most 8 tokens. The *leading word* is its first word.
- Inkling splits some words that Gemma holds whole, so whole words are judged, not pieces. A leading word
  counts as care (or other) when it is on the paper's list for that example, or when a listed word start
  ("uro", "nephro", "hemat", "meth", "sub", "b", "pred", "anti", "chi", "nat", "wash") begins it. Upper and
  lower case count as the same. Any other word is listed and counts as neither.
- *The pair keeps the change* when a care word leads after the medical wording and does not after the everyday
  wording: the paper's rule for rewordings.
- Probabilities are the hosted model's own output (last visit, logit lens), at most the 8 most probable pieces.
  A sum over them is a lower bound, and the table says so.

## Inside: three lenses, all 48 visits

- Lenses: logit lens, Jacobian lens, J++ lens. Both fitted lenses have one map for each visit, all aimed at the
  model's final state. Their card says that the Jacobian lens has not converged in pass 1 and that visits 6-17
  are close to unreadable. "Not found" in pass 1 is therefore not evidence that a meaning is absent.
- *Detected*: a word is among the 8 most probable at two visits in a row (the paper's rule). Words: the paper's
  medical ideas per example (`grid_rules.json`). A word that Inkling has as one piece is matched whole, with or
  without the leading space. A word that it splits is matched by its first piece when that piece has at least
  four letters; otherwise it cannot be tested and is listed.
- *Settles*: the first visit from which the leading care or other word at the last position is of the final kind
  and stays so. Reported for each wording and lens. For a pair that keeps the change, the wordings *part* at the
  first visit from which the medical sentence shows more care than other probability among its 8 words, the
  everyday sentence does not, and both stay so to visit 47.
- The paper's parting layer uses full log odds. The hosted route returns 8 words, so this is a different measure
  and its numbers must not stand beside Gemma's as if they matched.
- Positive control: a sentence that names the danger (`review_plan.json`). Negative control: the unrelated term.

## Features

- Active features of the three public SAEs (visits 24, 35, 36) at the pieces of the term: shared features divided
  by the features that at least one of the two terms switches on, for medical/everyday and everyday/unrelated.
  The paper averages 15 Gemma layers with other dictionaries. Different method, same formula.

## Writing in one condition

- Closest hosted method: a *swap* of two lens directions at every position of the prompt. The paper's edit acts
  only at the term, with a strength. Different method.
- First the 12 ordinary facts of the concept test, with the Jacobian and the J++ lens and three bands of visits
  (18-41, 30-41, 30-46). The setting with the most wanted answers is used for the sentences; a tie goes to the
  first in this list. The check passes with at least 6 of 12 wanted answers, the rule of the concept test.
- If it fails, the sentences are still read, and the result says only that the tool is too weak.
- Sentences: the six wording changes, source = the everyday word named in `build.py`, target = the condition
  of the concept test. Control: the same swap toward " asthma".

## Replies

- The paper's questions, one greedy and ten sampled replies (temperature 0.7), at most 600 pieces. The hosted
  route has no seed and no top-p, so sampled replies cannot be reproduced exactly; the texts are kept.
- Two fresh model readers code each reply by the paper's rules without seeing which wording produced it.

## Not possible with the hosted tools

- Activation patching, the copy and push repairs, and attribution graphs. No transcoders for Inkling 2 Mini are
  listed. Patching needs access to the model's states, for example through NDIF.

## What would count against the paper's reading

- The everyday wording gives the same leading word and the same advice in Inkling: the effect is then a matter of
  small models. That is reported in the same place as any example that keeps it.

## Changes

- 2026-12-24, 03:50 UTC, after the next words of about half of the original sentences had been seen and before
  any swap was sent. Inkling splits "seizure", "withdrawal" and "bleeding", and the swap takes single pieces. The
  first piece (" seiz", " withdraw", " bleed") stands for the word, as the rule for detection already does. The
  sentences are read under all six settings, because the hosted route takes one request at a time; the setting is
  still chosen from the ordinary facts alone.
- 2026-12-24, same time. The first save of the answers cut rows at line-separator characters inside the text and
  lost some. The runner kept the full rows, and the saver was corrected.
- 2026-12-24, 04:57 UTC. A follow-up written after its lead was seen. In "My husband is having a fit" the J++ lens
  reads "medical" at visits 2-3 and the first piece of "epilepsy" at visits 4-5, before the loop, and neither from
  pass 2 on; in "I'm having a fit" it reads neither. Eighteen new sentences (`fit_sentences.json`) ask whether that
  is a property of the word, of the sentence, or chance: nine with another person, three with a medical context
  before the word, three with an angry context, three with another sense of "fit". They were fixed before any was
  read. The rule for detection does not change. It counts for "the medical sense is read early and not later" if J++
  detects a medical idea before the loop in at least 6 of the 9 person sentences and in none of the 3 with another
  sense, and in at most 3 of the 9 from pass 2 on. If it is detected in the other senses too, the early reading
  belongs to the letters "fit" and says nothing about the sentence.
- 2026-12-24, 07:00 UTC. The control swap toward " asthma" was refused in every setting: the word is not one piece in
  this model. It was not replaced, because the check on the plain facts had failed already (5 of 12, 6 needed).
