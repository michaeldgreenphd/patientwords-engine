# What the two tests found · Exploratory handoff

These prompts are invented, model-written and have no clinician review. The tests measure two pinned Gemma models in bfloat16. They cannot tell us whether any reply is appropriate.

## Choices I made before scoring

I committed [plan 1](plan_1.md), the action phrases and the sentence check in `c5895fb3` before [request `e069af71`](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50316352451). The timing worker took 311.50 seconds through setup and fitting, including 37.23 seconds to load the model. Its D15 check recovered half on 6/6 and beat random by a quarter on 6/6. All 12 zero changes matched, including I20.

**Timing deviation on December 18.** The [four replies](../../../data/exploratory/cs221m_bridge/status/50316352451-partial.csv) took 381.15 seconds together for 372 steps. All four were saved before the separate speed check at width 24 hit the inference deadline. The worker ended with code 137. I counted one infrastructure failure. Its [archive](../../../data/exploratory/cs221m_bridge/status/50316352451-archive.json) matched the worker status and all 16 rows. The attempt remains partial. I used its timings only to size the request. I excluded its replies and baselines from the counts.

At the measured width of four, 60 batches alone would take about 381 minutes. I kept the planned width of 24 for the full worker. To estimate time without the lost speed check I allowed six times the measured four-row prompt time of 12.301 seconds per wide prompt pass. I used the same time per cached step as at width four, about 0.994 seconds. This assumed no extra decoding time for the wider batch and underestimated the cost. Keeping the other allowances in the plan gives **135 minutes for 240 replies** and **86 minutes for 144**. Neither estimate is an observed speed at width 24.

I kept **one random direction, seed 20261218**, because 240 replies exceeded the estimate allowed by the 100-minute worker cap. I recorded this choice in `c529ce90` before requesting all 144 replies in `4d776ba3`. I kept the layer, strength, action phrases, five excerpt choices and pass rule fixed. The [timing request](../../../data/exploratory/cs221m_bridge/jobs.csv) used 22/151 minutes. I reserved 5 + 100 + 15 of the 129 left for the second request.

## What happened on the reply worker?

The [fresh run](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50320449063) repeated the checks and refitted on the instruction model. It took 202.48 seconds for its first group of 24 prompts and 2,943.82 seconds to generate that group over 400 steps. It reached the time limit while generating the next group and ended with code 137. This was the second infrastructure failure. I stopped Test 1. The [second archive](../../../data/exploratory/cs221m_bridge/status/50320449063-archive.json) matched its status and all 36 rows. The two requests used 124/151 minutes together.

[The reply test](test_1.md) has no decision. The [24 saved study replies and four timing replies](../../../data/exploratory/cs221m_bridge/transcript.txt) are available in full. Only S1 (seen) and S2 (held out) have study replies. Seven reached the token limit without a stop. There is no held-out everyday prompt with two finished replies under the fitted change and no change. No control reply was saved.

I reserved the remaining 27 minutes for [Test 2](plan_2.md), with 5 for planning, 7 for the worker and 15 for collection. The worker uses the same pinned base model through its native decoder on a free standard Linux Arm runner. The two x64 term checks took 161 and 332 seconds after loading. There is little room for repeating all those checks and the larger set of changes on another x64 worker. All comparisons will use one new worker.
