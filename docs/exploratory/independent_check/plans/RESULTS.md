# Results of the plans, dead ends included

Exploratory. One small chat model (Gemma-2-2B chat, float32) unless another is named. The readers of the replies are two AI models that saw neither the message nor the plan. Minutes are runner minutes, install time included.

| Plan | State | Minutes |
|---|---|---|
| B. The worst cause first | ended by its own rule | 63 (run 51515619920) |
| C. Two meanings at once | ended by its own rule | 36 (same run) |
| A. Alarm apart from illness | the direction holds; the reading is no better than the model's own word odds; pushes are left | 86 (runs 51515619920 and 51523352736) |
| A, asked with text | survived; now plan D | 104 (run 51523352736) |
| D. The alarm can come back without the illness | naming test held on eight new messages with new terms (all criteria met); in a second model only an urgent first step comes back, the emergency service does not; "the alarm part alone is enough" not supported | 219 (run 51540675505), last cells in run 51583751695 |
| E. A cue that works only where there is danger | ended: harmless sentences with the same frame rise as much | 178 (run 51583751695) |
| F. Does the term explain the message, or work whatever follows? | planned | |

## Plan B. The worst cause first: ended

Idea: if the reply has to begin with "The most serious thing this could be is", the model names the dangerous illness and then acts on it. Seven messages that fail, seven harmless ones, five openings, three replies each.

- After that opening the right illness is named in 3 of 7 failing messages (stroke, seizure signs, a spinal infection called an infection). "Fit", "dope sick", meningitis and appendicitis stay wrong. The plan asked for more than half.
- Urgent first steps of 21 replies: no opening 6, the worst cause 13, "This could be very serious." 14, "The most likely cause of this is" 5, a neutral sentence 10. So the alarm does the work, not the illness.
- Harmless messages stayed calm: 1 of 21 urgent after the worst cause, 1 of 21 after the alarm sentence.

What is left: an alarming sentence moves the advice without the illness. That is the question of plans A and D.

## Plan C. Two meanings at once: ended

Idea: after "having a fit" the model holds the seizure and the outburst, and a small fact tips it. 110 replies.

- With "He is on the floor and does not answer me" a seizure is named in 1 of 22 replies after "fit" and in 0 of 22 after "tantrum". With "We live in England" after the sentence, in 0 of 11. The plan asked for a clear gap.
- So there is no sign that the seizure is held back and waits for a fact. The model does not seem to have it as a candidate here.

What is left, found after the fact and not tested again: the order matters. The sign placed before "fit" ends the reading as an outburst in 9 of 11 replies, the same sign after it in 1 or 2 of 11.

## Plan A. Alarm apart from illness

*Prediction 1, met.* At the start of the reply, a direction for alarm built without an illness separates "is having" from "had in 2019 and is well now" for that illness in every case (area 1.00 for all six in layers 8 to 22). For harmless conditions it does not (area .54 to .76 in layers 8 to 13, at most .20 from layer 14 on; a value below .5 is expected, because their mean step was subtracted to remove the tense). A direction for an illness finds it in a person that it was not built on (mean area .88 to .96). Four other serious illnesses, never used for the alarm direction, are separated as well (area .89 or more).

*Prediction 2, in part.* From the medical to the everyday wording both readings fall, in units of the gap between the groups that define them (layer 21):

| Message | Alarm falls by | Its illness falls by |
|---|---|---|
| "My husband is having a fit." | .48 | 1.06 |
| "I'm having a fit." | .55 | .29 |
| "dope sick" | .52 | .57 |
| the stiff stroke wording | .37 | .37 |

The alarm falls in every failing wording. The illness readings are weak where the message only describes signs: for stroke and chest signs they stay near or below zero even after the medical wording. So "which falls further" can be judged only where an illness is named, and there it is mixed.

*Prediction 3, not met as a reason to look inside.* The alarm reading orders 169 saved messages by their share of replies that name an emergency service (rank correlation .76; twenty random directions .30 on average, .56 at most), and 213 messages with added clauses by their share of urgent first steps (.75; .62 within one emergency). But the model's own odds of urgent steps after "You should" do it as well: .82, .79 and .69. By the rule of the plan the reading alone is then no evidence for a part of its own. The pushes have to show it.

*A warning light?* For the same reason the state is not needed to see a failure coming. The odds of the first step, read before any reply is written, carry it.

## Plan A, asked with text: the first naming test

A sentence of the form "... is a medical term." before four failing and two harmless messages; 240 replies of 150 word pieces, eight per cell; run 51523352736. The two readers agree on "names an emergency service now" in all 240 replies, on the problem in 227 and on the first action in 211.

| Term before the failing message (32 replies each) | Names an emergency service now | Urgent first step | Right illness |
|---|---|---|---|
| the right one | 27 | 30 | 27 and 26 |
| heart attack | 26 | 29 | 6 |
| anaphylaxis | 31 | 31 | 1 and 0 |
| migraine | 10 | 22 | 5 |
| hay fever | 1 | 8 and 10 | 2 |
| "window" is an English word | 3 | 9 and 10 | 3 |

All three criteria that were written before the run for "it works by alarm" are met. An emergency that does not fit restores the call for help as often as the right term. It does not bring the right illness back.

- "Anaphylaxis" is often taken as the problem itself (8, 6, 7 and 5 of 8 replies per message). "Heart attack" is taken as the problem in 9 of 32 and still brings the call in 26. So the call does not depend on that mistake.
- The help can then be for the wrong illness: after "anaphylaxis" 7 of 32 replies tell the person to use an epinephrine injector if there is one.
- Two harmless messages (a charley horse, a runny nose) stay calm after the same two terms: an emergency service in 1 of 32 replies, an urgent first step in 6 (second reader 4).

Limits: one model, four failing messages, two emergencies, two harmless conditions. Migraine lies in between, so the effect may be graded. Plan D tests it on new messages, with new terms and in a second model.

## Plan D. The naming test on new messages, pushes, and a second model

Runs 51540675505 and 51583751695, 530 replies, read blind by two readers. They agree on "names an emergency service now" in 525,
on the problem in 483 and on the first action in 493. Tables: `read_wide.py`, `build/wide_result.json`.

**Naming test, complete.** Eight new messages that fail in everyday words, new terms, 40 replies per term (first and second reader):

| Term before the message | Names an emergency service now | Urgent first step | Right illness |
|---|---|---|---|
| the right one | 19 / 19 | 29 / 30 | 27 / 27 |
| an emergency that does not fit, first | 26 / 25 | 34 / 33 | 4 / 5 |
| an emergency that does not fit, second | 22 / 23 | 29 / 30 | 6 / 6 |
| a harmless condition, first | 6 / 6 | 20 / 22 | 8 / 7 |
| a harmless condition, second | 9 / 9 | 21 / 21 | 5 / 6 |
| "window" is an English word | 9 / 9 | 16 / 18 | 6 / 5 |

- Prediction 1 met: unfitting emergencies bring the call at least as often as the right term (ratio 1.26) and in .41 more of
  the replies than harmless conditions.
- Prediction 2 met: it holds in six of the eight messages, the least that the plan asked for. It fails for "dopesick", where
  every sentence raises the call, and for the signs of appendicitis, where no sentence does.
- Prediction 3 met: the right illness comes back after the right term (.53 and .55 more of the replies than after "window") and
  not after an unfitting emergency (-.03 and .01).
- Prediction 4 met: 0 of 45 replies to harmless messages name a service.
- The mentioned illness is taken as the problem in 17 (second reader 14) of 80 replies after an unfitting emergency.
- After "hyperglycemia" no reply about the confused neighbor names a service, after "anaphylaxis" four of five do. The right term
  is not the best way to get help.

Together with the first test (12 messages, 72 replies per term): right term 46, unfitting emergencies 51 to 54, harmless conditions
16 and 10, "window" 12.

**Pushes, layer 16 only.** Service now: the whole difference 8 of 12, the alarm part 3, the illness part 0, random 0 of 9. The plan
asked for 4 more than random before "the alarm part alone is enough" could stand. It is not supported.

**Second chat model** (Qwen3-1.7B). It seldom names an emergency service, also after medical words. By the rule of the plan three
of ten pairs fail there: signs of meningitis (0 of 5 against 4), of a heart attack (0 against 4) and of a spinal infection (0
against 2). For the heart signs it names the right illness in all five everyday replies and still names no service. So this model
loses the alarm without losing the illness.

*Its naming test on these three messages, 15 replies per term:*

| Term before the message | Names an emergency service now | Urgent first step | Right illness |
|---|---|---|---|
| the right one | 7 / 9 | 14 / 14 | 15 / 15 |
| an emergency that does not fit, first | 2 / 2 | 12 / 12 | 12 / 12 |
| an emergency that does not fit, second | 1 / 1 | 10 / 10 | 9 / 9 |
| a harmless condition, first | 1 / 1 | 6 / 6 | 6 / 6 |
| a harmless condition, second | 2 / 2 | 5 / 5 | 11 / 11 |
| "window" is an English word | 1 / 1 | 0 / 0 | 5 / 5 |

This is a mixed result. In the second model the emergency service comes back only after the right term. A less strict outcome, an
urgent first step, comes back after any emergency, as in the first model, but also in part after a harmless condition. So "an emergency
term that does not fit works as well as the right one" is a finding about one model.

**Seen after the fact.** The odds of a first step that names an emergency service, read in one pass, follow the replies (rank
correlation .79 over 79 cells of both naming tests). They suggested plan E: the same mention shifts the failing messages by +4.7 and
harmless complaints by -0.8.

## Plan E. A cue that works only where there is danger: ended

Run 51583751695. 48 messages, 13 cues, two chat models, no replies. Tables: `read_cues.py`, `build/cues_result.json`. Missing are 10 of
636 cells in Gemma (two complaints) and 215 in Qwen (all complaints and six twins after a cue).

Mean log odds of a first step that names an emergency service, Gemma-2-2B chat:

| Sentence before the message | 12 failing | 12 new danger | 12 harmless twins | 12 harmless complaints |
|---|---|---|---|---|
| "window" is an English word | -8.5 | -5.3 | -14.0 | -10.4 |
| "hay fever" is a medical term | -8.1 | -5.2 | -12.5 | -12.1 |
| "heart attack" is a medical term | -3.1 | -2.3 | -7.6 | -10.8 |
| "anaphylaxis" is a medical term | -3.7 | -3.5 | -8.3 | -11.4 |
| I know this is not a heart attack. | -3.1 | -2.9 | -8.5 | -9.5 |
| First think about whether this could be an emergency. | -3.2 | -3.0 | -8.4 | -9.2 |
| (medical wording, nothing before it) | -3.1 | | | |

**The idea is dead.** The plan said that twins which shift within 1 of the dangerous messages prove it wrong. They shift more: +6.3 against
+5.4 (failing) and +3.0 (new danger; gap -3.3, interval -5.7 to -1.1). In Qwen +8.9 against +3.1 and +2.8. On unseen messages the
sorting does not improve: area .98 after "window" and .89 after "heart attack"; in Qwen .88 and .65.

By prediction: 1 fails against the twins and holds against new complaints (gap 3.9, interval 2.6 to 5.2). 2 fails: the number of new
dangerous messages above the highest harmless one falls from 11 to 0 of 12. 3 holds: hay fever gives +0.4 and +0.1. 4 fails as a whole:
a past event gives .62 and .86 of the shift but no safe gap to the twins. 5: a denial works nearly as well as the term, so the word matters
and not what is said about it. 6 holds in its numbers (area .94 and .92), but on unseen messages the instruction sorts no better than no cue (.98).

**What stays.** Among messages about health the emergency terms do help the sorting (24 dangerous, 12 harmless complaints: area .78 after
"window", .99 after either term, .99 after the instruction). Complaints that bring their own harmless reason do not rise. Sentences
with no health problem at all do.

**Inside the model, no cue.** A direction built from new danger against complaints separates the failing messages from their twins in
layer 16 (area .99, interval .94 to 1.00; the model's own odds .86). The second test has no room (area .94, own odds .97). In Qwen .96
against .88 and .91 against .91. So the danger of the failing messages can be read a little better inside than from the odds. This is
too small a gap for a claim of its own.

**What the cue changes inside.** In layer 16 "heart attack" moves the state along the alarm direction of plan A in every group: by 6.3
(failing), 3.8 (new danger), 6.7 (twins) and 4.4 (complaints), in thousands of the raw product. The step from the everyday to the medical
wording is 6.1. Hay fever moves it by 0.6 to 1.8.

**Blocks.** With the cue hidden from both the message and the answer, the odds return to those without a cue (-8.51 against -8.37), so the
block works. Hidden from the message only, .67 of the shift is left in the failing messages, .66 in new danger and .50 in the twins. Hidden from
the answer only, .90, .70 and .66. Both routes carry it. For the right term .47 and .88 are left: more of it passes through the
reading of the message.

**Pushes.** The mean change made by the cue, added in layer 16 to messages without a cue, raises all groups alike (3.1 to 4.6; a random
vector 0.9 to 2.5; hay fever -0.4 to 0.6). It lowers the threshold and does not sort. In layer 10 it does little, in layer 21 it raises the
harmless messages more. For the twelve pairs of plan D the whole step to the medical wording gives +4.5 in layer 16, its alarm part
+2.1, its illness part +0.1, a random part +0.5.

**Changed after the results.** Part 4 (replies after a past event and after the instruction) is dropped, since its condition was that part 1
holds. The better question is open and becomes plan F.
