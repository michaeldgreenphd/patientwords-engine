# Stage E · Could we repeat the comparison on Qwen? · Exploratory

Qwen3-4B failed the required term check (0/6 recovered half the gap), so the second-model barrier comparison remains undecided.

The hosted CPU loaded Qwen3-4B in bfloat16 in 37.7 seconds. The [check](../../../data/exploratory/cs221m_weekend/status/50466200734-cs-replies-e1.csv) asks whether a small edit at the term itself moves the next-token distribution toward the clinical version. The gap measures how different those two distributions are. D15 had to close at least half the gap in five of six trials and beat an equally long random edit by a quarter of the gap in at least five. I20 is a comparison.

| Term | Recovered half the gap | Beat random by a quarter | Exact self-copies |
|---|---|---|---|
| D15 | 0/6 | 0/6 | 6/6 |
| I20 | 0/6 | 1/6 | 6/6 |

All 12 self-copies left the probabilities unchanged. The worker completed normally and stopped at D15 as planned. It never reached the layer 17 fit, the batch checks or the 224 planned replies. There are no Qwen action labels or barrier estimates. This check cannot tell us how Qwen would respond to the questions. We kept the original threshold and made no further request.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

[Plan](plan_e.md) · [Results](../../../data/exploratory/cs221m_weekend/result_e.json) · [Handoff](HANDOFF.md)
