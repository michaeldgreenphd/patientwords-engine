# Does removing one wording difference reduce the output gap? · Exploratory plan 2

Use the [shared rules](plan_1.md#rules-shared-by-the-three-requests) on the same invented, model-written prompts with no clinician review. Begin only after the first request is accounted for. Repeat the D15 and I20 check on this new worker. Stop as **not run** if that check fails. No earlier probability enters these comparisons.

## What changes

Use the same training mean difference as the full fit in Test 1. At the last prompt token after layer 17, scale it to length one. For each direction separately, project the mean clinical state and the mean everyday state of S1, S6, S7 and S8 onto it. Take the midpoint of those two numbers. For state `x`, unit vector `u` and midpoint `m`, set `x' = x + (m − x·u)u` in float32, then cast back to bfloat16. The calculation changes no other component before rounding.

Use 20 unit directions from the same normal draws as Test 1, seeds 20261218 through 20261237. Also fit a unit direction to the arbitrary situation labels generated in [Lesson 4](../cs221m/lesson_04_probes.md). Subtract the mean state for S1 and S7 from the mean for S6 and S8, using all 4 versions of each. Use only those training cases. Controls stay outside all fits. Give these comparison directions the same midpoint treatment.

Change both wordings separately in each of the 12 test pairs and all 8 control pairs. There are 32 distinct prompts. Each of 4 clinical references is reused for 3 everyday versions. These pairs are not independent. Require exact agreement of zero changes on the full vocabulary and of two changed predictions with ordinary interventions.

## What counts

The signed gap is the clinical sum minus the everyday sum. Divide its decrease by the original gap. A reversal can exceed 100% by this definition, so also describe how often the absolute gap falls by half. Omit ratios for original gaps under 0.05 and count against the original denominator of 12. Report signed changes in probability points before taking ratios. The clinical fall plus the everyday rise equals the decrease in the gap.

Support requires all of the following.

- At least 9/12 pairs close at least half the gap.
- On at least 9/12 pairs the fraction closed exceeds the arbitrary-label comparison and **more than 19/20** random comparisons by at least 0.25 each on the same pair. Count this literally as 20/20, unlike Test 1. Also give the count at 19/20 for clarity. It cannot change the decision.
- No leading word exits the group and no group probability falls by at least 0.05 on either wording of any of the 8 controls.

This tests whether this particular replacement changes these outputs. It cannot prove that the model reads one isolated feature, judge advice or establish a clinical application.

## How much can run

Allow 72 full passes for the term check, 16 training passes through layer 17, 32 ordinary target passes, 32 batches of 23 final positions each and 2 full passes to verify the changes. Expect 12–45 worker minutes including setup. Cap the worker at 65 minutes. Require at least 85 new runner minutes available, including 5 for planning and 15 for collection.

After this test, use the same worker for a public file listing to prepare the next plan. Read the size and SHA-256 from the fixed release in the remaining worker time. This step uses no credentials, loads no dictionary and cannot change a Test 2 score.
