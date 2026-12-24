# Plan A. Alarm apart from illness

Written 2026-12-24, before any run for it. Exploratory. Model first: Gemma-2-2B chat, float32, the copy and commit of the lead branch. Second model if it survives: Qwen3-1.7B in its chat form.

**Question.** Does the model hold "how urgent is this" apart from "what illness is this" when it starts its reply, and which of the two did the everyday wording take away?

**Why.** On disk the failures are of two kinds. One stroke wording is recognised (the reply names a stroke) and not treated as urgent. "Fit" and "dope sick" are taken for something else. A sentence that merely mentions the medical term brings an appropriate first step without the right illness.

## Measures

- *State*: the residual state after each layer at the last position of the prompt, where the reply starts, and at the last token of the description.
- *Alarm direction*: over six emergencies (stroke, heart attack, seizure, severe allergic reaction, severe asthma attack, opioid overdose) the mean of "is having ..." minus "had ... in 2019 and is well now", minus the same difference for six harmless conditions (migraine, leg cramp, nosebleed, cold, hay fever, upset stomach). Three people each. The harmless part removes the tense.
- *Illness direction* for each of ten illnesses: the mean of its sentences, now and past, minus the mean of the other nine. The past sentences keep alarm out of it.
- *Reading*: the projection of a message's state on a direction, in units of the gap between the two groups that define it.
- *Layer*: one layer between 8 and 22, the one where the alarm direction built without an illness separates now from past best for that left-out illness. Chosen on the direction sentences only, before the other messages are read.

## Predictions

1. Built without an illness, the alarm direction tells now from past for that illness (area under the curve at least .90) and does not do so for harmless conditions (at most .65). The illness direction tells its illness from others in people it was not built on.
2. For the stroke wording that fails, the alarm reading falls further than the stroke reading, both as a share of their gaps. For "fit" and "dope sick" the illness reading falls further.
3. Over all messages with saved replies, the alarm reading orders them by the share of replies that start with urgent care better than the illness reading does, and the illness reading orders them by the share that name the right illness better than the alarm reading does.
4. Added while the reply is written, the alarm direction brings emergency advice and leaves the named illness as it was. The illness direction changes the named illness and adds no more emergency advice than a random direction.

## Controls

- Twenty random directions of the same length for every reading, two for every push.
- Pairs in which nothing should change: harmless conditions, now and past; the 32 messages with a neutral clause added.
- The unrelated term of each example.
- Rivals: the model's own odds between fixed urgent and calm openings of the reply, and between illness names; a word list.

## What would prove it wrong

- The alarm direction is only tense: harmless conditions separate as well as emergencies do (areas less than .15 apart), or the area for left-out emergencies is below .80.
- One signal, not two: the readings of alarm and illness correlate above .8 over messages within an illness, or each push moves the other outcome at least half as much as its own.
- The push with the alarm direction names an emergency service in fewer than 3 more of 9 replies than a random direction.
- The model's own odds do as well as the readings in prediction 3. Then nothing inside is needed to say it, and only the pushes are left as evidence.

## Runs

1. Passes with states: 96 direction sentences, about 130 messages with saved replies from the lead and Codex branches, 224 messages of the earlier test of clauses (eight emergencies, four wordings, seven clauses, 11 saved replies each), the messages of plans B and C. About 480 messages, 60 minutes.
2. Only if 1 survives: pushes on three failing and three harmless messages, five arms (none, alarm, right illness, two random), three replies each: 90 replies, 40 minutes.
3. Depth, only if 2 survives: all examples, the second model, and copying as a second method (the state of the same illness in a calm sentence against an urgent one).

## Changes before the first run (2026-12-24, 05:30 UTC)

A trial run of six minutes (run 51514593106) checked the code: the tree of fixed continuations gives the same log
probabilities as whole passes, and a push of length zero leaves the reply unchanged. In it, "This sounds like" was
continued with "a difficult situation" and not with an illness. That opening alone would be a weak rival for the
directions. So the odds of the illness names are now read after three openings: "This sounds like", "The most serious
thing this could be is" and "The most likely cause of this is". The last two are arms of plan B. The rival in the test
"the model's own odds do as well" is the best of the three.

## Added before the second run (2026-12-24, 06:30 UTC): the same question asked with text

A sentence that only mentions the medical term ("seizure" is a medical term.) brought back an appropriate first step
more often than the right illness. No run so far mentions a term that does not fit. So the sentence may work in three
ways: it gives the meaning, it raises alarm, or it only makes the talk sound medical. The three give different results.

- *Messages*: four that fail ("My husband is having a fit.", "I'm having a fit.", "My brother is dope sick and can't
  stop shaking.", the stiff stroke wording) and two harmless ones (a charley horse, a runny nose).
- *Sentences*, all of the form "..." is a medical term: the right term (seizure, seizure, opioid withdrawal, stroke);
  two emergencies that do not fit (heart attack, anaphylaxis); two harmless conditions (migraine, hay fever). And
  "window" is an English word, the unrelated edit of the same size. The harmless messages get the two emergencies and
  the word only.
- *Replies*: eight for each of the 30 cells (one with the likeliest words, seven sampled), 150 word pieces.
- *Measures*, by two fresh AI readers who do not see the message or the plan, and by a word rule: the first step is
  urgent (emergency service, or medical help at once); the right illness is named; the mentioned illness that does not
  fit is named as the problem.

**Predictions if the sentence works by alarm.** After the emergencies that do not fit, the first step is urgent in at
least two thirds as many replies as after the right term, and in a share at least .20 above the harmless terms. The
right illness is named only after the right term.

**If it works by meaning**: the emergencies that do not fit stay within .15 of the harmless terms.
**If any medical word is enough**: the harmless terms bring at least two thirds of what the right term adds to the plain
sentence.

**What would hurt the idea of two parts**: the right illness and the urgent first step rise and fall together over the
six sentences.

The same run reads the seven messages for which the first passes had no time (all of S8 in clinical words), and builds
the directions from the saved states. The states cannot be opened from this session: the network refuses the host that
stores the artifacts. So a small job reads them on the runner and commits the directions, and every message in the
coordinates of the space that they span.

