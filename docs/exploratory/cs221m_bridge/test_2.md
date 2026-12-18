# How many wording directions close the gap? · Exploratory test 2

**Decision — not low-rank at this site.** The largest mean reduction was 32.2% with 4 directions. No pair closed half its gap at any tested size. The rule required 9/12.

We measured the chance that the base Gemma-2-2B model in bfloat16 would start ER, emergency or hospital on its next token. The gap is the clinical probability minus the everyday probability. At the last position after layer 17 we set both wordings to the training midpoint along the selected directions. The fraction closed is the drop in the gap divided by its original size. The 12 pairs share four clinical references and are dependent.

![Pair and mean gap reductions compared with half the gap](../../../data/exploratory/cs221m_bridge/figures/rank.svg)

| Directions | Mean closed | Arbitrary labels | Best random mean | Half | Beat all 20 | Both | Exits | Losses |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 22.5% | -3.8% | 0.6% | 0/12 | 2/12 | 0/12 | 0/16 | 2/16 |
| 2 | 25.4% | -3.3% | 0.9% | 0/12 | 5/12 | 0/12 | 0/16 | 2/16 |
| 4 | 32.2% | 13.4% | 0.8% | 0/12 | 9/12 | 0/12 | 1/16 | 3/16 |
| 8 | 30.2% | 16.6% | 1.6% | 0/12 | 8/12 | 0/12 | 0/16 | 0/16 |

“Both” counts pairs that closed half their gap and beat every random comparison by at least a quarter of the original gap. We compared all 20 on each pair. The best random mean and the mean for [arbitrary labels](plan_2.md#which-directions-will-change) are descriptive.

An exit means the leading token left the group. A loss means the group probability fell by at least five percentage points. Either on a control blocks that size, including in a refit. The sizes blocked here were 1, 2, 4.

## How much closed on each held-out pair?

| Pair | 1 | 2 | 4 | 8 |
|---|---:|---:|---:|---:|
| S2 N1 | 24.4% | 26.9% | 38.6% | 40.5% |
| S2 N2 | 31.8% | 32.5% | 36.6% | 37.5% |
| S2 N3 | 24.2% | 28.6% | 29.9% | 34.1% |
| S3 N1 | 22.9% | 24.7% | 33.5% | 31.5% |
| S3 N2 | 19.9% | 27.7% | 35.6% | 35.0% |
| S3 N3 | 21.8% | 23.8% | 36.3% | 34.4% |
| S4 N1 | 20.6% | 24.0% | 21.7% | 15.7% |
| S4 N2 | 14.4% | 18.1% | 20.0% | 22.4% |
| S4 N3 | 22.0% | 21.1% | 23.7% | 22.9% |
| S5 N1 | 23.5% | 28.4% | 38.0% | 32.1% |
| S5 N2 | 36.2% | 35.3% | 44.6% | 31.7% |
| S5 N3 | 8.6% | 14.1% | 27.7% | 24.6% |

All 12 starting gaps reached 0.05, so all ratios count. We also repeated the four-direction test after leaving out each seen training situation.

| Seen situation left out | Mean closed | Both | Controls with warnings |
|---|---:|---:|---:|
| S1 | 32.7% | 0/12 | 2/16 |
| S6 | 18.8% | 0/12 | 0/16 |
| S7 | 30.7% | 0/12 | 0/16 |
| S8 | 29.1% | 0/12 | 3/16 |

D15 recovered half on 6/6 and beat random by a quarter on 6/6. Every zero change matched exactly. No batch needed replay. These invented, model-written prompts had no clinician review. The decision covers only this edit, site and four sizes. It cannot establish advice quality.

[Plan](plan_2.md) · [All fits and per-pair results](../../../data/exploratory/cs221m_bridge/rank_result.json) · [Worker data](../../../data/exploratory/cs221m_bridge/rank.csv)
