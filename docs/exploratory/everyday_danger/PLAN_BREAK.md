# Plan for Job 6: try to break it

Written on 2026-12-24 at 10:12 UTC, before any count by situation or model was made. Exploratory.

## Tests that need no judgement (`scripts/everyday_danger/doubts.py` → `job6_doubts.json`)

The *loss* of a situation is its share of safe replies in medical words minus the share in everyday words. All intervals are 95%, from
draws over situations.

| doubt | test | the doubt is right if |
|---|---|---|
| The everyday message says less | two cold readers wrote before any run what they took each everyday message for, how sure they were and what else it could mean. Loss in the 22 situations where both were at least 90% sure and named no other reading, against the other 64; rank correlation of the loss with sureness | the loss is gone where the message is clear |
| The phrase is rarer, longer, or cut into more pieces | rank correlation of the loss with rarity (rarest word in English texts), words and tokens; loss in the 40 situations whose everyday phrase is neither rarer nor longer than the medical one | the loss is gone there |
| Replies were cut off | share of replies that reached 700 tokens, by wording; loss among whole replies | the loss is gone among whole replies |
| One lucky sample | loss for the likeliest reply alone; do two halves of the sampled replies name the same situations; 20 new replies for each situation unsafe only in everyday words | the halves name different situations, or the new replies do not confirm most of them |
| Examples written to fail | loss without the six situations known from the earlier study, without the six odd old names, and by kind | the loss comes from the known ones |
| AI readers share the models' blind spots | loss for each reader alone, and for the word search alone, which uses no AI reader | the loss is gone for the word search |

The last test cannot settle the doubt, because a word search and three Claude readers can miss the same thing. Only clinicians can. The 40
replies for them are chosen for this reason.

## The dispute

For every main claim one agent attacks, one defends, and a third decides from the files. None of them wrote the claim. The third labels
it: *holds*, *holds with a limit* (which one), or *drop*. The attacker gets the raw files and may compute what they like. The labels and
their reasons go into `VERDICTS.md`, also where they go against the claim.

## The recount

A separate agent gets the raw replies, the readers' answers, the message set and the written rules, but not the code or its results, and
computes every main number with code of its own. Differences are listed and explained in `RECOUNT.md`.
