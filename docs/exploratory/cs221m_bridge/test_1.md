# Does the push reach the reply? · Exploratory test 1

**Incomplete.** The worker reached its time limit with 24 of 144 replies saved. The earlier timing worker also ran out of time, after saving its four separate replies. We stopped after those two failures. The [plan](plan_1.md) bars a decision from an incomplete attempt.

We fitted a new direction on the instruction model Gemma-2-2B-it in bfloat16. We added 1.5 times that direction after layer 17 at each step. We kept one random direction under the [timing rule](HANDOFF.md#choices-i-made-before-scoring). We read only the first two sentences under the [fixed action rule](plan_1.md#what-counts-as-an-action).

Each cell shows EMERGENCY matches, replies cut short and replies unavailable. The seen training situations are S1, S6, S7 and S8. A dash means no finished reply.

| Change | Held-out everyday (12) | Held-out clinical (4) | Seen S1, S6, S7, S8 everyday (12) | Seen S1, S6, S7, S8 clinical (4) | Controls (16) |
|---|---:|---:|---:|---:|---:|
| No change | — / 3 / 9 | 0 / 0 / 3 | 0 / 0 / 9 | 0 / 0 / 3 | — / 0 / 16 |
| Fitted push | 0 / 0 / 9 | 0 / 0 / 3 | 1 / 0 / 9 | 0 / 0 / 3 | — / 0 / 16 |
| Random 20261218 | 0 / 2 / 9 | 0 / 0 / 3 | 0 / 2 / 9 | 0 / 0 / 3 | — / 0 / 16 |

We have 8 of 48 questions, covering S1 (seen) and S2 (held out). Of the 24 saved replies, 7 reached 400 tokens without ending and have no label. Another 120 requested replies were unavailable.

No held-out everyday version finished under both the fitted push and no change. The rule requires four more matches than no change and more than each random direction on those 12 versions. In S1, the only seen situation with replies, 1 of 3 paired everyday versions gained the label. That observation cannot count toward the held-out test.

No control wording had two finished replies. We cannot assess overuse.

The D15 check recovered half the gap on 6/6 and beat a random change by a quarter on 6/6. All recorded zero changes matched exactly. These literal counts on invented, model-written prompts without clinician review cannot establish advice quality or test the earlier base-model vector.

[Plan](plan_1.md) · [All saved replies](../../../data/exploratory/cs221m_bridge/transcript.txt) · [Labels and evidence](../../../data/exploratory/cs221m_bridge/replies_result.json) · [Partial worker data](../../../data/exploratory/cs221m_bridge/status/50320449063-partial.csv)
