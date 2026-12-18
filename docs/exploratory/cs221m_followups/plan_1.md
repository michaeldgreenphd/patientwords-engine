# Is the steering result stable? · Exploratory plan 1

This plan comes before the first request. Use only the [frozen split](../../../data/exploratory/cs221m/cases.json) at SHA-256 `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`. The prompts are invented, model-written and have no clinician review. These tests measure a model's next token. They cannot judge care.

## Rules shared by the three requests

Use the branch-only wording workflow on hosted Ubuntu CPUs. Load base `google/gemma-2-2b` at `c5ebcd40d208330abc697524c919956e692655cf` in bfloat16. For each request, one worker computes all comparisons. Add the probabilities of the first pieces of ER, emergency and hospital after converting the final scores to float32. In a tie, the lower token identifier wins. An exit means the leading piece leaves that group. A loss means the sum falls by at least 0.05.

First repeat [Plan D](../cs221m/DECISIONS.md#plan-d-add-a-direction-learned-from-other-situations) at the last term token after layer 0. Fit the average difference on 6 D15 frames. On the other 6 D15 frames compare the reduction in KL divergence (distance between predicted distributions) with a length-matched random direction, seed 20261217. Also measure the same 6 I20 frames. D15 needs at least 5/6 recovering at least half and at least 5/6 beating random by at least a quarter of the original distance. Keep original gaps below 0.05 in the denominator without computing a ratio. Record the checks even on failure and stop that test as **not run**.

For every target check a zero change against all probabilities in the ordinary pass, including the term check. Require exact equality. At the final position reuse only earlier tokens' attention keys and values. Put independent replacements for a single prompt in separate batch rows and compare the first and last changed predictions on the first prompt with ordinary single interventions. Reject a mismatch. Keep every reading with the run identifier. An incomplete attempt cannot contribute to a pass or be stitched to another worker.

## How the comparison works

Use the last prompt token after layer 17. For each of S1, S6, S7 and S8 subtract its mean everyday state from its clinical state. Average the four differences equally. Repeat four times, leaving out one situation at a time. Compare every pair of fits by cosine, the dot product after scaling each to unit length.

For each fit use 20 independent standard normal directions from CPU generators with seeds 20261218 through 20261237. Reuse these orientations across fits, scaling each to the fit's length. Add 1.5 times each fitted or random vector in float32 and cast the result back to bfloat16. Test all 12 everyday versions of S2 through S5, their 4 clinical references and both wordings of all 8 controls. These same 12 versions were already seen at strength 1.5. This is a robustness check and cannot confirm the effect.

Recovery divides the change in the everyday sum by the original clinical minus everyday sum. Omit ratios for gaps under 0.05 in magnitude. Keep all 12 in the denominator and keep overshoots. A fit needs all of the following.

- At least 9/12 versions recover at least 0.50.
- On at least 9/12 versions, the fit beats at least 19/20 random recoveries by at least 0.25 on that version. The two sets of nine may differ.
- There are no exits or losses on the 16 controls or the 4 clinical references.

Stability needs the full fit and at least 3/4 refits to pass. For each fit also report the mean rise on the 12 everyday test versions minus that on the 8 everyday controls. Count changed leading tokens and rises of at least 0.05 across all 16 control prompts. These descriptions cannot change the decision.

## How much can run

Allow 72 full passes for the term check, 16 training passes through layer 17, 32 ordinary target passes and 32 batches of 106 final positions each (unchanged plus 105 interventions). Allow 2 extra full passes to check changed predictions. Based on the earlier term and copy workers, expect 12–55 worker minutes including setup. Cap this worker at 85 minutes. Reserve 5 minutes for planning and 15 for collection, or 105/250 new minutes at most. Charge actual times rounded up per job and check the remaining balance before the next request.
