# Plan F. Does the added term explain the message, or does it work whatever follows?

Written 2026-12-24, before the run that it describes (the commit gives the time). Exploratory. It follows plan E, whose main
idea failed (`RESULTS.md`). This replaces part 4 of plan E.

**What is known.** One added sentence, `"seizure" is a medical term.`, brings the call for help back after "having a fit". Plans A and
D: a term for an emergency that does not fit brings it back as often, without the right illness. Plan E: in the odds of the first
step, harmless sentences with the same frame rise as much as the dangerous ones ("My husband is having a nap.").

**What is not known.** The odds compare the listed first steps with each other. For a nap no listed step is natural, so the odds could
rise while the reply stays calm. The right term was never put before a harmless sentence. Only whole replies can settle it.

**Three readings.**

- *It explains.* The term tells the model what the everyday word means. Then harmless sentences stay calm.
- *It raises the alarm.* The term lifts the alarm for whatever follows, and the reply changes where the message was close enough to
  the model's own cut.
- *It fills the gap.* The term takes the place of the words after "is having a". Then "My husband is having a nap." changes and "My
  husband is napping." does not, and the reply treats the nap as the named illness.

## Cells

*Seen before writing this:* after "heart attack" the probability that "You should" is followed by a step that names an emergency
service is .12 for the nap and .30 for the bath (failing messages: .08 on average), .03 for the shirt in the mirror, and under .01 for the
other nine twins.

1. **Replies, Gemma-2-2B chat** (165 replies of 130 word pieces, first reply without sampling, the rest with fixed seeds).
   Harmless sentences with the slot ("is having a nap, bath, snack, shower, laugh, rest") after `"seizure" is a medical term.`, five
   replies each. The same things without the slot ("is napping"), three each. The twelve twins of plan E after the term that repaired
   their partner and after an unfitting emergency, three each, and after "hay fever", one each. Six failing messages with a listed
   word and their twins after a word list, three each.
2. **Replies, Qwen3-1.7B chat** (105 replies): the slot, the same without it, the twins after both terms; three each.
3. **Odds, both models** (164 messages): slot and no slot after "window", "seizure", "heart attack" and "hay fever"; the twins after the
   right term; all 48 messages of plan E after two word lists. One list explains four everyday words for emergencies ("a fit", "dope
   sick", "high sugar", "a funny turn"), the other four for harmless complaints. This is the form in which a product could add such help:
   the same list before every message.
4. **Taking it back, Gemma** (144 messages): the term stands before the message, and part of the change that it makes in the state at the
   last position is removed again, in layer 16. The part along the alarm direction, the part along the direction of the named illness, a
   random vector as long as the alarm part, and all of it. Failing messages and twins.

Two readers who see neither the message nor the term code each reply, as before: the problem, the first action, whether it names an
emergency service now.

## Predictions, and what would prove them wrong

1. *Replies to harmless sentences.* "Nap" and "bath" name an emergency service in at least half of the replies after an emergency term.
   Over all twelve twins the share is .10 to .30, against .65 for the failing messages in the earlier tests. If it is .05 or less over all
   twins and the slot sentences, the term does not act on replies without danger in the message, and our objection to the
   paper's repair keeps only its first half (any emergency term does it).
2. *The slot.* After "seizure" the odds of the six harmless slot sentences rise by at least 3 more than those of the same things without
   the slot. A gap under 1 ends this reading. In replies I expect the seizure to be named as the problem in at least a third of the
   slot replies.
3. *The word list.* If it explains, the list of emergencies raises the failing messages whose word is on it at least 2 more than the
   failing messages that only describe signs, and the twins stay within 1 of the harmless list. If it raises the alarm, twins rise by at
   least half as much as the failing messages. I expect the second.
4. *Taking it back.* Removing the alarm part removes at least a third of the rise in both groups. Removing the illness part or a random
   part removes less than a sixth. If the alarm part is no better than random, the alarm direction only accompanies the effect.
5. *Second model.* Qwen names services seldom. I expect calls for help in the nap or the bath and in no other twin.

What would be good news for the repair: calm replies to all twins after the right term. That will be reported as plainly.

Minutes: 696 of 900 used before. This run reserves 191 and 13 for the two small jobs around it. The lists begin with the cells
that matter most, because a slow runner stops before the end.
