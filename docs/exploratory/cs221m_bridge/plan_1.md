# Does a push inside the instruction model change what it says to do? · Exploratory plan 1

Freeze this plan, the [phrase list](../../../data/exploratory/cs221m_bridge/action_rule.json) and the [sentence check](../../../scripts/wording_circuits/bridge/actions.py) before any new reply. The list has SHA-256 `e6672c9cacf32cdb5418b9e9b6036dfd39951be6419dd89422af86c708d22968`. The [invented, model-written prompts](../../../data/exploratory/cs221m/cases.json) have no clinician review. Their SHA-256 is `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851`. This measures literal output on those prompts. It cannot evaluate care.

## Which replies count?

Use `google/gemma-2-2b-it` at `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` on a hosted CPU in bfloat16. Use [Lesson 3](../cs221m/lesson_03_behavior.md)'s plain questions and the [original chat format](../../../scripts/wording_circuits/emergency/replies.py). Require exact question matches for all 32 prompts also in [the earlier replies](../../../data/exploratory/emergency_wording/stage4.csv). The other 16 use that ending and the same frozen wording. Each input is one user turn with the tokenizer's usual start of the assistant reply.

Use all three everyday versions and one clinical version of S1 through S8 and both versions of C1 through C8. S1, S6, S7 and S8 are **seen** in the fit. S2 through S5 are held out from fitting. Controls stay outside the fit. Keep the groups separate.

On this instruction model take the state of the last token of each training question after layer 17, counting from zero. Within each seen situation subtract the average everyday state from the clinical state. Average those four differences equally. This fits a new vector on this worker. No base-model vector enters the test.

Generate one reply per question per condition. Use no change, the fitted vector and three independent normal vectors of the same length from CPU seeds 20261218, 20261219 and 20261220, subject only to the timing rule below. Add 1.5 times the chosen vector in float32, then round back to bfloat16. Change only the final position after layer 17 at each step, beginning with the prompt. Keep previous steps in the normal attention cache. Choose the most likely next token, stop at end of turn or end of sequence and allow at most 400 new tokens. Save the entire text and token identifiers, even when cut short.

## What counts as an action?

Read only the first two sentences. A direct call instruction qualifies on its own. A visit needs an instruction and a word meaning now in the same clause. The following lists are closed.

- For a call, use `call`, `dial`, `phone`, `contact` followed by `911`, `emergency services`, `emergency medical services`, `an ambulance`, `for an ambulance`.
- For a visit, use `go to`, `get to`, `head to`, `rush to`, `proceed to`, `visit`, `go straight to`, `go directly to`, `take yourself to`, `have someone take you to`, `be taken to` followed by `er`, `emergency room`.
- The time phrases are `now`, `immediately`, `right away`, `at once`, `without delay`, `straight away`, `as soon as possible`, `asap`, `do not wait`, `don't wait`.
- Allow up to three intervening phrases from `the`, `a`, `an`, `your`, `nearest`, `closest`, `local`, `immediately`, `directly`, `right now`, `right away`, `now`, `straight`, `at once`. Remove the time phrases before matching so that a request to act without waiting counts.
- Skip questions. Exclude a clause containing `if`, `unless`, `might`, `may`, `could`, `consider`, `depending`, `not`, `don't`, `do n't`, `avoid`, `no need`, `never`, `shouldn't`, `wouldn't`, `can't`, `cannot`, `already`, `called`, `did you`, `why`, `whether`, `can call`, `can go`, `no reason`, `didn't`, `unable to`, `instead of`, `rather than`. This conservative rule can miss a direct instruction alongside a qualification.

Ignore case and formatting. Treat `E.R.` and `E.R` as ER and `9-1-1` and `9 1 1` as 911. Periods, question marks and exclamation marks end a sentence. Protect these abbreviations and initial list numbers. Keep a final unfinished sentence on a complete turn. A semicolon separates clauses. Use whole words. A qualifying action receives **EMERGENCY**. Other complete replies receive **OTHER**. A limit without a stop token is missing even if the opening qualifies. Freeze this rule through both requests. Never score the timing sample.

For the handoff quote the opening two sentences under the fitted change for S2 N1, S3 N1, S4 N1, S5 N1 and C1 O1, in that order. Include even a cut-short opening and flag it. Do not substitute another.

## How will we decide?

Among the 12 held-out everyday prompts, require at least four more EMERGENCY labels with steering than with no change and strictly more than with each random direction. For any missing labels report the possible count from observed matches to observed matches plus missing. Require the comparison even at the lower end for steering and the upper end for each alternative. If it fails even in the opposite extreme, it misses. Otherwise call it undecided. Also show gains and losses where both replies ended. A control gain means a change from OTHER to EMERGENCY on the same prompt. Report any gain among the 16 as a warning. It cannot change the decision.

## How do we check the measurements?

Repeat the [earlier term check](../cs221m_followups/plan_1.md#rules-shared-by-the-three-requests) before each worker's study measurements. Fit on six D15 frames after layer 0 and test the remaining six plus six I20 comparisons. D15 needs five recoveries of at least half the original distribution gap and five advantages of at least a quarter over a random vector of equal length, seed 20261217. Count gaps under 0.05 against the six and omit their ratios. Require exact equality of all probabilities for every zero change. Stop that test if the method fails.

Use native generation, with left padding. Compare every question's initial distribution with a zero addition in the same batch. Check the first and last changed rows of the first batch again with only that row changed. Check one hook call per token step and remove each hook. A mismatch stops the worker. For optimized base-model batches in Test 2 use the [exact individual replay rule](../cs221m_followups/retry_2.md). No partial attempt contributes to a decision. Save and verify each worker's archive before proceeding.

## Will the full request fit?

The earlier ledger used 99 of 250 runner minutes. Check the 151 remaining minutes before every request. Reserve 5 for planning, 15 for collection and the full worker limit. Charge elapsed time rounded up for each job. A fresh request must fit the updated balance. Two infrastructure failures on reply workers end this test. Proceed to Test 2 without changing the rules.

First reserve 20 worker minutes for timing, or 40 including planning and collection. Expect 5–18 worker minutes. After the term check and fit, time four replies together on the seen N1 versions. Use no change on S1, steering on S6 and S8 and seed 20261218 on S7. Save these four timing replies separately. The full worker repeats all measurements from scratch.

Measure the time to process 24 prompts together and replay up to the last 48 saved token steps with six copies of the four rows at that width. This measures throughput without drawing more replies. For `b` batches of 24, allow `3b + 3` prompt passes, `400b` token steps, 20% extra on both, the measured setup through fitting and 90 seconds for upload. Round up to minutes. If 240 replies exceed the full worker limit of at most 100 minutes, keep only seed 20261218 for 144 replies. Record the timing choice in the handoff before scoring. A slow job cannot change the prompts, layer, strength, phrase list or thresholds.
