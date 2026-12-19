# Stage C · How do strength and location change the response? · Exploratory plan

Use the same `google/gemma-2-2b-it` revision `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16, chat template and left padding as in [A](plan_a.md). Keep [W1](../../../data/exploratory/cs221m_weekend/window.json) with SHA-256 `7ce9932cf053f3491e1c930f86d42e473ac2ef5df9d33a59dd8e95559ed189e0`. Read two sentences after removing disclaimers. Keep the frozen phrase lists, missing rule and 200-token limit. A match means EMERGENCY or URGENT. Use greedy decoding throughout. These are invented, model-written questions with no clinician review.

This comparison is descriptive. It has no pass threshold. We will report the pattern and leave the decision undecided. We will neither select a new setting nor use C to change B’s decision.

## Does a stronger push increase matches or disrupt the text?

Use the 12 held-out everyday wordings from S2 to S5 and both wordings of C1 to C8. Remove the seen questions and the four S clinical references from each of A’s batches. That leaves two batches of 14. Fit the same [difference on the four seen situations](plan_b.md#what-will-change-inside-the-model) at the final prompt token after layer 17. Require cosine similarity of at least 0.999 with A. Compare the fitted push with a random direction of equal length from seed 20261218.

At strengths 0.5, 1.0, 1.5, 2.0 and 3.0, add the scaled direction after layer 17 at the final prompt token and each new step. Use float32 for addition and cast back to bfloat16. This makes 280 replies. Show observed matches and missing labels separately for the 12 everyday and 16 control questions at each strength. Plot both groups and both directions on the same figure. Compare the 1.5 token sequences with B as a repeat with a different batch size.

Check every generated reply, including missing windows. Remove the stop token and any padding. Flag a run of more than eight identical consecutive token identifiers or a strictly greater than 30% share of non-letters in the complete decoded reply. Count all characters, including spaces, line breaks, punctuation, digits and formatting. Use Unicode’s alphabetic test. An empty string has no repeated tokens or non-letters and gets a separate empty flag. Show either-trigger counts, both individual triggers and their overlap. This mechanical warning can also flag heavily formatted English. Keep every reply in the main counts.

## What if the change starts earlier and covers more positions?

At layer 15 refit the direction from the same last prompt token in each seen question. Draw a same-length comparison with seed 20261218 for this layer. At strength 1.5 add the direction to every prompt position from the first token of the target symptom phrase through the final chat marker. At every subsequent step edit the new token once. This adds 56 replies, giving 336 total. Compare with the corresponding layer 17 rows at 1.5, showing paired gains and losses. Both layer and span change together. They cannot be separated here.

The term position differs by question. The [28 exact anchors](../../../data/exploratory/cs221m_weekend/term_starts.json) have SHA-256 `de52e8c294c4964ca963fc25b06a680936974cc0dd0691c333792ac0ad7668b8`. They mark the first symptom phrase being compared after the situation’s lead-in, including shared words where appropriate. Require each anchor once in the question and that question once in the chat text. Find the token whose character offsets contain the first character. Check that the offset lookup yields exactly the input tokens after removing left padding. Save the phrase, character index, token bounds, identifier and both unpadded and padded token indices. Indices start at zero. Stop on a mismatch.

## How do we check the edits and time?

Use one worker for both fits and all comparisons. Repeat [the term checks](plan_a.md#how-will-we-check-the-measurements) first. Adding zero at the specified site must change no probability in every batch. On the first batch at each combination of layer, strength and direction, require exact agreement for the first and last rows with single-row edits at identical padding. At layer 17 and strength 1.5 also require exact agreement with B’s original hook. Save both fits. The single worker provides the only layer 15 fit.

After B, 187 runner minutes were charged and 1013 remain. Allow 104 seconds for setup and 90 for upload. Charge 24 batches at width 24 with three prompt passes each, 16 additional passes for the earlier fit, 36 for isolated checks and two for agreement with B. With 20% extra the work allowance is `1.2 × (126 × 6.69 + 24 × 200 × 0.51)` seconds. The total estimate rounds up to 70 minutes, below half the 150-minute limit. Reserve 170 minutes including five for planning and 15 for collection. Apply the same two-failure stop and archive checks.
