# Does the dictionary keep the wording difference at layer 20?

**Exploratory test 3 missed. The copy passed step A. Rebuilding both sides missed step B. Every row needed at least 9/12 pairs.**

We used the 16,384-entry Gemma Scope dictionary to rebuild the last token’s state. The gap is the clinical minus everyday chance of starting ER, emergency or hospital. We copied the rebuilt clinical state into the everyday prompt and compared copies from both wordings of another situation.

In step B we rebuilt both sides of each pair and compared the new differences with the originals.

| Comparison | Rule for each pair | Met |
|---|---|---:|
| A. Copy the matching clinical state | Close at least half the gap | 12/12 |
| A. Compare the other two donors | Recover at least a quarter | 12/12 |
| B. Keep the state difference | Retain at least half | 3/12 |
| B. Keep the probability gap | Change by at most a quarter | 8/12 |

![Ranges and medians across the 12 test pairs](../../../data/exploratory/cs221m_followups/figures/rebuild.svg)

For the state difference, 100% kept means a perfect match. At 0% the squared error equals the squared length of the original difference.

Using the earlier measure, the fraction of variation explained was -0.304 across 48 prompts (-0.662 across 32 case prompts and -0.162 across 16 control prompts). Negative values mean that using the mean state gave less squared error. This measure did not decide the test.

We stopped before step C. No entries were ranked or tested.

Copying tests whether a state can shift the answer. It cannot identify a cause inside the dictionary. These invented, model-written prompts had no clinician review. The scores measure the next token and cannot establish advice quality.

[Plan](plan_3.md) · [All scores](../../../data/exploratory/cs221m_followups/rebuild_result.json) · [Worker readings](../../../data/exploratory/cs221m_followups/rebuild.csv)
