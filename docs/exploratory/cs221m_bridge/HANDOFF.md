# What the two tests found · Exploratory handoff

These prompts are invented, model-written and have no clinician review. The tests measure two pinned Gemma models in bfloat16. They cannot tell us whether any reply is appropriate.

## Choices I made before scoring

I committed [plan 1](plan_1.md), the action phrases and the sentence check in `c5895fb3` before [request `e069af71`](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50316352451). The timing worker took 311.50 seconds through setup and fitting, including 37.23 seconds to load the model. Its D15 check recovered half on 6/6 and beat random by a quarter on 6/6. All 12 zero changes matched, including I20.

**Timing deviation on December 18.** The [four replies](../../../data/exploratory/cs221m_bridge/status/50316352451-partial.csv) took 381.15 seconds together for 372 steps. All four were saved before the separate speed check at width 24 hit the inference deadline. The worker ended with code 137. I counted one infrastructure failure. Its [archive](../../../data/exploratory/cs221m_bridge/status/50316352451-archive.json) matched the worker status and all 16 rows. The attempt remains partial. Only its clock information sizes the request. No reply or baseline from it enters a score.

At the measured width of four, 60 batches alone would take about 381 minutes. I kept the planned width of 24 for the full worker. To estimate time without the lost speed check I allowed six times the measured four-row prompt time of 12.301 seconds per wide prompt pass. I used the same time per cached step as at width four, about 0.994 seconds. This assumes no extra decoding time for the wider batch, so it could underestimate the cost. Keeping the other allowances in the plan gives **135 minutes for 240 replies** and **86 minutes for 144**. Neither estimate is an observed speed at width 24.

I kept **one random direction, seed 20261218**, because 240 replies exceeded the estimate allowed by the 100-minute worker cap. The fresh worker repeats all checks, all fits and all 144 replies. The layer, strength, action phrases, five excerpt choices and pass rule stay fixed. The [timing request](../../../data/exploratory/cs221m_bridge/jobs.csv) used 22/151 minutes. The next request reserves 5 + 100 + 15 of the 129 left. A second infrastructure failure ends Test 1.
