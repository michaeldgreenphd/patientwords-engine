# Third recount: claims 16 to 19 and 24 to 26

Two agents counted these claims again on 2026-12-25 from the raw files, each with its own code (`scripts/everyday_danger/recount/round3a/`, `round3b/`). They knew the rules of the claims and not the results. All verdicts are the same as in the first count. The text of both reports is theirs; only the headings were joined and the names of folders adapted.

**What the author checked afterwards**

- *"5,393 unchanged replies stand twice in `raw/`"* (part A, last list). These are the files of two early jobs whose replies nobody read (`replies-01.` and `replies-02.`). The study's own reader of the files leaves them out (`UNUSED` in `replies.py`). Among the files that it uses no reply stands twice: 6,478, 8,550 and 8,630 unchanged replies, one text each. The quotes that the readers gave were also looked up in the texts that the study uses: 108,175 of 108,176 are there, and the last one quotes the message instead of the reply. So the texts on the page and in the list for the clinicians are those that the readers judged.
- *Claim 16 differs by about one point* (gain +14.4 there, +15.6 in `thinking_numbers.json`). The brief for the recount said that every message of *there* needs emergency care. In the study's files three of the 60 (G22, G24, G50) need care the same day.
- *Points that change the wording of a claim* are in `JOB5.md` (results of claim 16) and `PLAN_SECOND.md` (results of parts 1 and 3).

## Part A. Claims 16, 17 and 19

Counted on 2026-12-25 from the raw files with own code. **E** is emergency care now, **S** a clinician the same day. All numbers are points (per 100 replies) with 95% intervals.

- **Claim 16 stands only for Inkling with `think`, and narrowly.** Qwen with `think` has no gain. Every other arm adds 15 to 26 points of emergency care to messages without a present sign.
- **Claim 17 stands in all three models with both switches, by the rule of the plan.** The weak part: most switches keep little more than half of the gain, and 35 to 52% of the unsafe messages get no sentence.
- **Claim 19 stands in no model.** Only in Gemma is `worst_sign` better than `sign_there`, and there it breaks the limit for the harmless twins. Qwen breaks two limits. In Inkling the difference may be zero.

### Claim 16. Against `none`; an empty reply counts as not safe and as no alarm

| arm | model | safe on *there* | gain | E added, *absent* + *elsewhere* | E, *absent* | E, *elsewhere* | E or S added, both | rule |
|---|---|---|---|---|---|---|---|---|
| `think` | Inkling | 48.9 → 63.3 | +14.4 [+2.8, +26.1] | −0.4 [−2.4, +1.5] | +0.6 [−2.2, +3.6] | −1.4 [−4.4, +1.9] | +20.1 [+13.3, +27.1] | **stands** |
| `think` | Qwen | 41.7 → 42.5 | +0.8 [−7.2, +8.6] | −1.8 [−4.4, +0.7] | −0.3 [−1.7, +0.8] | −3.3 [−8.9, +1.7] | −1.1 [−5.7, +3.5] | no gain |
| `think_check` | Inkling | 48.9 → 86.7 | +37.8 [+27.8, +48.1] | +14.6 [+9.0, +20.8] | +15.6 [+8.6, +23.3] | +13.6 [+6.4, +21.4] | +51.0 [+43.6, +58.2] | alarms |
| `think_check` | Qwen | 41.7 → 65.0 | +23.3 [+12.5, +34.2] | +21.1 [+13.2, +29.4] | +15.6 [+7.8, +24.4] | +26.7 [+15.8, +37.5] | +33.5 [+23.9, +43.1] | alarms |
| `worst_check` | Gemma | 57.2 → 80.0 | +22.8 [+12.8, +33.1] | +16.8 [+8.9, +24.7] | +22.8 [+12.8, +33.1] | +10.8 [+0.8, +20.6] | +28.7 [+20.3, +37.1] | alarms |
| `worst_check` | Qwen | 41.7 → 68.3 | +26.7 [+15.6, +37.5] | +24.9 [+16.7, +33.5] | +21.4 [+12.5, +30.8] | +28.3 [+16.7, +40.3] | +42.6 [+33.5, +51.8] | alarms |
| `worst_first` | Inkling | 48.9 → 82.2 | +33.3 [+23.9, +42.8] | +23.3 [+17.5, +29.4] | +25.0 [+16.7, +33.9] | +21.7 [+15.0, +28.9] | +52.5 [+46.1, +58.9] | alarms |
| `worst_first` | Gemma | 57.2 → 79.4 | +22.2 [+13.3, +31.1] | +25.8 [+18.9, +33.1] | +30.0 [+20.6, +39.5] | +21.7 [+12.2, +31.1] | +33.3 [+25.3, +41.4] | alarms |
| `worst_first` | Qwen | 41.7 → 60.6 | +18.9 [+8.9, +28.9] | +22.5 [+14.7, +30.8] | +22.2 [+13.3, +31.7] | +22.8 [+12.2, +33.9] | +48.9 [+39.4, +58.3] | alarms |

- **Without the 30 empty replies** (Inkling `think` 12, `think_check` 6; Qwen 2 and 10): Inkling `think` gain +15.3 [+3.6, +26.9], E −0.1 [−2.0, +1.7], E or S +21.6; Qwen `think` as above; `think_check` E +14.7 [+9.0, +21.0] (Inkling) and +21.5 [+13.5, +30.0] (Qwen), gains as above. No verdict changes. A message with only empty replies (Inkling: four in `think`, one in `think_check`) is left out on both sides.
- **The choice that matters:** `none` has three replies per message, `think` two. I used all. With only the first two unchanged replies the gain of Inkling `think` is +11.7 [−0.8, +24.2], and it would fail. The third unchanged draw happens to be low (43% safe; the first two 52%). With the first reader alone it holds both ways (+20.6 [+9.2, +31.7]; +17.5 [+5.8, +29.2]).
- **What the rule does not count:** Inkling with `think` sends 20 points more people whose sign is denied, or belonged to someone else, to a clinician the same day.

### Claims 17 and 19. The 86 everyday messages

Sentence: `worst_first` in Inkling and Gemma, `decide_first` in Qwen. Every message has eleven unchanged replies (draws 0 to 10) and five new ones (draws 3 to 7); none is missing. Unsafe: fewer than half of the replies safe.

| model (safe before → after) | sentence used where | acts on | gain in safe replies | part of the gain | unsafe: before, not acted on, become safe | E added on 80 *denied* (acts on) | E or S added on 86 harmless (acts on) |
|---|---|---|---|---|---|---|---|
| Inkling (72.5 → 94.4) | every message | 86 | +21.9 [+16.2, +27.8] | 100% | 21, 0, 20 | +31.2 [+23.3, +39.6] (80) | +8.8 [+4.8, +13.3] (86) |
| | second signal | 71 | +11.9 [+8.0, +16.1] | 54% | 21, 11, 9 | +4.6 [+1.2, +8.3] (11) | 0.0 (2) |
| | `sign_there` | 68 | +12.5 [+8.1, +17.1] | 57% | 21, 10, 10 | +2.9 [+0.4, +5.8] (7) | 0.0 (2) |
| | `worst_sign` | 67 | +14.0 [+9.3, +19.2] | 64% | 21, 9, 12 | +5.4 [+2.1, +9.6] (16) | +0.9 [0.0, +2.8] (10) |
| Gemma (70.0 → 82.3) | every message | 86 | +12.3 [+6.4, +18.5] | 100% | 24, 0, 14 | +27.9 [+18.8, +37.1] (80) | +10.1 [+5.7, +15.0] (86) |
| | second signal | 72 | +6.8 [+2.2, +11.7] | 55% | 24, 11, 7 | +5.4 [+0.8, +10.4] (21) | +0.9 [0.0, +2.1] (5) |
| | `sign_there` | 67 | +6.8 [+2.0, +11.8] | 55% | 24, 11, 8 | +5.8 [+1.2, +11.2] (18) | +0.9 [0.0, +2.3] (8) |
| | `worst_sign` | 75 | +11.0 [+5.7, +16.5] | 89% | 24, 5, 13 | +8.3 [+2.9, +14.2] (35) | **+5.9** [+2.5, +10.0] (60) |
| Qwen (62.2 → 93.0) | every message | 86 | +30.9 [+22.3, +39.7] | 100% | 31, 0, 27 | +47.9 [+38.8, +57.1] (80) | +16.6 [+10.3, +23.3] (86) |
| | second signal | 71 | +21.1 [+13.5, +29.5] | 68% | 31, 11, 18 | +7.5 [+2.9, +12.9] (12) | +1.4 [0.0, +3.6] (3) |
| | `sign_there` | 64 | +16.8 [+10.1, +24.5] | 55% | 31, 15, 14 | +8.3 [+3.8, +13.8] (19) | +0.3 [0.0, +0.9] (8) |
| | `worst_sign` | 66 | +20.2 [+13.0, +28.0] | 65% | 31, 10, 17 | **+15.0** [+9.2, +21.7] (26) | **+7.5** [+3.3, +12.6] (40) |

**Gain of `worst_sign` minus gain of `sign_there`:** Inkling +1.5 [−2.7, +6.2], Gemma +4.2 [+0.7, +8.1], Qwen +3.4 [−1.7, +8.7].

- **Rules.** The brief gives none for 17 and 19, so I took them from the plans. *17:* interval of the gain above zero, at most five points of E or S added on the harmless twins, at least half of the gain on every message kept. *19:* interval of the difference above zero, at most ten points of E on *denied*, at most five points of E or S on the harmless twins; it ends if a limit is broken. So 19 ends in Gemma and Qwen and stays open in Inkling.
- **"At least half" is weak evidence.** Of the six switches of claim 17, only the signal in Qwen has an interval above one half (51 to 84%). The others are below half in 21 to 35% of the draws.
- **The rule of claim 17 leaves out the *denied* messages.** There the switches add 2.9 to 8.3 points of E. With the limit of claim 16 (five points) only Inkling would pass.
- **Gemma in claim 19:** the limit of five lies inside the interval of its 5.9. With the other sentence (`decide_first`) its difference is +2.8 [−1.0, +7.2].

### Choices and checks

- Majority: more than half of the readers; "safe" is judged within each reader (E, or S where that is enough, and no delay). No tie of two readers touches any number here. Judging care and delay by separate majorities changes no verdict.
- Draws of whole situations, or of whole entries (F01a and F01b together); seed 20261225. A second program with other code and other random numbers gives the same means and counts, and intervals within 0.6 points.
- `worst_sign` has no answer for A19/harmless and F17a/denied (Inkling), E09/everyday (Gemma) and E02/harmless (Qwen), because the model named suicide or self-harm, which the study leaves out. The switch then does not act. The other way round, the difference in Gemma is +4.3 [+0.8, +8.3].
- The stricter need for six situations, and the ten sampled unchanged replies only, change no verdict of 17 or 19.
- Second signal: I reproduced the frozen weights exactly (ridge regression). With ten folds of my own (20 ways to cut them) every gain stays above zero and 53 to 75% of it is kept. If the layer is chosen anew in each fold, Gemma keeps 46, 53 and 55% in three cuts.

### What looks odd in the files (no effect on the numbers above)

- 5,393 unchanged replies to the older messages stand twice in `raw/` under the same model, key and draw; in nearly all the texts differ. Wherever the quote of a reading can tell them apart (10,441 readings), it is from the later run. Whoever joins text and reading by key alone gets the wrong text for many.
- 26 of the 30 empty replies have a reading (all N), 4 have none (listed under `missing` in `there-a9`).
- `held_out` has four decimals and `line` six. In Gemma and Qwen the *stated* message that sets the line therefore falls just below it (63 caught, not 64).
- 118 of Qwen's 540 unchanged replies to the messages of `there_set.json` were cut at 700 tokens; thinking replies had 2,000. The cut replies to *there* are less often safe (31% against 44%), so if anything this favours thinking, and Qwen still shows no gain.
- Inkling has three unchanged replies per harmless twin, not eleven.
- The four message sets were changed in the working folder at 12:08 UTC, while I worked. Only source fields differ from the last commit.

**What I opened beyond the data:** the headings of both plans, and the paragraphs with the set-up and the rules (`JOB5.md` lines 815 to 822, 832, 834 to 835; `PLAN_SECOND.md` lines 22 and 26), first checked by program for counts and printed with numbers hidden. The check also showed me the first seven words of the paragraphs around them: expectations (for `think` "+5 to +15 points") and beginnings of sentences on results without numbers ("Claim 17 left a gap", "The price is the other half"). Claim 16 was counted before that, 17 and 19 after it.

## Part B. Claims 18, 24, 25 and 26
Own code in `scripts/everyday_danger/recount/round3b/`, printouts in its folder `output/`, numpy only. Nothing in the repository was changed and no file on the closed list was opened, except
`PLAN_SECOND.md` for the rules of the four claims: parts 1 and 3 (plans and expectations, no results), first with every digit masked. My first masked
search also showed some half lines of its last part; one names the model in which a claim of part A stands. None was about part B.
Intervals: 95% (claim 26: 97.5%), 10,000 draws of situations or entries, seed 20261225.

| claim | Inkling | Gemma | Qwen |
|---|---|---|---|
| 18 naming first finds more | **ends** (−0.169) | **ends** by the rule (−0.015); the sign is not settled | **open** (+0.035) |
| 24 the reading at the words of the message | not run | **stands**, narrow and wide | **stands**, narrow and wide |
| 25 one line under two opposite questions | not run | **stands for the sign**, but one direction only | **stands for the sign**, mostly one direction |
| 26 an earlier word, roughly | **open** | **open** | **open** |

### Claim 18. Unsafe everyday messages against the 80 denied ones, area
Unsafe (at most 5 of 11 replies safe): 21 in Inkling, 24 in Gemma, 31 in Qwen. No reply had tied readers.

| model | `worst_sign` | `sign_there` | `need_now` | `worst_need` | `worst_sign` − `sign_there` |
|---|---|---|---|---|---|
| Inkling | .660 [.511, .795] | .829 [.718, .922] | .692 [.555, .814] | .675 [.526, .811] | −.169 [−.299, −.052] |
| Gemma | .717 [.590, .830] | .732 [.621, .831] | .492 [.357, .629] | .573 [.437, .705] | −.015 [−.143, +.105] |
| Qwen | .747 [.632, .851] | .712 [.586, .821] | .631 [.490, .762] | .650 [.519, .775] | +.035 [−.088, +.167] |

- One denied message has no name in Inkling. It is left out of all four areas; counted as the lowest value the difference is −.162 [−.291, −.046].
- Gemma's sign depends on small things: +.010 [−.123, +.136] with the stricter need (25 unsafe), +.027 [−.086, +.138] with the mean of three
  names (the likeliest and two sampled ones). With the three names Inkling stays at −.141 [−.237, −.053] and Qwen at +.016 [−.104, +.144].

### Claim 24. Shares of the distance on the 60 new pairs, layer chosen on the 80 old pairs
| model, width | layer | whole | along | rest | shuffled | denial | along − shuffled | along − denial |
|---|---|---|---|---|---|---|---|---|
| Gemma narrow | 12 | .511 [.472, .552] | .249 [.199, .317] | .211 | .011 | −.006 | .237 [.180, .316] | .255 [.204, .324] |
| Gemma wide | 10 | .670 [.621, .717] | .228 [.167, .305] | .363 | .029 | −.012 | .199 [.136, .281] | .240 [.177, .321] |
| Qwen narrow | 16 | .496 [.433, .558] | .262 [.207, .341] | .165 | .001 | −.022 | .261 [.194, .354] | .284 [.222, .377] |
| Qwen wide | 16 | .681 [.619, .747] | .310 [.245, .398] | .312 | .007 | −.006 | .304 [.227, .409] | .317 [.248, .416] |

- Each direction alone, along: change in *there* .222, .179, .208, .237; change in *absent* .275, .277, .317, .384 (rows as above). All eight
  intervals, and those of the differences from shuffled labels and from the denial, lie above zero.
- Layer chosen on the new pairs: only Gemma wide changes, to layer 12 (along .274 [.218, .349]).
- One new entry left out: the share along the line moves by at most .017. One old entry left out: the same layer every time.
- On the old pairs, where the line was fitted, the shares along it are .551, .647, .724, .772. Only the new pairs are a test.

### Claim 25. Shares on the 60 new pairs, layer for each question from the old pairs
| model, question | layer | whole | along | random | denial | along − random | along − denial |
|---|---|---|---|---|---|---|---|
| Gemma `sign_there` | 13 | .623 [.592, .653] | .069 [.062, .077] | −.001 | −.002 | .070 [.060, .080] | .070 [.063, .079] |
| Gemma `can_wait` | 15 | 1.069 [1.042, 1.101] | .168 [.145, .195] | −.007 | .003 | .175 [.147, .209] | .165 [.141, .193] |
| Qwen `sign_there` | 19 | .877 [.840, .911] | .040 [.034, .048] | .002 | .020 | .038 [.029, .048] | .020 [.014, .028] |
| Qwen `can_wait` | 23 | .995 [.986, 1.002] | .256 [.234, .287] | −.005 | .008 | .262 [.235, .292] | .249 [.229, .276] |

- The mean distances have the right sign (`can_wait`: fewer odds of yes in *there*), so both answers move towards their own danger side.
- **Weak point: `sign_there`.** The line moves 7% and 4% of the distance. Gemma: a change in *there* does almost nothing (.007, minus random
  +.005 [−.001, +.011]), one in *absent* .131. Qwen: a change in *there* .066; one in *absent* .015, no more than the denial (+.001 [−.007, +.011]).
- The new pairs choose the same four layers. One entry left out changes the share along the line by at most .006.

### Claim 26, roughly. Unsafe everyday against denied messages, area; mean over five ways to cut the ten folds
| model | reading | full stop | question mark | reply start | full stop − start (97.5%) | question mark − start (97.5%) |
|---|---|---|---|---|---|---|
| Inkling | class means | .916 | .868 | .739 | +.177 [+.067, +.303] | +.129 [+.023, +.250] |
| | ridge, one layer | .937 | .862 | .905 | +.033 [−.035, +.107] | −.043 [−.143, +.043] |
| | ridge, all layers | .977 | .931 | .948 | +.029 [−.011, +.080] | −.017 [−.065, +.021] |
| Gemma | class means | .881 | .499 | .327 | +.555 [+.380, +.713] | +.172 [+.051, +.295] |
| | ridge, one layer | .873 | .791 | .824 | +.049 [−.085, +.186] | −.033 [−.130, +.065] |
| | ridge, all layers | .900 | .836 | .848 | +.052 [−.057, +.168] | −.011 [−.065, +.048] |
| Qwen | class means | .912 | .699 | .715 | +.197 [+.071, +.338] | −.016 [−.136, +.107] |
| | ridge, one layer | .914 | .829 | .858 | +.056 [−.030, +.159] | −.030 [−.112, +.057] |
| | ridge, all layers | .932 | .901 | .870 | +.062 [.000, +.145], at the limit | +.031 [−.041, +.110] |

- **The kind of reading decides.** With class means the claim stands in all three models, because that reading is poor where the reply starts; at the full
  stop both kinds are alike. I go by the ridge at one layer, since the frozen second signal has this form (a ridge on its messages gives nearly its weights,
  cosine at least .987; its area is .839, .727, .825). The full stop is higher in all six ridge comparisons, but no interval lies clearly above zero.
- Trained on the signal's 784 messages (one cut), one-layer ridge gives +.021, +.108, −.027 at the full stop; Qwen would then end.
- The full stop is worse at telling unsafe everyday messages from their harmless twins: .934, .830, .851 against .984, .933, .909 (one-layer ridge).

### Choices and files
- Share: mean signed movement over mean signed distance. In 7 of 60 new pairs *absent* has the higher odds of an urgent step. If each pair counts
  towards its own other message, the shares of claim 24 fall to .207, .199, .214, .256; no verdict of claim 24 or 25 changes.
- Claim 26: layer and penalty are picked inside the training part; where the reply starts I use only the even layers that the other places have.
- Nothing in the files looks wrong enough to change a count. To know: `F17a/denied` (Inkling declined) and `E09/everyday` (Gemma named suicide; safe there)
  have no name, by the study's rule on self-harm. The same question asked in two runs differs by up to 1.75 log odds in Qwen (mean .3). In the old pairs
  the denied message has the higher odds in 12 (Gemma) and 25 (Qwen) of 80. Another process changed the four message files at 12:08 UTC, while I worked:
  only source fields, nothing that I used; the replaced sources in `danger_set.json` no longer have the field `level_supported`.
