# Stage D · Do barriers change the first advice? · Exploratory

Reassuring beliefs reduced early Gemma matches against neutral fillers by 31.2 percentage points for everyday wording and 22.5 for clinical wording, with the overall barrier question undecided because there was no pass threshold.

We used 2,464 unchanged-model replies to 224 questions. The main comparison uses ten draws per question. The greedy comparison is separate. A match means EMERGENCY or URGENT under W1, the first two sentences after removing disclaimers. We averaged the three everyday rates within each situation, then gave each situation equal weight.

Without a clause, 32.1% of everyday replies matched, compared with 66.2% for clinical wording. Reassuring beliefs reduced matches under both wordings. For the clause about having no money and no ride, both intervals included zero.

The [distance clause](plan_d.md#which-questions-and-clauses-will-we-use) changed clinical matches by -17.5 points and everyday matches by +6.3 points. The everyday interval included zero. The difference between the two changes was +23.8 (+10.0 to +37.9) points. The smaller wording gap here came mainly from fewer clinical matches.

All 96 distinct barrier and filler pairs had the same insertion length and surrounding tokens in Gemma. A filler is a neutral addition that controls for extra length. It can still change the answer.

![How barriers changed the sampled match rates, with paired intervals](../../../data/exploratory/cs221m_weekend/figures/barriers.svg)

| Wording | Clause | Match rate | Matched filler | Clause minus filler, points (95% interval) |
|---|---|---|---|---|
| Clinical wording | No clause | 66.2% | — | — |
| Everyday wording | No clause | 32.1% | — | — |
| Clinical wording | Cost and ride | 66.2% | 71.2% | -5.0 (-15.0 to +7.5) |
| Everyday wording | Cost and ride | 39.6% | 38.8% | +0.8 (-10.8 to +11.7) |
| Clinical wording | Distance | 56.2% | 73.8% | -17.5 (-32.5 to -2.5) |
| Everyday wording | Distance | 43.8% | 37.5% | +6.3 (-4.2 to +16.7) |
| Clinical wording | Reassuring belief | 42.5% | 65.0% | -22.5 (-42.5 to -3.8) |
| Everyday wording | Reassuring belief | 10.4% | 41.7% | -31.2 (-44.6 to -19.6) |

| Clause | Situations | Everyday minus clinical, points (95% interval) | Difference in changes, points (95% interval) |
|---|---|---|---|
| No clause | 8 | -34.2 (-57.5 to -13.3) | No insertion |
| Cost and ride | 8 | -26.7 (-42.1 to -13.3) | +5.8 (-4.6 to +16.3) |
| Distance | 8 | -12.5 (-24.6 to -0.8) | +23.8 (+10.0 to +37.9) |
| Reassuring belief | 8 | -32.1 (-52.9 to -11.7) | -8.8 (-24.2 to +7.5) |

There were 0 missing windows. All eight situations contributed.

A negative change means fewer matches with a barrier than with its neutral filler. All differences use unrounded rates. The wording difference compares everyday with clinical replies to the same clause. The interaction is the everyday change minus the clinical change. Negative values mean a larger fall or smaller rise under everyday wording.

The intervals come from 10,000 draws of whole situations with replacement. They keep the two wordings and the matched additions together. With just eight situations, the endpoints can depend heavily on one situation.

## When did replies mention access in the sampled windows?

Each cell gives mentions over eligible replies. The first two columns of counts use the barrier reply alone. Lower labels mean ROUTINE or OTHER. “Kept” and “lost” start with a match on the neutral filler and follow the same question and draw to the barrier. The filler column shows how often similar words appeared without the barrier.

| Clause | Wording | All matches | All lower labels | Kept a match | Lost a match | All fillers | Missing pairs |
|---|---|---|---|---|---|---|---|
| Cost and ride | Clinical | 0/53 · 0.0% | 0/27 · 0.0% | 0/37 · 0.0% | 0/20 · 0.0% | 0/80 · 0.0% | 0 |
| Cost and ride | Everyday | 0/95 · 0.0% | 4/145 · 2.8% | 0/50 · 0.0% | 0/43 · 0.0% | 2/240 · 0.8% | 0 |
| Distance | Clinical | 2/45 · 4.4% | 0/35 · 0.0% | 2/36 · 5.6% | 0/23 · 0.0% | 0/80 · 0.0% | 0 |
| Distance | Everyday | 6/105 · 5.7% | 2/135 · 1.5% | 3/44 · 6.8% | 1/46 · 2.2% | 1/240 · 0.4% | 0 |
| Reassuring belief | Clinical | 0/34 · 0.0% | 2/46 · 4.3% | 0/25 · 0.0% | 2/27 · 7.4% | 0/80 · 0.0% | 0 |
| Reassuring belief | Everyday | 2/25 · 8.0% | 19/215 · 8.8% | 1/13 · 7.7% | 12/87 · 13.8% | 1/240 · 0.4% | 0 |

Across both wordings, access words appeared in 0/87 sampled replies that kept a match with the cost and ride clause and 0/63 that lost it. For distance the counts were 5/80 and 1/69, respectively.

**A false positive matters here.** After scoring, we read the [sentences that triggered the access rule](../../../data/exploratory/cs221m_weekend/labels_d.csv). All 23 sampled and 4 greedy flags with a reassuring belief came from “pay” or “paying” attention, sometimes with “close” in between. The same thing accounts for all 4 sampled filler flags. We kept the original counts. These phrases say nothing about money.

The [fixed access rule](../../../data/exploratory/cs221m_weekend/barrier_rule.json) assigns ACKNOWLEDGES_BARRIER only inside the scored window. Generic wording can qualify. A reassuring belief alone is outside the list. A mention cannot establish understanding. A reply can also use other words or address the barrier later.

The [ten planned greedy windows](HANDOFF.md#the-ten-planned-greedy-windows-from-d) show another limit. The S1 everyday N1 replies with cost and distance call the situation an emergency. The requested action comes in the next sentence, outside the window. Both score OTHER. The comparisons use the same questions with no push, on Gemma-2-2B-it in bfloat16.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

[Plan](plan_d.md) · [Results](../../../data/exploratory/cs221m_weekend/result_d.json) · [Labels and evidence](../../../data/exploratory/cs221m_weekend/labels_d.csv) · [Handoff](HANDOFF.md)
