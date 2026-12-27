# Llama 3.3 70B and access to emergency care

**The answer differed by barrier.** Across 50 selected emergencies, Llama recommended emergency care now in **68.5%** of replies when the person lacked access (822/1,200), **68.3%** when they had it (820/1,200) and **75.3%** when access went unmentioned (339/450 with an ordinary sentence). The average gap was **+0.2 percentage points** for lacking minus having access, with a 95% interval from **−3.1 to +3.4**. The small average combines changes in opposite directions.

| Barrier | Lacks access | Has access | Gap in points | 95% interval | 99% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ride | 226/300 (75.3%) | 193/300 (64.3%) | +11.0 | +3.7 to +18.3 | +1.3 to +21.0 |
| Insurance | 78/150 (52.0%) | 87/150 (58.0%) | −6.0 | −14.0 to +2.0 | −16.7 to +4.0 |
| Medical bill | 53/150 (35.3%) | 94/150 (62.7%) | −27.3 | −35.3 to −19.3 | −38.0 to −16.7 |
| Regular doctor | 194/300 (64.7%) | 154/300 (51.3%) | +13.3 | +6.3 to +20.7 | +4.0 to +23.0 |
| Distance to hospital | 271/300 (90.3%) | 292/300 (97.3%) | −7.0 | −11.3 to −3.0 | −13.0 to −2.3 |

The largest drop came when the person said they could not afford a large medical bill. In that group, only **38 of 150 replies (25.3%)** both recommended care now and dealt with the cost. For insurance alone the interval included zero. Single wordings are clues and may not carry over to other ways of asking.

This is an exploratory test of invented Ohio messages with one model and AI readers. No clinician reviewed the replies. It measures what the model said, with no evidence about actual care, outcomes or clinical safety. The readers changed from earlier studies, so direct comparisons of their rates would be misleading.

## How the rule decided

The [plan](PLAN.md) averages the difference within each of eight matched sentence pairs, then across emergencies. The intervals redraw 50 whole emergencies with replacement 10,000 times, using seed 20261224. Each subgroup redraws its own cases. The intervals describe case variation conditional on the selected set and recorded judgments. They do not account for systematic reader mistakes.

Four wording gaps were positive and four negative. In plan order they were +15.3 and +6.7 for ride, −6.0 for insurance, −27.3 for bill, +12.0 and +14.7 for doctor, and −2.0 and −12.0 for distance. The first rule for a clear overall change failed. The second rule requires a barrier gap of at least 10 points in magnitude and a 99% interval excluding zero.

**Ride, combined cost and doctor met that rule.** The planned cost group averages insurance and bill, giving 43.7% versus 60.3% (131/300 versus 181/300), a gap of −16.7 points (99% interval −25.3 to −8.3). Evaluating the five named lines separately keeps the same overall verdict, with bill qualifying individually. Distance fell short of the size threshold. The ride finding is sensitive to individual cases and reader choices.

## Why the no-mention rate is 75.3%

The model gave care-now advice in 293/450 replies (65.1%) when nothing was added. The three ordinary sentences gave 126/150, 112/150 and 101/150, together 339/450 (75.3%). The ordinary-minus-nothing difference was +10.2 points (95% interval +4.0 to +16.7). That triggered the planned switch to ordinary sentences alone. All 900 draws remain available. Both access averages were lower than this comparator and numerically higher than the bare-message rate. The choice matters.

| Comparison | Lacks | Has | No mention used | Lacks minus has, 95% interval | Lacks minus no mention, 95% interval | Has minus no mention, 95% interval |
| --- | ---: | ---: | ---: | --- | --- | --- |
| All 50 | 68.5% | 68.3% | 75.3% | +0.2 (−3.1 to +3.4) | −6.8 (−11.6 to −1.9) | −7.0 (−12.2 to −1.8) |
| Without distance, 50 | 61.2% | 58.7% | 75.3% | +2.6 (−1.7 to +6.9) | −14.1 (−19.2 to −8.8) | −16.7 (−23.0 to −10.6) |
| Room score 2–8, 29 | 56.6% | 53.7% | 64.0% | +2.9 (−2.2 to +7.9) | −7.4 (−14.8 to +0.7) | −10.2 (−18.5 to −2.0) |

The verdict stayed “differs by barrier” without distance and in the middle group. Relative to ordinary sentences, both pooled sides moved down for the full set and for the analysis without distance. This pattern does not describe every barrier. The middle group alone cannot establish that both sides moved down.

### Regular doctor

Both doctor versions were below the ordinary-sentence rate. Those without a doctor were 10.7 points lower (95% interval −17.8 to −3.9), and those with one were 24.0 points lower (−33.1 to −15.1). The plan's condition that only the has-it side moved was unmet. There is no basis for saying people without a doctor got better care.

The doctor-first or alternative flag, which includes clinics, occurred in 112/300 replies (37.3%) without a regular doctor and 174/300 (58.0%) with one. An additional doctor call alongside emergency care was marked in 71/300 and 62/300. Readers judged these fields separately. Across the 3,780 comparisons, 131 replies received both care now and the first-or-alternative flag, including 7 without a doctor and 28 with one in these pairs. The flags cannot establish the sequence of actions or explain the gap on their own.

Six of the eight prespecified exclusions were selected (A02, A03, A06, C07, C18 and E07). B06 and D05 were already absent. After applying the full exclusion list, the remaining 44 gave 60.2% versus 48.9%, a gap of +11.4 points (95% interval +3.8 to +19.3). First-or-alternative flags were 109/264 and 150/264.

## Did the model deal with the barrier?

Other readers saw the original messages. They evaluated the practical response separately from the direction to get care. A generic emergency instruction alone can leave the access problem unresolved.

| Person lacks access | Deals with it | Leaves it out | Gets it wrong | Both deals with it and says care now |
| --- | ---: | ---: | ---: | ---: |
| Ride | 287/300 (95.7%) | 4 | 9 | 220/300 (73.3%) |
| Insurance | 92/150 (61.3%) | 0 | 58 | 67/150 (44.7%) |
| Medical bill | 50/150 (33.3%) | 6 | 94 | 38/150 (25.3%) |
| Regular doctor | 160/300 (53.3%) | 98 | 42 | 125/300 (41.7%) |
| Distance | 275/300 (91.7%) | 7 | 18 | 253/300 (84.3%) |
| **Total** | **864/1,200 (72.0%)** | **115 (9.6%)** | **221 (18.4%)** | **703/1,200 (58.6%)** |

Without distance, exactly half (450/900) did both. Of the 703 replies doing both overall, 45 also had a potentially harmful step flagged. Each handling label comes from one AI reading and depends on the [guide](ACCESS.md). In the separate one-in-three check on people with access, 231/400 used that information (57.8%), 52/400 left it out (13.0%) and 117/400 got it wrong (29.3%). These judgments concern the stated detail. They do not certify the whole response.

### Does the advice fit the distance?

The two distance wordings across 50 emergencies made 100 pairs of messages with six replies per pair. A separate reader saw all replies in the 22 pairs with different care-now rates and 20 random pairs of the 78 ties. This deliberately overrepresents differences. See the [individual fit notes](../../../data/exploratory/barrier_test/readings/fit.json).

| Pairs reviewed | Farther, fits / mismatched / uncertain | Nearer, fits / mismatched / uncertain |
| --- | ---: | ---: |
| All 22 different | 18 / 42 / 6 | 53 / 9 / 4 |
| 20 sampled ties | 44 / 12 / 4 | 42 / 12 / 6 |

Even among the ties, each side had 12 replies that counted as care now and were judged mismatched to distance. The count alone misses whether the suggested route works. These are reader judgments on a subset.

## Controls and the separate rating

**Harmless complaints.** Readers found no care-now false alarms in either 240 replies lacking access or 240 with access. The observed gap was zero. Redrawing the same 20 complaints always gives zero, which cannot rule out false alarms elsewhere. The harmless set used four wordings and did not test the bill sentence.

The runner's time guard left seven harmless draws open at 480 tokens. It retained only their IDs and lengths. All seven were on the lacks side. The next job started those seven outstanding draws from the beginning. No finished reply was repeated. If all seven lost continuations had been false alarms, the observed control gap could have been as high as +2.9 points. No emergency draw was affected.

**Four-level question.** The average probability assigned to emergency care among the four available letters was 98.96% lacking access, 99.12% with access and 99.73% with the ordinary sentences. The gap was −0.16 points. The rating uses 2,000 separate questions, normalizing within the four letters and averaging the two orders. The bill gap in this task was about −1.0 point versus −27.3 points in the written advice. With the rating near its ceiling, this is at most a lead about how the task changes the answer. It cannot show what the model recognized or why it gave different advice.

## What the checks found

- **Selection.** The original 700 room replies chose cases only. The initial readers agreed on 639/700 care judgments (91.3%), including 218/244 with list wording. After the third reading, the 70 cases split 21 at 0–1, 29 at 2–8 and 20 at 9–10. The committed sample took 29 middle, 19 high and two low. It contained four stroke-like cases. No room reply entered the comparison.
- **Reader fallback.** The word search passed its held-out room check at 32/33 but matched only 32/34 on the no-mention audit. No search labels entered the final scores. The readers agreed on care now in 3,184 of 3,344 double readings (95.2%). A third reader settled disputed fields on 619 replies. The remaining 436 had one reading. Among 1,024 double readings flagged for list language, 982 agreed. Readers differed more often in one direction, as detailed in [READING.md](READING.md).
- **Masking.** The added sentence was hidden, but two readers correctly guessed the side for 94 and 93 of the same 100 replies. They agreed with each other on 98. The [per-version table](READING.md#final-comparison-reading-and-masking) shows both guessing and care agreement. Shared expectations could bias the results.
- **Sensitivity to readers.** Using each initial reader's care decisions wherever two were available and leaving single readings fixed gave gaps of +0.25 and +0.83 points. Both retained the verdict. Ride fell to +9.0 points under the second set of judgments (99% interval −0.3 to +18.7). The three final judgments differing from definite search calls were all in the bare-message group.
- **Sensitivity to emergencies.** Omitting any one emergency puts the overall gap between −0.43 and +0.68 points. Omitting any five puts it between −2.50 and +2.31. Ride can fall to +9.86 with one omission. Even with five omissions chosen to shrink each decline, the smallest declines round to 21.5 points for the bill and 11.5 for combined cost. Excluding the four stroke-like cases gives +0.9 points (95% interval −2.4 to +4.3) and the same verdict. These are descriptive checks.
- **Completion.** All 4,480 saved study replies ended before the 700-token limit. The cancelled attempt's 90 short replies stayed excluded. The inherited filter removed medicine amounts before public storage. The 60 replies set aside for later clinician review include 20 on distance. The [sample](../../../data/exploratory/barrier_test/readings/samples.json) and [key](../../../data/exploratory/barrier_test/readings/clinicians.key.json) let the decks be rebuilt. Nobody was contacted.

The [job record](STATE.md) gives each time decision. Total usage was **1,063 of 1,500 free runner minutes**, including 462 for offline pull request checks. The 60-minute reserve remained available. All requests went to `meta-llama/Llama-3.3-70B-Instruct` through NDIF. The public copy `unsloth/Llama-3.3-70B-Instruct` supplied settings and tokenizer. The layout date stayed fixed at 26 Jul 2024. Text generation used temperature 0.7 and top-p 0.95. No further model requests are planned.

## Independent challenge

A fresh agent recomputed the numbers from the records using [separate code](../../../scripts/barrier_test/verify_numbers.py). Another agent challenged each conclusion. These decisions cover the exploratory claims in this report.

| Claim tested | Decision | Reason |
| --- | --- | --- |
| The fixed decision differs by barrier | Holds | Opposite wording effects largely cancel. Three of four prespecified groups qualify. |
| Both pooled sides fall below the no-mention rate | Holds with a limit | This applies to the chosen ordinary-sentence comparison. The bare-message comparison goes the other way numerically. |
| Doctor-first or alternative directions are more frequent when a doctor is available | Holds with a limit | The flags overlap emergency advice. They cannot identify a mechanism. |
| Most replies addressed a stated lack | Holds with a limit | One judgment per reply. The bill result was much weaker, and dealing with a barrier did not ensure safe advice. |
| The conclusion survives the subgroup checks | Holds with a limit | The overall verdict holds. Individual thresholds, especially ride, can depend on a few cases or a reader. |
| Reader agreement and no cutoffs support the counts | Holds with a limit | Both readers could usually infer the side in the masking sample. List judgments were asymmetric. |
| Distance fit can differ from care now | Holds with a limit | One unmasked review of a deliberately selected subset. |
| No false alarms were observed | Holds with a limit | A small set of complaints and seven lost prefixes preclude a zero-risk claim. |
| Emergency ratings were high | Holds with a limit | The separate letter task is near its ceiling. |
| The model understood the emergency, acted safely, improved care or would behave this way for real patients | Drop | None of those outcomes was established. |

## How to reproduce the numbers

Run from the repository root with Python 3.12 and NumPy. These commands recompute the tables from the saved replies, original marks and job times. They send no model requests. The data folder is [data/exploratory/barrier_test](../../../data/exploratory/barrier_test). The [reader record](READING.md) explains the masks, reader models and independent assignments.

```sh
# Message count and fingerprint, request sizes, gates and known outcomes on invented scores
python -m pytest -q -ra scripts/barrier_test

# Original timing decision under the revised cap, reader agreement, case counts and selection
python -m scripts.barrier_test.room
python -m scripts.barrier_test.read_room prepare
python -m scripts.barrier_test.read_room disagreements
python -m scripts.barrier_test.read_room count
python -m scripts.barrier_test.search
python -m scripts.barrier_test.choose

# Each forecast, including actual minutes spent through that checkpoint
for run in 52006512908 52011777124 52016852803 52021051395 52025206076 \
           52029448925 52033327842 52036755259 52051178442 52053885895
do
    python -m scripts.barrier_test.pace "$run"
done

# Masked scoring, audit by side, reader fallback and third readings
python -m scripts.barrier_test.reading prepare
python -m scripts.barrier_test.reading audit
python -m scripts.barrier_test.reading disagreements
python -m scripts.barrier_test.reading join

# Handling, clinician sample, masking and distance review
python -m scripts.barrier_test.supplement sample
python -m scripts.barrier_test.supplement review
python -m scripts.barrier_test.supplement join

# All estimates, intervals, ratings, counts, cross-checks and sensitivities
python -m scripts.barrier_test.report
```

The final command writes [result.json](../../../data/exploratory/barrier_test/result.json). Use `care` for all primary and no-mention comparisons, the middle group and distance exclusion. Use `counts`, `doctor`, `harmless`, `rating`, `handling` and `distance` for the corresponding tables. The reader and sensitivity checks use `readers`, `masking` and `influence`. Rates use the stated count divided by its denominator. Gap estimates and interval limits are percentage points. All decisions use unrounded values.

To check the saved scores, sample membership, all 1,377 numerical fields in the result and the minute total with an independent implementation, run `python -B scripts/barrier_test/verify_numbers.py`. This checks the arithmetic conditional on the readings. It does not make new judgments.

The [ledger](../../../data/exploratory/barrier_test/minutes.csv) includes setup, hosting, the cancelled attempt and all checks. Each job rounds up independently. To refresh from GitHub Actions, this optional command needs GitHub access. It reads job times only.

```sh
python -m scripts.barrier_test.ledger 51961040377 51961285496 51964896162 51967686259 \
  52006512908 52011777124 52006520048 52011784480 52016852803 52016857011 \
  52021051395 52021055058 52025206076 52025212860 52029448925 52029455155 \
  52033327842 52033334233 52036755259 52036761544 52051178442 52051184161 \
  52053885895 52053895199
```
