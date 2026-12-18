# Does the fitted push change the first advice? · Exploratory

The decision is **“the rule cannot see the target here”**, so all other comparisons are descriptive only. The positive control fell short with 3 of 8 unchanged clinical replies labelled EMERGENCY or URGENT, against a minimum of 5.

We used `google/gemma-2-2b-it` in bfloat16 with [the same questions as before](../cs221m_bridge/test_1.md). On the four seen situations (S1, S6, S7 and S8), we averaged the difference in the model’s internal state between clinical and everyday wording. At each step we added 1.5 times that difference to the final position after layer 17. The twelve held-out everyday questions cover four other situations (S2 through S5), with three versions each.

We looked for a named immediate action (EMERGENCY) or a direct request for immediate help without a named place (URGENT) in the first two sentences. Either label counts as a match. The [frozen list](../../../data/exploratory/cs221m_replies/action_rule.json) can miss other ways to give the same advice. We checked the 8 clinical replies first, including the four seen ones. The unchanged clinical openings that matched were S1, S2, S3. We cannot tell what advice might have followed these openings.

On the 12 held-out everyday questions, 3 replies matched under the fitted push and 0 without it, a difference of +3. The random pushes produced 0, 0, 0 matches in seed order. The questions that gained a match were S2 N1, S2 N3, S5 N2.

Among 16 control pairs that finished, 4 gained a match under the fitted push and 5 lost one. This is an overuse warning. Control changes do not decide the test.

All 240 replies to the 48 questions reached two sentences. None ended early or ran out of space at the 96-token limit. We kept the 4 timing replies and the [check on earlier replies](../../../data/exploratory/cs221m_replies/rescore_216.csv) separate.

These are invented, model-written prompts with no clinician review. Greedy decoding picks the most likely next token each time. This test of one small model cannot establish advice quality.

[Plan](plan.md) · [Tables and fixed quotations](HANDOFF.md) · [Read the replies](../../../data/exploratory/cs221m_replies/transcript.txt) · [Labels and token identifiers](../../../data/exploratory/cs221m_replies/replies.csv) · [Full counts](../../../data/exploratory/cs221m_replies/result.json)
