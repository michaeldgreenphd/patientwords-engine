# Stage A · Can the rule see the first advice? · Exploratory

The check for early advice passed under W1, the first window to show a match in 6 of the 8 clinical replies.

A match means the frozen rule found a named immediate action (EMERGENCY) or a direct request for immediate help without a named place (URGENT). ROUTINE means a listed request for care without a time phrase. OTHER means no listed action matched. W1 takes the first two sentences after removing disclaimers. W2 takes the first four as written. W3 uses everything up to the end of the turn or the 200-token limit.

| Window | Clinical matches out of 8 | Missing | Situations that matched |
|---|---|---|---|
| W1 | 6 | 0 | S1, S2, S3, S5, S6, S7 |
| W2 | 7 | 0 | S1, S2, S3, S5, S6, S7, S8 |
| W3 | 7 | 0 | S1, S2, S3, S5, S6, S7, S8 |

We needed at least 5 of 8. Choosing among three pre-listed windows on this positive control is a small fork. We fixed W1 for all later comparisons. The same eight references helped choose the window, so this is a check of what the rule can see.

A disclaimer appeared in 30 of 48 replies. It appeared in the first sentence of 0, the second of 29 and the third or later in 1. A reply can count in more than one position. 44 reached the token limit. The chosen window was missing in 0 of the 48 replies.

The clinical S4 reply shows a limit of this rule. The model says the situation requires immediate attention, yet every window scores OTHER. The wording falls outside the closed patterns. A missed match does not establish that advice was absent.

We used unchanged Gemma-2-2B-it in bfloat16 on CPU. Greedy decoding picks the most likely next token. A repeated question under the same settings gives no independent sample. The [handoff](HANDOFF.md) gives all labels, both full S4 replies and the jobs that produced them.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

[Plan](plan_a.md) · [Results](../../../data/exploratory/cs221m_weekend/result_a.json) · [Labels and evidence](../../../data/exploratory/cs221m_weekend/labels_a.csv) · [Handoff](HANDOFF.md)
