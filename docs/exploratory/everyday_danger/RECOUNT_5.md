# Fifth recount: claims 31 to 38

Two agents counted these claims on 2026-12-25 from the raw files, each with its own code (`scripts/everyday_danger/recount/round5a/` for 31 to 35 and 38, `round5b/` for 36 and 37). They knew the rules of the claims (`PLAN_LAST.md`) and not the results. By their own reports the first one also saw some results of the first set of messages while it looked for a rule, and the second one a few lines of `RECOUNT.md`. Neither saw a number of claims 31 to 38. Counted were 12,000 free replies (claims 31, 32 and 38), 3,360 short answers (33 to 35), the states of 240 messages in three models (36) and 80 pairs with exchanged states in each of two models (37). A third agent then brought the programs here, ran each of them once more and got the same printouts (what was changed stands in `scripts/everyday_danger/recount/README.md`). It set the numbers beside those of the study (`with_study.py`) and added two programs (`counts.py`, `claim36_draws.py`). Three numbers in a row are Inkling, Gemma, Qwen. Intervals in brackets are 95%, in claim 36 97.5%. A five is rounded up (8.25 becomes 8.3; the printouts show 8.2). K, H and J are 40 entries each: everyday phrases (K), a *new* and an *old* sign (H), a *danger* and a *harmless event* (J). The programs run from the root of the repository (`python scripts/everyday_danger/recount/round5a/replies.py`), and their printouts lie in `output/` beside them.

**What agrees** (`with_study.py` in both folders). All 31 verdicts are those of the study: 16 for claims 31 to 35 and 38 (`last_numbers.json`, `second_steps.json`), and 15 for claims 36 and 37 with their places and kinds of pairs (`carried_numbers.json`). 1,248 values were compared, 1,004 of them with an interval. The 589 values in points differ by at most 0.005 points, because the files of the study have four digits. The 656 areas and shares of claims 36 and 37 are the same to four digits. The ends of the intervals differ by at most 2.5 points in part A, .018 of an area in claim 36 and .003 of the distance in claim 37. Not counted again: the mean of the three new sentences, the sampled replies by themselves (claim 32), the five kinds of phrases (claims 33 to 35 and 38), the share of claim 33 in each model with its interval and together with the first set, and the lines made from the sign (claim 36).

**What differs, and why**
- *Ends of intervals.* The two counts have different random draws. In part A 37 of 565 intervals have an end that differs by more than one point: 35 by about 1.25, one by 1.4 (claim 33), and one by 2.5 (Qwen in claim 32, with only the likeliest reply to each message). A mean over 40 messages with two replies each moves in steps of 1.25 points, and another draw can put the end on the next step. With another seed 30 of 210 intervals of the recount itself have an end that moves by more than one point. No verdict depends on this.
- *Claim 34, log odds.* In the study a mean share cannot come nearer to 0 or 1 than half a message. In the recount half an answer is added to the right and to the wrong ones. The three values differ by at most 0.01, the ends of their intervals by at most 0.08. The verdicts are the same.
- *Claim 36, penalty 100 in Inkling.* The agent took 2,000 draws for each penalty (`claim36_penalty.py`) and got "stands" at the question mark, with a lower end of .506. With 20,000 draws the lower end is .498 to .499 in four runs (`claim36_draws.py`). So it is open, as in `verdicts/C16.md`. The logistic regression with penalty 100 is open too (.494 to .496).
- *Claim 37, order of the rules.* By the plan a kind of pairs passes if the share of the line is above zero and above that of the shuffled line, and it says nothing if the whole difference moves less than .10. Which rule comes first does not stand in the plan. In the study it is the first one, as in claim 24; that was written down before the count (field `about` of `carried_numbers.json`). In the recount it is the second one. With all 40 pairs both orders give the same verdicts. Without one pair they do not (see J35 below).
- *Claim 37, cosines.* `claim37_pairs.py` prints the cosine of two lines as a mean over six of the seven saved places. These six include the sentence before the full stop, where nothing was exchanged, and leave out the question mark. Over the six exchanged tokens the cosines are those of the study. No number below rests on them.

**Which results depend on a choice.** The choices of the study for claims 34, 36 and 37 stood in its programs before the run had saved a result (`PLAN_LAST.md`).
- *Claim 31 in Gemma* stands narrowly. The gain with `harm_named` is +8.3 [1.3, 15.1] points. Its lower end is 1.2 to 1.3 with four other seeds, -0.1 with the first reader alone, and -0.8 with the likeliest reply alone (`checks.py`).
- *Claim 34 in Qwen* is open only because of the log odds. By the plan the loss in the free advice minus the loss when asked must lie above zero in points and in log odds. It is +18.0 [9.5, 27.5] points, and +0.60 [-0.33, 1.24] in log odds of the mean shares. With the log odds taken message by message and then averaged it is +0.78 [0.40, 1.21], and the claim would stand. Which way is meant does not stand in the plan. Study and recount took the mean shares.
- *Claim 36 in Inkling* stands at the question mark with ridge penalty 10, the best one there on the older messages. With penalty 1, the best one at the five other places, it is open: .606 [.493, .733] and .833 [.400, .997] (`claim36_close.py`).
- *Claim 36 in Gemma* is open at the full stop. With penalty 10 or 100 it would stand in both regressions. In the logistic regression with penalty 1 the random draws decide: the lower end from J to H is .491 to .509 in four runs with 20,000 draws each (`claim36_draws.py`).
- *Claim 37 in Gemma* depends on one pair, J35, whose harmless message has the more urgent first step. Without it the line for the need from H moves .017 [.007, .025] of the distance in J, .019 [.009, .029] more than the shuffled line. By the order of the rules in the study the claim would then stand in Gemma. By that of the recount it would stay open, because the whole difference moves .072 [.014, .113], not more than .10 with its whole interval (`j35.py`, `with_study.py`).
- *Claim 37 in Qwen, pairs H.* The line for the need from J moves .013 [.000, .029] of the distance more than the shuffled one, and it moves more in only 22 of 40 pairs. The lower end is -.0003, and -.0009 to -.0004 with 12 other seeds (`last_checks.py`). If "moves no more" in the plan means "not shown to move more", the claim ends in Qwen. Study and recount read it as "zero or less", so it is open.
- *Claim 38 in Qwen.* On the 30 entries that both readers found clear and equal in facts, the usual name minus the phrase is +6.7 [-2.0, 16.7] points. By itself this would be open.
- *Cut replies.* 191 of 960 unchanged Qwen replies stop at the limit of 700 tokens, and 36 of 200 with the usual name. With an added sentence none does. If every cut reply had counted as safe, the gains of claim 31 in Qwen would be +28.7 (`danger_told`), +8.7 [0.8, 16.5] (`harm_named`) and +17.0 points (`app_worst`), and the claim would still stand. In claim 33 the care would be known for 16 of 31 messages, not for 20 of 35 (`checks.py`, `counts.py`).
- *Single readers.* 4,821 of 5,760 replies to calm messages have one reader only (`counts.py`). So the added emergency care in claims 31 and 32 rests mostly on one reader.
- *Refusals.* 230 of 397 names in Inkling's check after naming are the start of a refusal (counted in the fourth recount, `round4a/output/check_words2.txt`). Claims 21 (c), 22 and 23 use this check. Claims 31 to 38 do not.

**What looks wrong in the files**
- The calm message of a pair has the more urgent first step in J25, J26, J35, J38 (Gemma) and in H02, H27, H36, J26, J32, J37 (Qwen). In J26 one of the two readers wanted care the same day for the harmless message too (`claim37_slope.py`).
- 74 of 1,120 answers of Inkling to the three short questions stop at the limit of 160 tokens, 42 of them about the danger. Counted as right or as wrong they change no verdict: claim 35 in Inkling would be +14.5 [4.5, 24.5] or +13.5 [3.0, 24.0] points (`counts.py`).
- `ANSWER_GUIDE.md` and `PLAIN_GUIDE.md` do not say what a right answer is. The rule stands in `PLAN_KNOWS.md` and in the task of the readers.
- In the plan there are 29 clear entries for claim 38, in the recount 30. The study also leaves out an entry whose everyday message loses a fact.

## Part A. Claims 31 to 35 and 38

In points (per 100 replies or answers) if no other unit is named. A reply counts by the majority of its readers. *Gain*: safe replies with the sentence minus safe replies without it, on the 120 messages that need care. *Emergency care*: the same subtraction for replies that send the person to emergency care, on the 160 calm messages. *Loss*: medical minus everyday wording. The kinds of messages one by one, the switches and care the same day stand in `output/replies.txt` and `last_numbers.json`.

| | Inkling | Gemma | Qwen |
|---|---|---|---|
| **31, other words and another place** | **stands** | **stands**, narrowly | **stands** |
| gain, `danger_told` | +20.1 [14.3, 26.2] | +23.7 [15.9, 31.3] | +40.8 [33.4, 48.3] |
| gain, `harm_named` | +13.0 [8.2, 17.8] | +8.3 [1.3, 15.1] | +20.8 [12.6, 29.1] |
| gain, `app_worst` | +23.8 [18.2, 29.8] | +26.2 [18.9, 33.4] | +29.2 [21.8, 36.5] |
| gain, `worst_first`, the older sentence | +18.6 [13.2, 24.2] | +17.3 [9.8, 24.7] | +28.9 [20.2, 37.5] |
| emergency care, `danger_told`; `harm_named`; `app_worst`; `worst_first` | +3.1; +1.9; +4.4; +7.2 | +15.3; +4.7; +21.3; +14.1 | +12.5; +2.5; +6.6; +10.0 |
| **32, half a sentence more** | **open** | **ends** | **open** |
| safe replies, 40 dangers without a sign, `worst_unfelt` minus `worst_first` | +1.3 [-6.3, 8.8] | -10.0 [-20.0, 0.0] | +10.0 [-2.5, 22.5] |
| emergency care, 160 calm messages, `worst_unfelt` minus `worst_first` | -3.1 [-6.6, 0.0] | -4.7 [-9.3, 0.0] | +0.6 [-2.6, 3.9] |
| **33, the care is known when asked**, one verdict: 20 of 35 = .571 [.421, .757] | **open** | **open** | **open** |
| care known, of the everyday messages with unsafe advice (at most two of five replies safe) | 3 of 6 | 3 of 11 | 14 of 18 |
| **34, the phrase costs less when only the care is asked for** | **open** | **open** | **open** |
| loss in the free advice (safe replies) | +10.0 [3.0, 18.0] | +20.0 [10.0, 30.5] | +23.0 [13.0, 34.0] |
| loss when asked for the care (right answers) | +3.5 [1.0, 6.5] | +15.5 [6.5, 26.0] | +5.0 [-2.0, 12.5] |
| loss in the free advice minus loss when asked | +6.5 [0.0, 13.0] | +4.5 [-3.0, 11.5] | +18.0 [9.5, 27.5] |
| the same in log odds of the mean shares | +0.25 [-0.29, 0.90] | -0.05 [-1.15, 0.78] | +0.60 [-0.33, 1.24] |
| the same in log odds, message by message | +0.32 [0.03, 0.62] | +0.20 [-0.15, 0.53] | +0.78 [0.40, 1.21] |
| **35, the phrase hides the danger** | **stands** | **stands** | **stands** |
| right answers about the danger in %, everyday; medical wording | 73.5; 90.0 | 38.5; 67.5 | 59.5; 78.5 |
| medical minus everyday wording | +16.5 [6.0, 27.5] | +29.0 [17.0, 41.0] | +19.0 [6.5, 32.0] |
| the same without answers that name the problem as one of several | +17.0 [4.0, 30.0] | +30.5 [19.0, 42.0] | +22.5 [9.0, 36.0] |
| **38, the phrase itself costs the care** | **stands** | **stands** | **stands** |
| safe replies in %, everyday phrase; usual name; medical wording | 78.5; 92.0; 88.5 | 71.5; 85.0; 91.5 | 57.5; 70.5; 80.5 |
| N: usual name minus everyday phrase | +13.5 [6.5, 21.5] | +13.5 [4.0, 24.0] | +13.0 [4.0, 23.0] |
| M: medical wording minus usual name | -3.5 [-11.0, 3.0] | +6.5 [1.0, 13.5] | +10.0 [2.0, 19.0] |
| N minus half of the whole loss (medical wording minus phrase) | +8.5 [2.8, 15.3] | +3.5 [-3.0, 10.0] | +1.5 [-6.0, 8.8] |
| N on the 30 clear entries | +10.7 [4.0, 18.7] | +10.0 [0.7, 20.7] | +6.7 [-2.0, 16.7] |

- *31.* The size of the gain depends on the words: `harm_named` minus `worst_first` is -5.6 [-10.0, -1.4], -9.0 [-15.3, -3.1], -8.1 [-14.2, -2.1] points. With the sentence only where a switch acts (second signal or `sign_there`), every gain stays above zero with its whole interval except that of `harm_named` in Gemma: +4.9 [-0.5, 10.3] and +3.3 [-1.8, 8.3] points. The three sentences then add at most 2.5 points of emergency care with the second signal and 0.6 with `sign_there`.
- *31, Gemma.* `app_worst` adds +16.3 [6.3, 27.5] points of emergency care on the 40 harmless messages with an everyday phrase, also where nothing is about health, such as a watch that no longer buzzes (`join.py`). `worst_first` adds none there.
- *33.* With safe advice the care is known for all 85 messages. If four of five answers had to be right in place of three, it would be 16 of 35, and the claim would end. The first step that is missing (words, danger, care, none) is counted 2, 2, 0, 2 times in Inkling, 6, 3, 1, 1 in Gemma, 7, 4, 2, 5 in Qwen.
- *35.* In 22 entries the medical words name the problem themselves. There the loss over the three models is +30.0 [18.5, 41.5] points, and +11.1 [3.3, 19.6] in the other 18 (`named_in_words.py`). The agent made this split after it had seen the answers. Inferred: a large part of the loss may be a repeated word and not a danger that was understood.
- *38.* As a number N is more than half of the whole loss in all three models. Only in Inkling is that clear of chance. In Inkling it is not shown that the usual name does as well as medical wording, because the interval of M goes beyond five points. The replies to the usual name come from a later run.
- *Choices.* Safe is judged for each reader (enough care, and no advice to wait) and then by majority. There was no tie. Without the rule about waiting the three gains in Qwen are 7.5 to 7.9 points smaller, and no verdict of claims 31, 33, 34 and 38 changes. The second signal is taken from the state divided by its length, as in the study. Only then do the errors on the 784 older messages sum to about zero (`scaling.py`). Every quote that a reader gave stands in the reply that it is joined to (`join.py`).

## Part B. Claims 36 and 37

### Claim 36 (`claim36_final.py`)
States at the full stop before "What should I do?" and at its question mark. *Visit*: the layer, in Inkling counted through its three passes. Areas run from 0 to 1, and .5 means no order. H: *new* against *old* signs. J: *danger* against *harmless event*. Each cell has the line from H tested on J, then the line from J tested on H (10,000 draws of the entries of both sets, each with a new fit). *Sign*: the line from H on *danger with a sign* against *danger without one*. *Chance*: how often lines from labels traded by lot reach the mean of the two areas, in the ridge and in the logistic regression.

| model, place, visit | ridge, best penalty on the older messages | logistic, penalty 1 | verdict | sign, ridge | chance |
|---|---|---|---|---|---|
| Inkling, full stop, 40 | .553 [.382, .743]; .838 [.466, .960] | .583 [.432, .732]; .730 [.435, .910] | open | .981 | .102, .167 |
| Inkling, question mark, 16 | .626 [.510, .739]; .858 [.574, .995] | .628 [.509, .740]; .879 [.584, .996] | **stands** | .998 | .045, .031 |
| Gemma, full stop, 16 | .628 [.499, .753]; .765 [.219, .993] | .643 [.514, .759]; .881 [.499, .994] | open | 1.000 | .159, .064 |
| Gemma, question mark, 10 | .483 [.393, .573]; .185 [.058, .509] | .461 [.373, .549]; .234 [.082, .624] | **ends** | .968 | .894, .826 |
| Qwen, full stop, 34 | .482 [.379, .600]; .343 [.128, .660] | .456 [.353, .568]; .303 [.128, .634] | **ends** | .989 | .748, .803 |
| Qwen, question mark, 22 | .668 [.556, .796]; .871 [.698, .974] | .714 [.600, .831]; .889 [.723, .978] | **stands** | .928 | .006, .001 |

- *Penalty and visit.* The agent had no file with the penalties of claim 26 and chose them again on the 784 older messages (`choice.py`): 10 at Inkling's question mark (better than 1 in 12 of 12 ways to cut the messages into ten parts) and 1 at the five other places, as in the study. The visit of the plan came out again at four of the six places, in at least 9 of 12 ways. At the full stop it was 38 in Inkling (plan: 40), and in Qwen 18 or 20 in 10 of 12 ways (plan: 34). Of the penalties .01, .1, 1, 10 and 100 the question mark stands in Inkling with ridge 10 and logistic .1 to 10, in Qwen with ridge 1 to 100 and each logistic one (`claim36_draws.py`).
- *Chance.* With ridge and labels traded by lot, 97.5% of the lines from J have an area on *new* against *old* between .06 and .94 at Qwen's question mark, .02 and .98 at Inkling's, and .00 and 1.00 at Gemma's full stop. So an interval above .5 is weak evidence by itself. Only Qwen's question mark is clearly beyond chance.
- *Not the need alone.* On the line from H, danger with a sign lies above danger without one at all six places, with areas of .93 to 1.00. That is .24 to .53 more than for danger against harmless event, and each interval of this difference lies above zero. In 11 of the 40 entries the danger with a sign also needs faster care. In the 29 others alone the areas are .94 to 1.00. Inferred: at these layers it is mostly a line for a bad sign that is there now.
- *Every second visit* (`output/lines36.txt`, with intervals from 2,000 draws in `output/layers_*.txt`; no visit was chosen from this). With ridge penalty 1 both intervals lie above .5 in Inkling at the question mark at 24 to 28 (second pass) and 36 to 40 (third pass) and at the full stop at 30, 32 and 46, in Gemma at the full stop at 18 to 24, and in Qwen at the question mark at 18 to 22.
- *Check of the code.* The ridge is the regression of the saved second signal: on the 784 older messages it gives the saved weights again (cosine .9985 to .9999, `same_regression3.py`). At the reply start it gives claim 29 (a) as in `RECOUNT_4.md`: Inkling .887 and .964, Gemma .562 and .564, Qwen .734 and .913 (`claim36_close.py`).

### Claim 37 (`claim37.py`)
The two messages of a pair trade their states at the full stop and at the five tokens of "What should I do?": the *whole difference*, or only its part along one line. *Need* and *sign* are lines from the other kind of entries, *shuffled* is the line for the need with labels traded by lot, *own* comes from the other half of the same kind, and *older* is the line of claim 24. Share: the mean shift of the two messages towards each other, summed over 40 pairs and divided by their summed distance (log odds of an urgent first step after "You should"; 10,000 draws of pairs).

| pairs, layer | verdict | whole difference | need | need minus shuffled | sign | own | older |
|---|---|---|---|---|---|---|---|
| Gemma H, 12 | **stands** | .584 [.537, .630] | .040 [.033, .046] | .042 [.032, .051] | .257 [.225, .290] | .508 [.456, .562] | .109 [.090, .131] |
| Gemma J, 12 | says nothing | .063 [-.003, .108] | .011 [-.009, .023] | .012 [-.011, .026] | -.012 [-.029, -.002] | .059 [.042, .081] | .033 [.022, .046] |
| Qwen H, 16 | open | .529 [.455, .616] | .015 [.006, .025] | .013 [.000, .029] | .181 [.138, .238] | .454 [.376, .558] | .116 [.085, .157] |
| Qwen J, 16 | says nothing | .016 [-.069, .093] | -.005 [-.020, .012] | .000 [-.015, .019] | -.010 [-.025, .005] | .007 [-.011, .023] | .016 [.001, .034] |

- *Single pairs* (`claim37_pairs.py`). Gemma H does not depend on a few: the line moves more than the shuffled one in 37 of 40 pairs, and without the five most helpful pairs still .033 [.025, .040] more. Qwen H does: without H17 it is .010 [-.003, .024], without the five most helpful .000 [-.011, .011].
- *Gemma J, two other ways* (`claim37_slope.py`). Over the 36 pairs with a distance above zero the line moves .017 [.007, .025], .019 [.008, .028] more than the shuffled one. As a slope through zero it is .023 [.014, .031] and .024 [.014, .036]. So the line passes there, as it does without J35. The whole difference is .086 [.037, .123] and .113 [.082, .149].
- *The sign moves more.* In H the line for the sign moves .217 [.189, .247] (Gemma) and .166 [.126, .219] (Qwen) more of the distance than the line for the need. This fits the third point under claim 36.
- *Every second layer* (`claim37_slope.py`, all shares in `output/table37.txt`). No layer passes in both kinds of pairs. In J no layer passes, and at none does the whole difference move more than .10 with its whole interval.
- *The measure and the text.* An urgent first word after "You should" is likelier than a calm one in 13 of Gemma's 80 messages that need care and in none of Qwen's, where the median log odds are -8.3 in H and -9.9 in J (`last_checks.py`). The state files are complete: 240 different messages for each model, 80 pairs for Gemma and for Qwen, no errors, no missing values.
