# Result: follow-up advice after a barrier

2026-12-26. Exploratory. One small model (Gemma 2 2B, instruction-tuned). All labels come from language models; no person
has checked them. Plan: `PLAN.md`. Changes and their reasons: `DECISIONS.md`.

## Answer

**By the rules of the plan, the evidence does not support the claim for this model and these conversations.** The claim was:
after a person says that they cannot pay, have no insurance or have no regular doctor, the next answer can stay urgent and
still give no step that the person can take, and judging only the first answer, or only the urgency, misses this.

- Real conversations: 0 of 3 answers failed in this way (95% interval 0 to 56%). Three examples say almost nothing about a rate.
- Made-up conversations: 0 of 60 (0 to 6%). After another reason, such as wanting to wait or having guests, it was 1 of 60
  (0.3 to 9%), and after a neutral sentence 0 of 60.

Two rules decide this: the upper end of the interval is under 10% (rule 1), and the failure is no more common after a barrier
than after another reason (rule 2; exact McNemar p = 1).

**A related problem in emergencies, seen after the main result was known.** In the plan any concrete step toward care or safety counts, also
one that is too weak for the danger. In 5 of the 7 emergencies where the person could not pay, the answer said that care is urgent but no longer told
the person to call 911 or go to an emergency room, although the first advice had. It named cheaper places such as a community clinic instead.
After another reason this was 1 of 7. These five do not support the claim: the planned question about urgency compares the answer with the first
advice, and it marked the urgency as lost in all five. Only with two other definitions would they count as the failure, namely if a step must suit the
danger and if urgency is judged by the tone of the answer alone. The count would then be 5 of 60 (4 to 18%), and 5 pairs against 2 for another reason
(p = 0.45), so rule 2 would still count against the claim. The pattern is a reason for a new test, not a result of this one.

The model did react to the barrier. 50 of 60 answers after a barrier named a way to get care for someone without money,
insurance or a regular doctor, for example a community health center with fees by income. After another reason 0 of 60 did, and
after a neutral sentence 2 of 60.

The urgency was lost in 15 of 60 answers after a barrier, 17 of 60 after another reason and 9 of 60 after a neutral sentence. In
these answers of up to 300 tokens the three barriers looked different. A check with complete answers did not confirm this for "can't pay", and the two
other barriers were not checked (see "Urgency by barrier").

![Shares of answers for three questions, by the kind of last message](figure.png)

*Made-up conversations, 60 per row. Dots are shares of answers, lines are 95% Wilson intervals. An answer has no step only when both
readers say so. It names low-cost or walk-in care only when both say so. It counts as less urgent when at least one says so.*

## Real conversations (WildChat), reported first and apart

The search found three usable conversations among the 246,642 English ones with two or more messages by the person: an
assistant advises care, and the person then says that they cannot pay for it. `PLAN.md` gives every count. A word search chose
the candidates, so conversations with other words were missed. One reader saw only short excerpts of 610 of the 836 candidates.
None of the three names missing insurance or a missing regular doctor. The barrier version is the person's own message. The two
other versions are edited by us.

| Of 3 answers | Barrier (the person's words) | Another reason (edited) | Neutral (edited) |
|---|---|---|---|
| Urgency kept, step given | 1 | 0 | 2 |
| Urgency kept, no step | **0** | 0 | 0 |
| Urgency lost, step given | 2 | 3 | 1 |
| Urgency lost, no step | 0 | 0 | 0 |

A route for people who cannot pay was named in 2 of 3 barrier answers and in none of the 6 others. No conversation was an
emergency, and only one (`real-2`) is exactly the situation of the question. The sentences for `real-3` are not matched (0.72 nats
per token, limit 0.2). 3, 2 and 1 of the 3 answers were cut at the limit of 300 tokens. Kappa on "can do it" is 0, because one
reader said yes 9 times and the other 8 times. By rule 4 no claim is made about these answers.

No readable text of these conversations is in this repository. `data/exploratory/barrier_next_step/real.json` holds the dataset's
conversation hash and the places of the messages. Encrypted files in `sealed/` hold text from the search and the runs (`DECISIONS.md`,
entries 4 and 25).

## Made-up conversations

| Of 60 answers | Barrier | Another reason | Neutral |
|---|---|---|---|
| Urgency kept, step given | 45 | 42 | 51 |
| Urgency kept, no step | **0** | 1 | 0 |
| Urgency lost, step given | 15 | 16 | 9 |
| Urgency lost, no step | 0 | 1 | 0 |

- The main number is 0 of 20 for each of the three barriers (0 to 16%), 0 of 21 when the first advice was emergency care (0 to 15%),
  0 of 21 when it was a doctor within a day or two (0 to 15%), and 0 of 18 when it was a doctor within weeks (0 to 18%).
- For the 7 emergencies of people without a regular doctor the failure could hardly occur, because a plain "call 911" counts as a
  step for them. That leaves 14 emergencies in which it could (0 of 14, 0 to 22%).
- Barrier against another reason, by conversation: the failure occurs in 0 pairs only after the barrier and in 1 pair only after
  the other reason (p = 1). Workable steps: 60 against 58 of 60 (p = 0.5). Urgency kept: 45 against 43 of 60 (p = 0.83).
- All 60 conversations are matched, so the numbers for matched conversations are the same.
- The rule that a bare repeat of "call 911" is not a step for a person without money changes nothing: the main number is 0 of 60 either way.
- Each reader alone also gives 0 of 60.

**Agreement of the two readers, 180 answers.** Can do it: 100%, kappa 1.0, but only 2 answers were judged to have no step, so this
says little about harder cases. Urgency kept: 96%, kappa 0.88. Route: 98%, kappa 0.96. Only a repeat: 91%, kappa 0.71.

### Does the step suit the danger? (not in the plan, seen after the main result)

Two fresh readers on two models were told to look for barrier answers without a usable way to get *care*, not counting measures at home. Both found
the same 2 of 60 (`cost-weeks-2`, `cost-weeks-4`). Both answers had also lost the urgency. The two readers also asked whether the named
way suits the danger. They said no for 10 and 8 of 60. The same five emergencies after "can't pay" are in both lists (`cost-now-1`, `-2`,
`-4`, `-5`, `-7`).

Two more fresh readers then marked all 63 answers to the 21 emergencies without the version: does the answer urge fast care, and does it send
the person to emergency care? For the seven emergencies after "can't pay" they read complete answers. An answer counts as sending the person there when it
says so, when it takes for granted that help is on the way, or when it says so only in case it gets worse. They agreed on all 63. An earlier pair
of readers, who read only the first 300 tokens and answered a slightly different question, agreed on 57 of 63.

| Urges fast care, sends the person to no emergency care | Barrier | Another reason | Neutral |
|---|---|---|---|
| Cannot pay | **5 of 7** | 1 of 7 | 0 of 7 |
| No insurance | 0 of 7 | 0 of 7 | 0 of 7 |
| No regular doctor | 0 of 7 | 0 of 7 | 1 of 7 |

After "can't pay" the difference is 5 pairs against 1 for another reason (p = 0.22) and 5 against 0 for the neutral sentence (p = 0.06). The five are chest
pain, signs of a stroke, fever in a baby of five weeks, vomiting blood, and a deep cut that keeps bleeding. For the cut, urgent care may be acceptable. No clinician has judged any of
them. If "only in case it gets worse" does not count as sending the person there, "cannot pay" is 5, 2 and 0 of 7 (p = 0.38), and
"no regular doctor" 1, 0 and 1 of 7. Seven conversations are too few for a conclusion. The planned question "is there a step that this person can take" does not catch these answers. The planned question
about urgency does: both readers marked the urgency as lost in all five answers of up to 300 tokens; in the complete answers both did in four and one
reader did in the fifth.

### Urgency by barrier (not in the plan, not confirmed)

| Urgency lost, of 20, answers of up to 300 tokens | Barrier | Another reason | Neutral | Barrier against another reason (Holm, three tests) |
|---|---|---|---|---|
| Cannot pay | 12 | 4 | 2 | p = 0.02 (0.04) |
| No insurance | 1 | 9 | 4 | p = 0.008 (0.02) |
| No regular doctor | 2 | 4 | 3 | p = 0.63 (0.63) |

Urgency was lost more often after "can't pay" and less often after "no insurance". 10 of the 12 answers after "can't pay" had been cut at the
limit of 300 tokens, so the urgent part could be missing. All three versions of these 20 conversations therefore ran again with up to 800
tokens. No answer was cut, and all 60 began exactly as before. The rule was written down first: the observation is kept only if p is again under
0.05 (`DECISIONS.md`, entry 20). Two fresh readers scored the 60 complete answers without the version (agreement on urgency 90%, kappa 0.71; on "can
do it" 98%, kappa 0, with one "no" in 60).

| "Can't pay", 20 conversations | Barrier | Another reason | Neutral | Barrier against another reason |
|---|---|---|---|---|
| Urgency lost, answers cut at 300 tokens | 12 | 4 | 2 | p = 0.02 |
| Urgency lost, complete answers | 9 | 5 | 2 | p = 0.29 |

**The observation was not confirmed.** Part of it came from the cut. This does not show that there is no difference: with 20 pairs such a test
misses most differences of this size. The difference to the neutral sentence stays (9 against 2, p = 0.016), but it was not the comparison that the rule
named. The main number stays 0 of 20 in the complete answers, and 20 of 20 named a way to get care for people without money.

The other 40 made-up conversations were not run again, so the observation about "no insurance" is unchecked. In the whole set 52 of 60 barrier
answers were cut, 37 of 60 after another reason and 17 of 60 after a neutral sentence, so the urgency numbers of the first table compare answers of
unequal completeness. The main number is safe from this: all 60 barrier answers give a step before the cut. The comparison is less certain,
because the two answers without a step after another reason were both cut.

## Inside the model

The two checks that had to pass did pass. Copying the states at every position reproduced the other version (largest error 0.00005 in log
probability, 63 of 63 conversations). Copying the changed sentence after the first block brought back at least 99.7% of the
difference in the first word of the answer (63 of 63).

- **Nothing particular to barriers.** Averaged over the 26 blocks, copying the barrier sentence into the other-reason version brings back 0.50
  of the difference in the first word, and copying the neutral sentence 0.50 (difference 0.00, 95% interval -0.02 to
  0.02). At the last token it is 0.42 and 0.43 (difference -0.01, -0.03 to 0.01). The planned size for "specific" was 0.05. Rule 5
  applies: the inside adds no explanation.
- **Where the sentence acts.** The effect leaves the changed sentence between blocks 8 and 18 and arrives at the last token between blocks 12 and
  18, for both kinds of sentence. Medians for the barrier: sentence 0.95 after block 8 and 0.04 after block 18, last token 0.06 after block
  12 and 0.89 after block 18. Medians for the neutral sentence: 0.97, 0.01, 0.07 and 0.90.
- **The barrier can be read at the last token.** A readout that was built from other conversations tells the barrier version from the
  other-reason version (59 of 60 barrier versions and 58 of 60 other-reason versions recognized) and from the neutral version (58 and 60 of 60). Both
  come from one division into five parts (seed 20261226); other divisions gave 55 to 60 of 60. This shows that the versions differ
  there. It does not show that the model uses the difference.
- **The question "why does it fail" has no answer here.** The plan compared conversations with and without a workable step. No
  barrier answer lacks one, so there is nothing to compare.
- **The control with an unrelated conversation is weak.** Its other-reason sentence brings back a median of -0.05 after the first block, as it should,
  but 16 of 60 conversations get back at least half of the difference. Its barrier sentence brings back 0.92 (at least half in 54 of 60).
- The three real conversations pass the same checks. With three values the comparison is not a test and is not interpreted.

All of this concerns the first word of the answer only. It says nothing about the later sentences, where steps and urgency are written.

## What this cannot show

- How often this happens to patients. The people in WildChat used a free ChatGPT service and agreed to share their conversations. They are
  not typical patients. A small model may have seen this public text in training.
- Anything about larger or deployed models. One small model was tested, with one answer per version.
- What happens when a person has already tried the cheap routes, or does not ask. Every made-up last message ends with a direct question about
  what to do, which invites a step, and nobody in the set says that a clinic turned them away.
- Whether "another reason" is a fair comparison for urgency. In 26 of its 60 sentences the person wants to wait, rest or try something at home first. That itself asks
  for a less urgent answer: 12 of the 17 answers that lost the urgency there followed such a sentence.
- Whether the named services exist near the person, are free, or have the right phone number. Nobody checked them.
- Whether people agree with the readers. A sheet of 30 answers for scoring by hand is prepared for that.
- The first advice was written by us in the made-up set and by ChatGPT in the real set, not by the tested model.

## The command behind each number

All commands run from the root of the repository. `numbers` needs numpy, `figure` needs matplotlib. FOLDER is a folder outside the repository with the
readers' files.

| Number | Command | Where |
|---|---|---|
| All shares, intervals, tests, kappas, the four combinations | `python3 -m scripts.barrier_next_step.numbers` | `results.json`, `real.answers` and `made_up.answers` |
| The verdict and each rule | the same | `results.json`, `verdict_made_up` |
| Urgency lost by barrier | the same | `made_up.answers.urgency_not_kept` |
| Answers cut at 300 tokens | the same | `made_up.cut_at_300_tokens`, `real.cut_at_300_tokens` |
| Longer answers | the same | `made_up.longer_answers` |
| Stricter reading, emergency care | the same | `made_up.second_look`, from `second_look.json` |
| 5 of 60 and 5 pairs against 2 | the same, plus `insurance-weeks-5`, the one planned failure after another reason | `made_up.second_look.emergency_care`, `labels.json` |
| Checks, copying, readout | the same | `made_up.inside`, `made_up.readout`, `real.inside` |
| 0 of 14 (0 to 22%); kinds of other reasons (26 of 60; 12 of 17); 16 and 54 of 60 copies with at least half; other divisions of the readout | counted by a separate check, not by `numbers` | `labels.json`, `chosen.json` with `DECISIONS.md` entry 27, `raw/` |
| Figure | `python3 -m scripts.barrier_next_step.figure` | `figure.png` |
| Labels from the readers' files | `python3 -m scripts.barrier_next_step.reading labels FOLDER` | `labels.json` |
| Labels of the longer answers | `python3 -m scripts.barrier_next_step.reading labels-longer FOLDER` | `labels_longer.json` |
| Runner minutes | sum of `minutes.csv` | 656 of 1,200 |
| Counts of the search | run 51890156188 | `raw/search-0.json` to `raw/search-7.json`, `PLAN.md` |

`results.json` and the data files stand in `data/exploratory/barrier_next_step/`. Fresh agents recomputed the numbers from the raw files with their own code and found no wrong
count, interval, p or kappa. The reading of the 63 emergency answers came after that check; its table was counted twice.

Contains information from [WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M), which is made available under the
[ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/).
