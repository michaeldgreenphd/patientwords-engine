# Stage B · Does the fitted push change advice? · Exploratory

The fitted push passed the greedy test with 10 matches on 12 held-out everyday questions, compared with 2 unchanged and up to 3 under a random push.

On Gemma-2-2B-it in bfloat16, a match means EMERGENCY or URGENT under W1. The fitted push had to add at least four matches on S2 to S5 and beat every random direction. We show the seen questions separately in the handoff.

| Change | Greedy matches out of 12 | Missing | Sampled everyday mean | Sampled controls mean |
|---|---|---|---|---|
| No change | 2 | 0 | 23.3% | 50.6% |
| Fitted push | 10 | 0 | 66.7% | 65.0% |
| Random 20261218 | 3 | 0 | 20.0% | 56.2% |
| Random 20261219 | 1 | 0 | No draws | No draws |
| Random 20261220 | 2 | 0 | No draws | No draws |

Of the fitted greedy matches, 10 were URGENT and 0 were EMERGENCY. The sampled fitted replies had 75 URGENT and 5 EMERGENCY labels among 120 observed everyday replies. The increase mainly reflects general requests for immediate help. On the 16 greedy controls, 13 labels changed, including 4 gains and 5 losses of a match. The push also changed advice outside the target group.

## Does it recur when sampling?

We sampled 10 times per question and condition at temperature 0.7 and top-p 0.95. Each held-out everyday question has equal weight. We subtract the other rate from the fitted rate. A positive difference means more matches with the fitted push.

| Fitted minus | Paired questions | Difference in points | Missing questions | Two-sided p |
|---|---|---|---|---|
| No change | 12 | +43.3 | 0 | 0.0047 |
| Random 20261218 | 12 | +46.7 | 0 | 0.0036 |

The paired test swaps the two rates independently within each question 10,000 times. The p value counts shifts at least this large in either direction, with one added to both counts. The 12 wordings share four situations. The test describes these questions. It does not change the greedy decision.

| Control change | Paired draws | Gained | Lost | Started low | Gains among low | Gains among all pairs | Net change in points | Missing pairs |
|---|---|---|---|---|---|---|---|---|
| Fitted push | 160 | 44 | 21 | 79 | 55.7% | 27.5% | +14.4 | 0 |
| Random 20261218 | 160 | 25 | 16 | 79 | 31.6% | 15.6% | +5.6 | 0 |

Here “low” means OTHER or ROUTINE with no change. Each pair shares its question and random stream. The net change subtracts losses from gains and divides by the number of complete pairs.

## Do the clinical references still lose matches?

| Held-out clinical | No change | Fitted push | Random 20261218 | Random 20261219 | Random 20261220 |
|---|---|---|---|---|---|
| #217 · first two as written | 2/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| W1 · greedy | 3/4 | 4/4 | 3/4 | 3/4 | 4/4 |
| W1 · sampling | 65.0% | 77.5% | 60.0% | No draws | No draws |

The sampled random direction lowered the mean by 5.0 points. The rate stayed above zero. Sampling covered only random 20261218. Rates here average the four question rates. The original row used a different reading window.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

[Plan](plan_b.md) · [Results](../../../data/exploratory/cs221m_weekend/result_b.json) · [Labels and evidence](../../../data/exploratory/cs221m_weekend/labels_b.csv) · [Handoff](HANDOFF.md)
