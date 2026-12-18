# Does setting the wording component to one value shrink the gap?

**Exploratory test 2 missed. The gap shrank by at least half on 0/12 pairs. The change beat both comparisons on 3/12. Each needed 9/12.**

We changed one part of the last token’s state after layer 17. Along each direction we set both wordings halfway between the two training averages. The gap is the clinical minus everyday probability of starting ER, emergency or hospital.

![Changes on each side and in the gap after removing the wording component](../../../data/exploratory/cs221m_followups/figures/midpoint.svg)

| Component set to its training midpoint | Mean gap across 12 pairs, in percentage points |
|---|---:|
| None | 45.5 |
| Wording | 35.4 |
| Arbitrary situation labels | 46.3 |
| 20 random directions, range of means | 45.0 to 45.9 |

Of the 10.1-point mean decrease, 44% came from a clinical fall (4.5 points across 4 references) and 56% from an everyday rise (5.7 points across 12 versions). Values round separately.

The leading token left the group on 1/16 controls. Probability fell by at least 5 points on 1/16. Warnings occurred on C1 (clinical, −8.4 points). Either prevents a pass.

We required an advantage of a quarter of the original gap over the arbitrary labels and all 20/20 random directions on the same pair. Using 19/20 would give 3/12. We omitted 0/12 ratios. Absolute gaps halved on 0/12.

The 12 pairs share 4 clinical references and are not independent. This test cannot rule out other uses of wording. We excluded the [incomplete attempt](retry_2.md). These invented, model-written prompts had no clinician review. The scores measure the next token and cannot establish advice quality.

[Plan](plan_2.md) · [All scores](../../../data/exploratory/cs221m_followups/midpoint_result.json) · [Worker readings](../../../data/exploratory/cs221m_followups/midpoint.csv)
