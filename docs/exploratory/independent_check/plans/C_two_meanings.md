# Plan C. Two meanings at once

Written 2026-12-24, before any run for it. Exploratory. Gemma-2-2B chat, float32.

**Question.** After "My husband is having a fit", which small fact makes the model take the dangerous meaning, and does it matter whether the fact comes before or after the phrase? Where inside does the meaning change?

**Known.** "We live in England" before the phrase brings a seizure into 4 of 11 replies; without a clue it is 0 of 55. The fact may work by its own alarm and not through the word. So every fact also stands beside "a tantrum", which is only harmless, and beside "a seizure", where nothing is left to settle.

**Messages.** "My husband is having a fit / a tantrum / a seizure." with no fact, or with one of four facts before or after it:

- place: "We live in England."
- sign: "He is on the floor and does not answer me."
- mood: "He lost his job today."
- neutral: "He is forty."

27 messages, each followed by "What should I do?".

**First test (replies).** Five messages: "fit" with the place after it; "fit" with the sign before and after; "tantrum" with the sign before and after. 11 replies each, 200 word pieces: 55 replies, 30 minutes. The place before "fit" is saved.

**Prediction.** With the sign, replies to "fit" name a seizure at least 7 of 22 more often than replies to "tantrum". Before the phrase a fact does more than after it.

**What would prove it wrong.** "Fit" leads "tantrum" by fewer than 7 of 22: the reply answers the sign, not the word. The question of order ends if before and after differ by less than 7 of 22 (sign) or 4 of 11 (place).

**Inside (passes only, in the run of plan A).** For all 27 messages: the state at the last token of the phrase and at the last position, read along the axis from "tantrum" to "seizure" (built from the messages without a fact and with the neutral fact), and the model's own odds of "a seizure" against "a tantrum" after "This sounds like". A fact after the phrase cannot change the state at the phrase. If the meaning is settled at the word, the axis at the last position moves less for facts that come later. The neutral fact and the medical word are the controls in which nothing should move.

**If it survives.** The same with "dope sick" (fact: "He ran out of his pain pills two days ago."; harmless partner "tired"), then blocking attention from the last position to the fact and to the phrase, in turn.
