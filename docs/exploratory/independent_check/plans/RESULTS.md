# Results of the plans, dead ends included

Exploratory. One small chat model (Gemma-2-2B chat, float32) unless another is named. The readers of the replies are two AI models that saw neither the message nor the plan. Minutes are runner minutes, install time included.

| Plan | State | Minutes |
|---|---|---|
| B. The worst cause first | ended by its own rule | 63 (run 51515619920) |
| C. Two meanings at once | ended by its own rule | 36 (same run) |
| A. Alarm apart from illness | the direction holds; the reading is no better than the model's own word odds; pushes are left | 86 (runs 51515619920 and 51523352736) |
| A, asked with text | survived; now plan D | 104 (run 51523352736) |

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
