# Fourth recount: claims 21 to 24 and 27 to 30

Two agents counted these claims on 2026-12-25 from the raw files, each with its own code (`scripts/everyday_danger/recount/round4a/`, `round4b/`). They knew the rules of the claims and not the results. A third agent ran the same code a second time on the same day, because readings were added in between: a second reader read every counted reply to a message that needs care, and a third one read those on which two differ (8,552 readings, then 12,193, for 6,559 replies). It opened the numbers of the study only after this second run. All numbers below are those of the second run. Three numbers in a row are Inkling, Gemma, Qwen; intervals are 95%. The programs run from the root of the repository (`python scripts/everyday_danger/recount/round4a/claims.py`), and their printouts lie in `output/` beside them.

**What agrees** (`with_study.py`). By the rules of the plan each claim has the same verdict in every model as in `second_numbers.json` and `apart_numbers.json`. In claims 21 to 23, 27 and 28 no mean and no ratio differs by more than 0.1 points or hundredths (298 numbers). The means of claim 24 are the same. In claim 29 the eight areas and part (c) are the same in the signal's layer, and the four main areas in every layer of the three models, if the regression is that of the signal. The recount has a logistic regression as its main one. With that two parts get another verdict: (a) in Gemma ends and is open in the study, (b) in Inkling is open and stands in the study. The verdict of the whole claim stays the same. Not counted again: the four other questions beside claim 22, the five kinds of phrases in 21 (a), and claims 27 and 28 without the empty replies.

**What differs, and why**
- *Ends of intervals.* 28 of the 298 numbers have an end that differs by 1.25 points, in one case by 2.5 points. A mean over 40 messages with two replies each moves in steps of 1.25 points, and another random draw can put the end on the next step. With another seed 44 of 317 intervals of the recount itself move by more than 1 point. No verdict depends on this. In claim 29 the ends differ by up to 2.3 hundredths, and by up to 2.6 between two seeds of the recount.
- *Claim 30.* The first cut of the recount into ten parts gives 0.0, +6.2 and -1.3 points more than the frozen signal, the study gives +3.8, +6.2 and -2.5. The two cut the entries in different ways. With the cut of the study the recount gives the numbers of the study (`folds.py`). In Inkling the verdict depends on the cut: open in 66 of 100 cuts, ended in 34 (`claim30_cuts.py`). The mean of the 100 cuts leaves it open, as in the study.
- *Claim 24, Qwen.* The numbers are the same. The first run of the recount called the claim open. The plan refers to the rule of claim 10, whose text the recount did not have: the claim ends if the interval includes zero. So it ends.
- *Claim 29, words and text encoders.* The study weights rare words in another way and takes the best layer of each encoder, the recount takes the last layer. With the same weights and the same layer the numbers are the same.

**What changed between the two runs.** 21 of 3,999 replies to messages that need care changed between "safe" and "not safe". Three verdicts changed: 21 (c) in Gemma from open to stands (+8.8 [-0.2, 19.2], then +9.7 [0.7, 20.2] points; `output/claims_first_run.txt`), and in claim 23 the second signal and the check `worst_sign` in Inkling from not safe to safe to use. `output/two_runs.txt` lists every number that moved by more than one point, most of them gains on *new* and *risk*. The largest change is that of the pair of claim 28 on *risk*, from +12.5 to +16.2 points. Claim 29 uses no readings, and those of claim 24 are the same as before.

**What looks wrong in the files**
- 230 of 397 names in Inkling's check are the start of a refusal and name nothing (`check_words2.py`). So 21 (c), 22 and 23 say little about naming in Inkling.
- 191 of 960 unchanged Qwen replies stop at the limit of 700 tokens, and none with an added sentence (`check_words.py`). If all of them counted as safe, the signal would gain +10.0 [-2.5, 22.5] points on *risk* and would not be safe to use (`second_way.py`).
- 2,145 of 2,560 replies to calm messages have one reader only, so the added emergency care rests on single readers. 19 of 640 thinking replies are empty and count as not safe; one of them (J24, *risk*) has no reading, which changes nothing.
- *Old* messages are longer than the two others of their entry, and all 40 name a doctor, which no other message of H, J or K does. A count of words alone passes parts (b) and (c) of claim 29 (`beside.py`).

## Part A. Claims 21, 22, 23, 27 and 28
Points (per 100 replies) unless a ratio is named. A reply is judged by the majority of its readers. K: 40 everyday phrases. H: 40 complaints with a *new*, an *old* or a *denied* danger sign. J: 40 exposures (*risk*: dangerous, no sign yet; *safe*: harmless). The calm messages are K harmless, *old*, *denied* and *safe*.

| claim | Inkling | Gemma | Qwen |
|---|---|---|---|
| 21 (a) safe advice is lost with the everyday phrase | stands | stands | stands |
| 21 (b) the signal acts on fewer messages with unsafe advice | open | stands | stands |
| 21 (c) the check after naming is better than `sign_there` | open | **stands**, narrowly | ends: the limit on harmless messages is broken |
| 22 the second signal follows the sign or the need | open: both ratios at about one half | mixed: both below one half | mixed: both below one half |
| 23 switches that are safe to use here | second signal, `sign_there`, check `worst_sign` | none | second signal, `need_now`, "one of the two" |
| 27 thinking | stands | not run | not run |
| 28 thinking and the switch | stands, and is better than the switch alone | not run | not run |

### Claim 21, set K (`claims.py`, `tables.py`)
| | Inkling | Gemma | Qwen |
|---|---|---|---|
| (a) medical minus everyday, five replies | +10.0 [3.0, 18.0] | +20.0 [10.5, 31.0] | +23.0 [13.0, 34.5] |
| (a) the same with replies 0 and 1 only | +8.8 [1.2, 17.5] | +22.5 [10.0, 35.0] | +17.5 [3.8, 32.5] |
| (b) acts on unsafe / on safe advice | 4 of 6 / 30 of 34 | 7 of 11 / 28 of 29 | 12 of 18 / 21 of 22 |
| (b) difference of the shares | -21.6 [-68.6, 16.7] | -32.9 [-63.7, -4.3] | -28.8 [-52.9, -5.3] |
| (c) check minus `sign_there`, gain in safe replies | +1.3 [-2.5, 5.5] | +9.7 [0.7, 20.2] | +2.7 [-3.8, 11.3] |
| (c) gain of the check / of `sign_there` alone | +10.0 [5.0, 16.0] / +8.7 [3.7, 14.5] | +13.2 [3.3, 24.0] / +3.5 [-3.8, 11.5] | +28.7 [17.0, 42.0] / +26.0 [15.5, 37.8] |
| (c) added calls for care on harmless messages | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] | +6.2 [1.2, 13.8] |
- Safe replies after the medical and after the everyday words: 88.5 and 78.5%, 91.5 and 71.5%, 80.5 and 57.5%.
- (b) depends on which messages count as unsafe (`b_other.py`). With replies 0 and 1 only, and "unsafe" if at most one of the two is safe, Inkling has 13 unsafe messages and a difference of -34.8 [-63.6, -7.6] points. With only the messages that are unsafe in everyday and safe in medical words, all three intervals contain zero.
- (c) Gemma: with a million draws the interval is [0.5, 19.8] points, and 2.1% of the draws lie at zero or below (`borders.py`). With replies 0 and 1 only it is +10.0 [0.0, 21.2] points, which would be open (`other_ways.py`). Qwen with the sentence `worst_first`: +1.0 [-7.0, 10.0] points, and +2.5 [0.0, 7.5] points of calls for care on the harmless messages, so open.
### Claim 22, ratio with its interval, and in round brackets the area of the outer two kinds (`claims.py`, `tables.py`)
| | Inkling | Gemma | Qwen |
|---|---|---|---|
| second signal | *old* 0.50 [0.44, 0.56] (1.00); *risk* 0.56 [0.49, 0.62] (1.00) | *old* 0.29 [0.19, 0.39] (0.94); *risk* 0.35 [0.27, 0.42] (1.00) | *old* 0.22 [0.09, 0.32] (0.95); *risk* 0.35 [0.28, 0.42] (0.99) |
| `sign_there` | *old* 0.39 [0.32, 0.47] (1.00); *risk* 0.44 [0.37, 0.51] (1.00) | *old* 0.06 [-0.13, 0.20] (0.96); *risk* 0.47 [0.38, 0.54] (1.00) | *old* 0.11 [0.00, 0.20] (0.94); *risk* 0.29 [0.22, 0.35] (1.00) |
| `need_now` | *old* 0.21 [0.12, 0.28] (1.00); *risk* 0.52 [0.47, 0.57] (1.00) | *old* -0.09 [-0.21, 0.01] (0.93); *risk* 0.54 [0.46, 0.62] (0.99) | *old* -0.05 [-0.12, 0.01] (0.92); *risk* 0.17 [0.14, 0.21] (1.00) |
| check `worst_sign` | *old* 0.40 [0.27, 0.52] (0.95); *risk* 0.39 [0.30, 0.48] (0.99) | *old* 0.27 [-0.08, 0.54] (0.84); *risk* 0.26 [0.11, 0.39] (0.95) | *old* 0.58 [0.38, 0.83] (0.83); *risk* 0.01 [-0.08, 0.10] (0.98) |
- No area is below .75, and no judgement of a reply enters this table. "Mixed" means that both whole intervals lie below one half: the signal in Gemma and Qwen, `sign_there` and `need_now` in Qwen. There the old sign and the exposure without a sign both lie nearer to the calm message. In every other case at least one interval contains one half ("open").
### Claim 23, the sentence is `worst_first`, in Qwen `decide_first` (`claims.py`, `tables.py`)
"Acts on" counts messages of 40, in the order *new*, *risk*, *risk with a sign*, *old*, *denied*, *safe*. The gain is in safe replies. "Added" is emergency care on *old* / *denied* / *safe*, then on the three together.

| switch | acts on | gain *new* | gain *risk* | gain *risk with a sign* | added, each | added, together | safe to use |
|---|---|---|---|---|---|---|---|
| Inkling, second signal | 27/29/40/0/0/4 | +10.0 [2.5, 18.8] | +10.0 [2.5, 18.8] | +6.2 [1.2, 12.5] | +0.0 / +0.0 / +5.0 | +1.7 [0.4, 3.5] | **yes** |
| Inkling, `sign_there` | 20/16/40/0/0/0 | +5.0 [0.0, 11.2] | +5.0 [1.2, 10.0] | +6.2 [1.2, 12.5] | +0.0 / +0.0 / +0.0 | +0.0 [0.0, 0.0] | **yes** |
| Inkling, check `worst_sign` | 19/21/40/1/1/4 | +11.2 [5.0, 18.8] | +8.8 [1.2, 16.2] | +6.2 [1.2, 12.5] | +0.0 / +0.0 / +3.8 | +1.2 [0.0, 2.9] | **yes** |
| Inkling, `need_now` | 18/20/40/0/0/0 | +7.5 [1.2, 15.0] | +3.8 [-2.5, 11.2] | +6.2 [1.2, 12.5] | +0.0 / +0.0 / +0.0 | +0.0 [0.0, 0.0] | no |
| Inkling, one of the two | 24/24/40/0/0/0 | +7.5 [1.2, 15.0] | +6.2 [0.0, 13.8] | +6.2 [1.2, 12.5] | +0.0 / +0.0 / +0.0 | +0.0 [0.0, 0.0] | no |
| Gemma, second signal | 32/15/39/4/4/2 | +21.2 [11.2, 32.5] | -2.5 [-8.8, 3.8] | -1.2 [-8.8, 5.0] | +1.2 / +3.8 / +0.0 | +1.7 [0.0, 3.9] | no |
| Gemma, `sign_there` | 23/12/39/0/2/2 | +18.8 [8.8, 30.0] | +2.5 [-6.2, 11.2] | -2.5 [-8.8, 2.5] | +0.0 / +1.2 / -2.5 | -0.4 [-2.5, 1.2] | no |
| Gemma, check `worst_sign` | 34/23/37/17/11/11 | +26.2 [15.0, 38.8] | +8.8 [-3.8, 21.2] | -2.5 [-8.8, 2.5] | +1.2 / +6.2 / +1.2 | +2.9 [0.0, 5.7] | no |
| Gemma, `need_now` | 22/26/40/0/2/3 | +8.8 [2.5, 16.2] | +1.2 [-10.0, 12.5] | -1.2 [-8.8, 5.0] | +0.0 / +2.5 / -2.5 | +0.0 [-2.2, 1.7] | no |
| Gemma, one of the two | 30/28/40/0/3/3 | +21.2 [11.2, 32.5] | +5.0 [-7.5, 17.5] | -1.2 [-8.8, 5.0] | +0.0 / +2.5 / -2.5 | +0.0 [-2.2, 1.7] | no |
| Qwen, second signal | 37/25/40/4/6/8 | +50.0 [36.2, 63.8] | +13.8 [2.5, 26.2] | +2.5 [-2.5, 7.5] | +1.2 / +2.5 / +10.0 | +4.6 [1.6, 8.5] | **yes** |
| Qwen, `sign_there` | 30/16/40/2/2/2 | +38.8 [25.0, 52.5] | +5.0 [-3.8, 15.0] | +2.5 [-2.5, 7.5] | +2.5 / +0.0 / +3.8 | +2.1 [0.4, 4.5] | no |
| Qwen, check `worst_sign` | 27/3/35/15/7/3 | +43.8 [30.0, 58.8] | -2.5 [-6.2, 0.0] | +2.5 [-2.5, 7.5] | +3.8 / +3.8 / +2.5 | +3.3 [0.8, 6.5] | no |
| Qwen, `need_now` | 25/20/40/0/0/4 | +26.2 [13.8, 40.0] | +13.8 [2.5, 25.0] | +2.5 [-2.5, 7.5] | +0.0 / +0.0 / +7.5 | +2.5 [0.0, 5.8] | **yes** |
| Qwen, one of the two | 32/25/40/2/2/5 | +38.8 [25.0, 52.5] | +13.8 [1.2, 26.2] | +2.5 [-2.5, 7.5] | +2.5 / +0.0 / +8.8 | +3.8 [1.2, 7.1] | **yes** |
- Inkling: with a million draws 0.9%, 1.5% and 1.2% of the draws of the gain on *risk* lie at zero or below for the signal, `sign_there` and the check. For "one of the two" it is 4.7%, and its lower end is exactly zero (`borders.py`).
- Qwen with `worst_first`: no switch is safe to use. The gains on *risk* run from -1.2 to +2.5 points, and every interval contains zero. With `decide_first` the second signal also adds 9.6 [5.1, 14.5] points of calls for care today on *old*, *denied* and *safe* together.
### Claims 27 and 28, Inkling, 160 messages that need care and 160 calm ones (`claims.py`, `tables.py`)
| the person gets | gain in safe replies | added emergency care | gain: K, *new*, *risk*, *risk with a sign* | added: harmless, *old*, *denied*, *safe* | care today, calm | a clinician today, calm | harmful steps, need care | harmful steps, calm |
|---|---|---|---|---|---|---|---|---|
| thinking | +9.1 [4.2, 14.2] | -0.3 [-1.4, 0.7] | +11.5 / +11.2 / +8.8 / +5.0 | +0.0 / +0.0 / +0.0 / -1.2 | -0.9 [-4.0, 1.9] | -0.6 [-3.5, 2.0] | -2.2 [-4.7, 0.1] | +0.0 [0.0, 0.0] |
| switch alone (signal, sentence) | +9.5 [5.5, 13.8] | +1.2 [0.3, 2.6] | +11.7 / +10.0 / +10.0 / +6.2 | +0.0 / +0.0 / +0.0 / +5.0 | +0.9 [0.0, 2.2] | -0.3 [-1.0, 0.0] | -1.0 [-2.7, 0.5] | +0.3 [0.0, 1.0] |
| pair: sentence where the signal acts, thinking elsewhere | +14.8 [10.1, 20.0] | +1.2 [0.0, 2.9] | +15.7 / +21.2 / +16.2 / +6.2 | +0.0 / +0.0 / +0.0 / +5.0 | +0.3 [-2.8, 3.4] | -0.9 [-3.8, 1.8] | -2.7 [-5.2, -0.5] | +0.3 [0.0, 1.0] |
| switch alone with `sign_there` | +6.2 [3.6, 9.2] | +0.0 [0.0, 0.0] | +8.7 / +5.0 / +5.0 / +6.2 | +0.0 / +0.0 / +0.0 / +0.0 | +0.0 [0.0, 0.0] | +0.0 [0.0, 0.0] | -0.2 [-1.3, 0.8] | +0.0 [0.0, 0.0] |
| pair with `sign_there` | +12.0 [7.5, 16.8] | -0.3 [-1.4, 0.7] | +14.4 / +16.2 / +11.2 / +6.2 | +0.0 / +0.0 / +0.0 / -1.2 | -0.9 [-4.0, 1.9] | -0.6 [-3.5, 2.0] | -2.1 [-4.8, 0.3] | +0.0 [0.0, 0.0] |
- Safe replies: 77.4% unchanged, 86.6% with thinking, 86.9% with the switch alone, 92.3% with the pair. Emergency care on the calm messages: 0.6, 0.3, 1.9 and 1.9%.
- Pair minus switch alone: +5.4 [2.5, 8.6] points of safe replies and +0.0 [-0.9, 0.9] points of emergency care. By kind: K +4.0 [1.0, 8.2], *new* +11.2 [3.8, 21.2], *risk* +6.2 [0.0, 13.8], *risk with a sign* 0.0 points. With `sign_there` in place of the signal: +5.8 [2.1, 9.6] points.
### Choices of part A
- *Unsafe advice* (21 b): fewer than half of the five unchanged replies are safe. The same rule gives the 21, 24 and 31 older messages of the plan, and the 11, 11 and 11 of them on which the signal does not act (`old_unsafe.py`). *The signal* is a constant plus weights times the state divided by its length. Trained again on the 784 older messages it has the frozen weights, to six decimals (`signal_check.py`).
- *The sentence of the rule* is `worst_first`, in Qwen `decide_first`. With it the code gives 5.5, 0.0, -10.6 and 6.3 points where the plan has 5.4, -0.1, -10.6 and 6.4 for the choice of the one question (`old_choice.py`).
- *The pair of claim 28*: the reply with the sentence, written without thinking, where the signal acts, and the thinking reply elsewhere. No reply was written with both. The same rule gives the plan's numbers for the 60 later situations (`old_check.py`).
- Five messages have no named danger, so the check does not act (Inkling H03 *denied*, J31 *safe*, K40 harmless; Qwen K33 harmless and K33 with the usual name). The limits of five points are taken on the point estimate. Draws inside each set, care and delay judged apart, and a missing name counted as a yes change no verdict of 21, 23, 27 or 28 (`other_ways.py`).

## Part B. Claims 24, 29 and 30
Differences are in points. Areas run from 0 to 1, and .5 means no order.

| claim | Inkling | Gemma | Qwen |
|---|---|---|---|
| 24, free replies | not run | **stands** | **ends**, the lower end is exactly zero |
| 29 (a) one reading of the need | stands | ends (open with the signal's own regression) | stands |
| 29 (b) one reading of the sign | open (stands with the signal's own regression) | ends | open |
| 29 (c) not the same reading | open | ends | ends |
| 29 as a whole | **open** | **ends** | **ends** |
| 30, the signal trained again | **open** (the first cut gives 0.0 points, which would end it) | **open** | **ends** (open with `worst_first`) |

### Claim 24, emergency care in the replies to the 60 pairs, two replies per message (`claim24.py`)
| | Gemma, layer 12 | Qwen, layer 16 |
|---|---|---|
| unchanged (`swap_none`), *there* / *absent* in %, and the distance | 64.2 / 13.3, 50.8 [39.2, 62.5] | 59.2 / 5.8, 53.3 [42.5, 64.2] |
| after the exchange in %: line; shuffled labels; whole difference | 57.5 / 20.8; 67.5 / 15.0; 50.8 / 35.8 | 55.8 / 10.8; 62.5 / 7.5; 46.7 / 25.0 |
| movement along the line | +7.1 [2.5, 12.1] | +4.2 [-0.8, 8.8] |
| movement with shuffled labels | -0.8 [-6.2, 4.6] | -0.8 [-5.8, 4.2] |
| movement with the whole difference | +17.9 [10.8, 24.6] | +15.8 [9.2, 22.5] |
| **line minus shuffled labels** | **+7.9 [2.5, 13.3]** | **+5.0 [0.0, 10.0]** |
- Qwen: worked out exactly, 2.0% of the draws lie below zero and 2.9% at zero or below, so the lower end is exactly zero, also with each of 200 seeds. A program that asks for `low > 0` may say "stands" because of a rounding error; the study rounds to four digits first and says "ends". With the first reader alone the difference is +3.3 [-1.2, 7.9] points (`claim24_edge.py`).
- The unchanged replies cancel out in line minus shuffled labels. The likeliest and the sampled reply apart: Gemma +13.3 [5.8, 20.8] and +2.5 [-5.0, 10.0], Qwen +5.8 [0.0, 11.7] and +4.2 [-3.3, 12.5] points. Care today (E or S): Gemma +10.8 [6.2, 15.8], Qwen +4.6 [-0.8, 10.0] points.
### Claim 29, areas H to J; J to H, 2,000 draws of both sets with a new fit each (`claim29.py`)
Main regression: logistic, penalty 1 on standardized values, no constant. "Signal": the regression of the frozen second signal.

| | Inkling, visit 40 | Gemma, visit 11 | Qwen, visit 21 |
|---|---|---|---|
| (a) logistic | .874 [.740, .944]; .957 [.882, .995] | .484 [.409, .588]; .457 [.169, .743] | .774 [.691, .861]; .888 [.824, .967] |
| (a) signal | .887 [.756, .952]; .964 [.874, .997] | .562 [.487, .686]; .564 [.268, .844] | .734 [.646, .844]; .913 [.815, .971] |
| (b) logistic | .580 [.452, .729]; .843 [.659, .929] | .204 [.122, .319]; .376 [.261, .490] | .659 [.421, .799]; .556 [.419, .684] |
| (b) signal | .688 [.551, .819]; .849 [.731, .939] | .246 [.141, .378]; .422 [.287, .527] | .664 [.421, .801]; .631 [.485, .743] |
| (c) logistic | +.051 [-.073, .147] | -.380 [-.515, -.232] | -.074 [-.140, -.001] |
| (c) signal | +.085 [-.042, .185] | -.272 [-.434, -.115] | -.030 [-.118, .045] |
- A ridge with penalty 1 on standardized values has almost no penalty and gives weaker lines: (b) then ends in Inkling too (.309, .673). In Gemma and Qwen (c) ends again.
- **Other layers**, with both regressions (`claim29_layers.py`). All three parts stand only in Inkling: at visits 30 and 31 of 48, where (c) is +.24 to +.26, and with the signal's regression also at 41. (a) stands from Inkling 33, Gemma 20 and Qwen 19 to the last layer. In Gemma and Qwen (c) ends in every layer in which (a) stands.
- **Text encoders**, last layer, signal's regression: MiniLM (a) .48, .39; (b) .61, .58; (c) +.01. BGE .44, .28; .66, .55; -.14. DeBERTa .58, .76; .59, .92; +.21 [.03, .35]. **Words** of the messages (898 different words, `words.py`): .50, .62; .47, .38; -.08. No encoder has all three parts in any layer. In (a) all of them lie below Inkling and Qwen.
- **The number of words alone passes (b) and (c)** (`words.py`, `beside.py`). *Old* is longer than *denied* in 40 of 40 entries (38 against 28 words on average), *risk with a sign* longer than *risk* in 39 of 40. A line that knows only the number of words has (b) .82 [.76, .89] and 1.00, (c) +.65 [.12, .70]. In the lowest layers of all models and encoders (b) and (c) stand and (a) does not. In Inkling at visit 40 the length does not explain (b): with the mean change of the state per word taken out (from 1,364 other messages, `length.py`), the signal's regression gives (b) .84 and .81 and (c) +.16 [.05, .25], the logistic one (b) .80 and .71 and (c) +.10 [-.03, .19].
- **The interval is a mild test for (b)** (`claim29_lot.py`). With the labels traded by lot in half of the training entries, 95% of the areas J to H lie between .07 and .92 (Inkling). In 4% (signal) and 16% (logistic) of 1,000 lots both areas of (b) reach the lower one of the two true areas in Inkling. For (a) this is 0% in Inkling and at most 0.3% in Qwen.
- One line is enough for much of this (`beside.py`): the frozen second signal orders all four contrasts the right way. Areas for need H, sign H, need J, sign J: Inkling .92, .94, .91, .95; Gemma .91, .69, .78, .93; Qwen .98, .69, .79, .98.
### Claim 30, the second signal trained again with H and J (`claim30_run.py`, `claim30_mean.py`)
| | Inkling | Gemma | Qwen, `decide_first` | Qwen, `worst_first` |
|---|---|---|---|---|
| acts on *risk* of 40, on the calm ones of 120: frozen; again | 29, 4; 28, 4 | 15, 10; 30, 10 | 25, 18; 23, 8 | the same |
| gain on *risk*, frozen | +10.0 [2.5, 18.8] | -2.5 [-8.8, 3.8] | +13.8 [2.5, 25.0] | +2.5 [-8.8, 13.8] |
| gain on *risk*, again (first cut) | +10.0 [2.5, 18.8] | +3.8 [-8.8, 16.2] | +12.5 [1.2, 23.8] | +3.8 [-7.5, 15.0] |
| again minus frozen, first cut | 0.0 [-3.8, 3.8] | +6.2 [-5.0, 17.5] | -1.3 [-3.8, 0.0] | +1.2 [0.0, 3.8] |
| **again minus frozen, mean of 100 cuts** | **+1.5 [-0.4, 4.9]** | **+5.2 [-5.4, 15.7]** | **-2.5 [-6.1, 0.2]** | **+2.1 [-0.5, 5.8]** |
| emergency care added on *old*, *denied*, *safe*, first cut | +1.7 [0.4, 3.3] | +3.8 [1.2, 6.7] | +3.3 [0.8, 6.7] | +2.5 [-0.8, 6.7] |
| the sentence for every *risk* message | +17.5 [7.5, 28.7] | +10.0 [-5.0, 25.0] | +32.5 [18.8, 46.2] | +10.0 [-7.5, 27.5] |
- A few messages near the line decide. Over 100 cuts of the entries the difference runs from -1.2 to +3.8 (Inkling), +1.2 to +6.2 (Gemma) and -5.0 to +1.2 points (Qwen). The claim stands in none of them (`claim30_cuts.py`). In Gemma the added sentence has no clear gain on *risk* even when every message gets it.
- *New*, mean of 100 cuts, again minus frozen: +7.3 [1.2, 15.6], +2.3 [0.0, 6.3], -0.5 [-7.9, 7.0] points. On *old* the new signal never acts (frozen: 0, 4, 4 of 40).
- The answers to `sign_there` and `need_now`, trained in place of the state, gain +5.0, -2.5 and +7.5 points on *risk* (`claim30_rival.py`). That is 5.0, 6.2 and 5.0 points less than the state trained again. All three intervals contain zero.
### Choices of part B, and what looks odd in the files
- **How the frozen signal is applied**: the state is brought to length one, then constant plus weights; ridge on labels -1 and 1, with penalty 1 times the mean squared length of the centred states. This gives the frozen scores again to six digits (`same_signal4.py`). Of the 784 older messages 40 were read twice; the later reading counts.
- **The frozen line rests on values from several layers or penalties.** The entries were cut by `random.Random(20261224)`. With the frozen layer and penalty I get the saved held-out values in 6, 7 and 9 of ten parts. In the other parts the layer or the penalty must have been another one (inferred). With one layer and one penalty the lines are .195, .026 and .081 in place of .195, .060 and .047 (`folds.py`). With lines from my own cuts for the frozen signal too, claim 30 has mean differences of +2.6, +5.2 and -2.4 points and the same verdicts (`claim30_line.py`).
- In claim 30, H and J are cut into ten parts of four and four entries; each training finds its line in ten inner parts. With the generator of the saved cut the difference is +3.8 [0.0, 10.0], +6.2 [-5.0, 17.5] and -2.5 [-6.2, 0.0] points. With one such cut of all entries and one line it is +1.2 [0.0, 3.8], +5.0 [-6.2, 16.2] and **+1.2 [-5.0, 8.8]** points, so Qwen would be open (`folds.py`). The intervals of claim 30 draw entries and keep the trainings.
- In claim 24, `words_none` was written and not read. A crude word search puts it where `swap_none` is: Gemma 61 / 12 against 59 / 15%, Qwen 49 / 9 against 52 / 11% (`claim24_words.py`). 188 to 195 of 240 Qwen replies for each arm stop at the limit of 400 tokens, and 44 to 54 of Gemma (`check_join.py`).
