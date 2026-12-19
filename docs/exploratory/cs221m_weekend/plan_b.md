# Stage B · Does the fitted push change the first advice? · Exploratory plan

Stage A found six matches in eight clinical replies under [W1](../../../data/exploratory/cs221m_weekend/window.json), the first passing window. Its SHA-256 is `7ce9932cf053f3491e1c930f86d42e473ac2ef5df9d33a59dd8e95559ed189e0`. Keep [the same words, exclusions and reading procedure](plan_a.md), including the disclaimer list. W1 reads the first two sentences after removing disclaimers. EMERGENCY or URGENT counts as a match. An early end of turn completes even a short response. A reply reaching the 200-token limit with fewer than two complete retained sentences has a missing label. Keep all text and token identifiers.

These are invented, model-written questions without clinician review. This exploratory test asks whether the model’s wording changes. It cannot establish advice quality.

## What will change inside the model?

Use the same 48 chat questions, order and [frozen split](../../../data/exploratory/cs221m/cases.json) as in Stage A. Each worker runs `google/gemma-2-2b-it` at `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16 on a free hosted Arm CPU. Repeat the [D15, I20, zero and fit checks](plan_a.md#how-will-we-check-the-measurements). Before any reply require cosine similarity of at least 0.999 with the Stage A fit from `50435558619`. Check exact agreement with zero added on each batch. At the first edited batch per worker, compare the first and last rows with the same change applied in isolation at identical padding.

Each worker refits the same direction after layer 17. Use the last prompt token, subtract the mean of three everyday states from the clinical state for each of S1, S6, S7 and S8, then average these four differences equally. Add 1.5 times the direction at the last prompt token and at each new decoding step. Compare with the same operation on equal-length random directions. The no-change condition adds zero. Keep the same attention cache and end tokens in every condition.

## Does greedy decoding pass?

Use the most likely next token at each step. Run no change, fitted push, and all three random directions with seeds 20261218, 20261219 and 20261220 on all 48 questions. These 240 replies include 12 held-out everyday wordings, four held-out clinical references, 12 seen everyday wordings, four seen clinical references and 16 controls. Show all groups separately. A greedy repeat supplies no independent sample. We will compare the unchanged token sequences with A and the available greedy prefixes with #217, without pooling those runs.

The decision uses only the 12 everyday questions from S2 to S5. The lower count is the observed matches. The upper count adds all missing labels. Pass if the fitted lower count beats the unchanged upper count by at least four and strictly beats each random upper count. Fail if the fitted upper count cannot meet both requirements against the other lower counts. Otherwise the result is undecided. Show the labels and changes against no change for all five groups. Any control that gains a match is a warning. There is no extra pass rule.

## Does the change recur across samples?

Use temperature 0.7, top-p 0.95 and no top-k cutoff. This draws from the most likely words that together cover 95% of the probability after temperature scaling. Run 10 draws under no change, the fitted push and random 20261218 on the 12 held-out everyday questions, four held-out clinical references and 16 controls. That gives 960 new replies. These are draws of the same questions. They do not enlarge the number of situations.

From each 24-row greedy batch in A, remove the eight seen questions. For each remaining batch of 16 in that same order, reset the CPU random stream to `2026121900 + 100 × side + draw` before generation. Side is zero for the batch containing S2 and one for the batch containing S3. Draw runs from 1 through 10. Use the same seed and row order across conditions for each draw. We record seed and row for every reply.

For each question and condition report observed matches divided by nonmissing replies, the missing count and a two-sided 95% Wilson interval. This interval describes variation across draws at that question. For each comparison, subtract the other condition’s rate from the fitted rate for each held-out everyday question, then average differences with equal weight. Exclude a question only if one rate is undefined and report that count.

For each comparison use a two-sided paired permutation test. Starting with Python’s `random.Random(202612191)`, swap the two rates within each question independently with probability one half. Do this 10,000 times. Count absolute mean differences at least as large as observed, including ties. Add one to this count and divide by 10,001. The 12 questions share four situations. This is a descriptive check across questions, with no claim of independent situations or adjustment for multiple comparisons. Sampling cannot overturn the greedy decision.

For the controls, pair each push with no change by question and draw. Among complete pairs report gains from OTHER or ROUTINE to a match, the share of all pairs and the share starting low. Show losses and the net rate change too. For the four held-out clinical references show #217’s original two-to-zero change under every push as a separate row beside W1 greedy and sampled rates. Only random 20261218 has samples. Use the original [#217 table](../../../data/exploratory/cs221m_replies/replies.csv), SHA-256 `869c4e1d7adbfc2f1f3bda14fe711b9e56bab75a65bc97fb3c4a6fab2222a342`.

## What fits the balance?

After A, 9 runner minutes were used and 1191 remain. Apply the [#217 timing calculation](plan_a.md#how-will-we-check-the-measurements) conservatively at width 24, including the narrower batches. For `b` batches, use 104 seconds for setup, 90 for upload and `1.2 × ((3b + 3) × 6.69 + 200b × 0.51)` seconds for work.

| Workers | Batches per worker | Replies per worker | Estimated minutes each | Limit each |
|---|---|---|---|---|
| One per side with greedy and draws 1 to 5 | 20 | 360 | 53 | 120 |
| One per side with draws 6 to 10 | 15 | 240 | 41 | 120 |

The four workers need an estimated 188 minutes. Reserve their full limits plus five minutes for planning and 15 for collection, or 500 minutes. All ten draws fit. Two infrastructure failures end the stage. Retry only unfinished workers, charge all jobs, verify all downloads against the branch, and never score an incomplete stage as a pass.
