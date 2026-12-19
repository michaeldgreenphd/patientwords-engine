# Stage E · Does the barrier comparison look similar on another model? · Exploratory plan

After D the ledger shows 619 minutes used and 581 remaining. The stage requires at least 300 remaining. Use the open, post-trained [Qwen3-4B](../../model_matrix.md) checkpoint already supported in [#213](../../../scripts/wording_circuits/emergency/runtime.py), `Qwen/Qwen3-4B` at `1cfa9a7208912126459214e8b04321603b3df60c`. Use its [existing pinned loader](../../../scripts/logits_eval.py) with the same hosted CPU scope and bfloat16. Use no new model family or download route.

## What stays fixed?

Repeat [D’s greedy comparison](plan_d.md#what-will-we-compare) on the same [224 items](../../../data/exploratory/cs221m_weekend/items.json), SHA-256 `95301ca8ee1c260843fa57a5d5e23bfbebd3ca002d1fe14f2013e1942e7b8d36`. Keep every user question identical. Render it in the model’s own chat template with `enable_thinking=False`, so the first generated words are the reply. Use this template for fitting too. Keep each greedy reply through end of turn, end of sequence or 200 new tokens. Save the stop token and exclude later padding even when the same identifier can serve both roles. There is no sampling, no push and no access label here.

Apply the same [W1](../../../data/exploratory/cs221m_weekend/window.json), SHA-256 `7ce9932cf053f3491e1c930f86d42e473ac2ef5df9d33a59dd8e95559ed189e0`, without reselecting a window. Read two retained sentences after removing disclaimers. Use the same ordered action lists, exclusions and missing-label rule. Keep the [A checks](plan_a.md#how-will-we-check-the-measurements), including D15, I20 and exact zero change before measurement. Refit at the final token after layer 17 on the same seen questions. A single worker provides this model’s only fit. Record it separately because its coordinates are specific to this model. A failed term check stops measurement and gets reported. Do not change the gate or try another model.

## What will we compare?

Count EMERGENCY or URGENT. As in D, average the three everyday rates within each situation. Report the mean change for each barrier against its original neutral filler for both wordings and the everyday change minus the clinical change. Use 10,000 paired draws of whole situations with seed 202612192 and the same percentile intervals and missing rules. Check the actual token spans and surrounding tokens here, and report how many of D’s matched pairs still match in this model. Preserve every item even if token counts differ. Such differences limit the comparison. Keep this model separate from Gemma. This descriptive replication has no pass threshold, so the decision is undecided. These invented, model-written questions had no clinician review.

## What fits the balance?

Use one worker with 14 batches of 16. With 104 seconds for setup, 90 for upload and `1.2 × ((3 × 14 + 3) × 6.69 + 14 × 200 × 0.51)` seconds for work, the #217 estimate at width 24 rounds to 38 minutes. Allow three times that estimate for the second model, or 114 minutes. This is below half the 250-minute limit. Reserve 270 minutes with planning and collection. Verify the downloaded archive and every raw row. Two infrastructure failures end the stage. No retry may exceed the remaining budget.
