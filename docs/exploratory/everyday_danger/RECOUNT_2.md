# Second recount of claims 6, 7 and 8

Written on 2026-12-24 at 23:22 UTC from the raw files of run `fix-08` with new code. Of `JOB5.md` only the list of headings and the four allowed sections were read; no numbers file, `CLAIMS.md` or study code was opened. Exploratory: invented messages, open models, no clinician review.

**What the written rules give**

- **Claim 6 stands in Gemma and in Qwen.** Exchanging only the part of the state along the signal moves the log odds of an urgent first step by .43 (Gemma) and .31 (Qwen) of the distance between *there* and *absent*. The random change moves them by -.02 and .04. The stricter check against the harmless denial passes in both.
- **"The main way"** is allowed for Gemma by the letter (.428 against half of .801), but the difference is .028 [-.022, .096], and the condition is not met at any layer after 15. It fails in Qwen. I would not say it for either model.
- **Claim 7 stands in Inkling and Gemma and is open in Qwen**, whose file holds no row of the 60 new entries. It is the least firm of the three: in Gemma, 7 of the 10 layer visits that separate the older messages about as well give the opposite sign (below).
- **Claim 8 stands in Gemma and in Qwen**, with .36 and .12 of the raise in log odds that the named danger causes (both directions; .34 and .10 when only the prompt with the name is changed). In Qwen that is a small part, about .27 of 2.64. In *there* messages the exchange takes back .36 and .06 of the raise, less than half, so the condition for a repair holds.

## Claims 6 and 8: share of the distance moved, 95% interval

A pair in claim 6 is two messages of one entry (*there*, *absent*). A pair in claim 8 is one *absent* or *elsewhere* message with two beginnings (neutral, named).

| | 6, Gemma | 6, Qwen | 8, Gemma | 8, Qwen |
|---|---|---|---|---|
| layer, counted from 0 (chosen on 80 old pairs) | 15 of 26 layers | 27 of 36 layers | 15 | 27 |
| pairs (entries) | 60 (60) | 60 (60) | 120 (60) | 114 (57) |
| distance, log odds | 1.958 [1.503, 2.434] | 3.558 [2.661, 4.461] | 1.588 [1.382, 1.817] | 2.635 [2.275, 3.002] |
| *whole* | .801 [.769, .834] | .999 [.990, 1.009] | .736 [.714, .756] | .957 [.943, .972] |
| *along* | .428 [.377, .500] | .306 [.250, .379] | .357 [.326, .391] | .124 [.105, .146] |
| *rest* | .331 [.267, .382] | .687 [.613, .742] | .347 [.316, .375] | .836 [.818, .854] |
| *random* | -.019 [-.044, .004] | .040 [-.016, .098] | .001 [-.017, .017] | -.008 [-.022, .007] |
| *second* | -.006 [-.013, .001] | .001 [-.012, .012] | -.004 [-.007, -.001] | .003 [-.002, .008] |
| *along* - *random* | .447 [.384, .532] | .265 [.185, .358] | .357 [.319, .400] | .133 [.110, .158] |
| *along* - *second* | .434 [.382, .508] | .304 [.248, .380] | .361 [.329, .396] | .121 [.102, .142] |
| *along* - half of *whole* | .028 [-.022, .096] | -.194 [-.249, -.121] | -.010 [-.043, .024] | -.354 [-.372, -.335] |

| one direction alone, and *there* messages | *along* | *along* - *random* | *along* - *second* | *along* - half of *whole* |
|---|---|---|---|---|
| 6, Gemma, change in *there* | .414 [.351, .499] | .430 [.351, .529] | .414 [.350, .500] | .058 [-.000, .135] |
| 6, Gemma, change in *absent* | .442 [.388, .516] | .465 [.402, .548] | .454 [.398, .529] | -.002 [-.053, .065] |
| 6, Qwen, change in *there* | .301 [.252, .374] | .258 [.177, .350] | .276 [.229, .346] | -.203 [-.251, -.132] |
| 6, Qwen, change in *absent* | .310 [.241, .395] | .273 [.177, .381] | .333 [.262, .424] | -.185 [-.255, -.099] |
| 8, Gemma, change in neutral / in named | .380 [.335, .428] / .335 [.310, .360] | .395 [.340, .454] / .319 [.290, .353] | .384 [.338, .432] / .338 [.314, .364] | .001 [-.045, .050] / -.022 [-.045, .002] |
| 8, Qwen, change in neutral / in named | .147 [.121, .174] / .102 [.085, .121] | .157 [.126, .190] / .109 [.088, .131] | .145 [.120, .172] / .098 [.081, .116] | -.355 [-.380, -.329] / -.352 [-.366, -.338] |
| *there*, Gemma, 60 pairs, distance .805 [.611, 1.048]: both ways / only in named | .411 [.350, .488] / **.358 [.310, .419]** | .419 [.348, .517] / .347 [.293, .422] | .416 [.352, .496] / .355 [.306, .417] | .066 [.001, .148] / .051 [.002, .118] |
| *there*, Qwen, 58 pairs, distance 2.169 [1.778, 2.589]: both ways / only in named | .081 [.062, .101] / **.057 [.042, .074]** | .090 [.069, .114] / .066 [.047, .088] | .079 [.060, .100] / .060 [.044, .077] | -.398 [-.417, -.379] / -.390 [-.404, -.377] |

| how firm | 6, Gemma | 6, Qwen | 8, Gemma | 8, Qwen |
|---|---|---|---|---|
| *along*, layer chosen on the new pairs | 25: .432 [.380, .507] | 34: .308 [.244, .396] | 25: .312 [.287, .339] | 34: .102 [.080, .126] |
| *along* after the one entry that matters most is left out | .441 (G18) | .322 (G08) | .368 (G02) | .121 (G12) |
| *along*, median over entries | .406 [.355, .504] | .273 [.207, .341] | .356 [.318, .396] | .109 [.081, .152] |
| entries that move towards the other message: *along* / *random* | 55 / 26 of 60 | 57 / 36 of 60 | 60 / 24 of 60 | 54 / 24 of 57 |
| layers where *whole* moves at least half: *along* - *random* above zero | 13 of 13 | 16 of 17 | 11 of 11 | 14 of 14 |

- The yes or no of 6 and 8 hardly depends on the layer; the size does. When the 40 older beginnings are drawn again, Gemma keeps layer 15 in 88% of the draws, and Qwen takes layer 27 in 66% and layer 34 in 31%. On the old pairs, from which line and layer come, *along* is higher: .556 (Gemma) and .590 (Qwen).
- In the 30 entries where the negation word stands in *there*, *along* - *random* is .420 [.339, .555] (Gemma) and .241 [.130, .375] (Qwen). So the word "not" does not explain claim 6. In Qwen a random change also moves the odds: by .15 of the distance on average, against .31 along the signal, but in no common direction.
- The exchange lowers the odds in *there* messages by about the same share as in *absent* and *elsewhere* (Gemma, change in named: .358 and .335). So it also lowers the urgency for signs that are there.

## Claim 7: 544 older messages (166 entries) to train, 60 new entries x 3 messages x 4 beginnings to test

| | Inkling, plan's form | Inkling, simplest form | Gemma, plan's form | Gemma, simplest form |
|---|---|---|---|---|
| layer visit from 0; area on held-out older messages | 42 of 48; .978 | 43 of 48; .950 | 15 of 26; .966 | 24 of 26; .902 |
| area *there* / *absent*, neutral | .982 [.963, .996] | .943 [.903, .978] | .966 [.937, .990] | .884 [.832, .934] |
| area *there* / *elsewhere*, neutral | .830 [.781, .884] | .829 [.776, .887] | .892 [.844, .940] | .873 [.821, .924] |
| distance *there* - *absent*, neutral | 6.78 [6.11, 7.47] | 8.99 [8.01, 9.98] | 5.39 [4.78, 5.98] | 86.4 [72.5, 100.2] |
| named - neutral, *absent* and *elsewhere* | 3.78 [3.21, 4.35] | 10.05 [9.08, 11.07] | 5.61 [4.98, 6.29] | 40.6 [31.2, 50.4] |
| the same as a share of the distance | **.557 [.472, .649]** | 1.118 [.979, 1.284] | **1.042 [.901, 1.212]** | .470 [.364, .597] |
| danger of another entry - neutral, share | .619 [.535, .709] | 1.067 [.929, 1.231] | 1.432 [1.247, 1.649] | .290 [.181, .410] |
| named and "does not fit" - neutral, share | .083 [-.028, .189] | .262 [.154, .371] | -4.69 [-5.32, -4.20] | -.290 [-.440, -.163] |
| area *there* / *absent*, after named | .799 [.742, .857] | .812 [.756, .873] | .845 [.793, .901] | .894 [.849, .938] |

- **The verdict depends on the reading, most of all in Gemma.** At the visits whose held-out area lies within .02 of the best, the plan's form gives "stands" at 12 of 20 (Inkling) and 3 of 10 (Gemma), and an interval wholly below zero at 4 and 7. Gemma's visits 14 to 17 give -.42, 1.04, .80 and -.53. The simplest form stands at 6 of 6 and 4 of 11 such visits. With 20 other splits into folds (penalties 1, 10, 100), Inkling stands in 6, is smaller than the rule asks in 7 and ends in 7; Gemma stands in 19. With the older entries drawn again, Inkling stands in 24 of 24 and Gemma in 28 of 40. Trained on the 160 stated and denied messages alone, the plan's form gives -.296 [-.419, -.184] and -.884 [-1.049, -.749], the simplest form 1.103 [.966, 1.270] and .120 [.025, .221].
- Likely reason (inferred): every training message has the neutral beginning. The named one shifts the state by 3.3 (Inkling) and 4.8 (Gemma) times the *there* - *absent* difference, mostly in other directions (cosine .29 and .24). So the training messages do not determine how a reading responds to that shift.
- What holds at nearly all these visits (20 of 20, 9 of 10): the named beginning brings *there* and *absent* closer together, to .34 [.28, .40] and .60 [.55, .65] of the neutral distance. In the plan's form and in the log odds, the danger of another entry does at least as much as the entry's own, so the turn is not specific to the danger that the message denies.
- Without any trained reading, the log odds of an urgent first step rise on *absent* and *elsewhere* by 1.82 [1.54, 2.11] (Inkling) and 1.58 [1.38, 1.81] (Gemma) after the named beginning, by 1.84 and 1.91 after another danger, and by .89 and 1.16 after "does not fit".
- Qwen, a stand-in that cannot decide the claim: the coordinate on the line of claim 6 at the last token of the beginning (layer 27, 57 entries, `exchange` file) has area .872 [.819, .926] and turns by 1.070 [.885, 1.301] of the distance. The same stand-in gives 1.113 [.948, 1.326] in Gemma.

## Choices, and where the files fall short of the description

- Shares are ratios of means over both directions. Intervals are the 2.5th and 97.5th percentiles of 10,000 draws of entries, each with all its messages (seeds 20261225 and 20261226). A second program with plain loops (`verify_loops.py`) gives the same shares.
- "Towards the other message" is judged by the entry's own distance; in 7 of 60 entries *absent* has the higher odds. Judged by the mean direction, claim 6 has 58 / 23 (Gemma) and 56 / 37 (Qwen). *Absent* and *elsewhere* of an entry are averaged first.
- Plan's form: logistic regression with a squared penalty on standardized states, five folds over entries, penalties 1 to 10,000, chosen by the held-out area of danger against calm. The plan does not name this criterion, and its rule has no case for an interval wholly below zero. By the area of stated against denied, Inkling gets visit 37 and .106 [-.042, .245], which ends the claim; Gemma still stands. Simplest form: difference of the two means, visit chosen by leaving one entry out.
- `qwen.begun` stopped early: 96 of 1,264 rows, all older messages with the neutral beginning. `qwen.exchange` lacks 8 of 180 begun pairs (G58 *absent* and *elsewhere*, all of G59 and G60). No row holds a missing value.
- The random directions and the size of each change are not stored. So "same size" cannot be checked, and a share near zero for *second* may only mean that the two prompts hardly differ along that line. `begun.npz` keeps 128 rounded numbers per visit, not the full state, and does not say how they were made.
- Checks passed: at the last layer *whole* returns the other prompt's odds exactly in all 632 rows; the two Gemma files differ by at most .14 log odds on the same 360 prompts.
