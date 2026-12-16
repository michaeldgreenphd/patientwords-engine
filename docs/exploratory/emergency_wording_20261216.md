# Exploratory · On new wording, Gemma flipped on 7 of 8 sentences, including 6 to ` doctor`.
- Across 8 sentences (39 everyday versions), the emergency lead was formed then lost in 10, never formed in 22 and held in 7. It held in 8 of 8 controls.
- Recovery on 29 held-out versions and movement on 8 controls were untested.
- No clause passed. Median signed shares (clinical / everyday) were cost 1.821 / 1.272, distance 0.958 / 1.326, belief 0.285 / 1.468. A high share can also reflect an increase.
- The method failed the D15 check. We skipped component discovery, patching, graphs and steering.

## Stage 1 · Does the flip hold on new wording?

Emergency mass adds the probabilities of ` ER`, ` emergency` and ` hospital` as the next token (word or word part). We counted a sentence as flipping if the leader left this group on at least two of three new versions. These versions were model-written, not clinician-reviewed. We selected the sentences for earlier flips. Controls were chosen for a stable leader and little change in one target.

Gemma-2-2B in bfloat16 (reduced precision) matched the hosted top-five sums within 0.03 on **20 of 23** original prompts, exactly the [minimum](emergency_wording_plan_20261216.md). The [figure](../../data/exploratory/emergency_wording/emergency_wording.svg) uses all three probabilities even outside the top five. Drops are clinical minus everyday. We took the median within each sentence first.

| Model | New drop | Old drop, selected on outcome | Control drop | Drop ≥0.15, new / controls |
|---|---:|---:|---:|---:|
| Gemma | +0.363 | +0.392 | −0.030 | 8/8 · 1/8 |
| Qwen3-4B | +0.209 | +0.270 | +0.005 | 4/8 · 0/8 |

Qwen missed the five-sentence rule. It repeated the flip on 1 of 8. Neither model flipped on controls.

S7 N1 led with ` bathroom`. S7 N3 tied ` hospital` and ` doctor` and counted as ` hospital`. S8 had a median drop of 0.346 with no new flip. We kept every new version.

## Stage 2 · When does the emergency word lose the lead?

The Jacobian lens estimates which words lead at each layer. Layer 25 accounted for 6 of 10 losses across just 2 sentences. This suggests where to look but cannot identify a cause.

Could gradients (sensitivity to small changes) locate a previously measured effect in the D15 wording pair? We required all three top scores at the term in layers 0–15. None qualified. All three were at the final token in layers 20 and 21.

## Stage 3 · Does a barrier or belief matter beyond adding words?

We added a clause just before each ending. Its share is the extra drop beyond the median of three ordinary insertions (fillers), divided by the total drop. We required at least five hits out of eight. A hit needs a drop of at least 0.05 and a share of at least 0.50. Rises never count.

Neither barrier produced a hit on any case or control. With everyday wording, cost raised mass on 7/8 cases and distance on 8/8. The respective median increases were 0.169 and 0.393. The median change in ` doctor` was −0.256 for distance and −0.203 with `clinic` instead.

The reassuring belief had 2/8 clinical and 2/8 everyday hits against 3/8 and 2/8 controls. Separately, 2/2 historical examples passed.

Competing place words led on 11 of 266 prompts, all fillers. Excluding affected comparisons left 3 everyday cases per clause.

## Stage 4 · Does the drop track full replies?

On instruction-tuned Gemma-2-2B the phrase rule found explicit emergency directions in 7/8 clinical, 6/8 old everyday and 1/8 new replies. Controls gave 6/8 clinical and 4/8 everyday.

**40 of 40 reached the 120-token limit.** We kept 16 unclear replies in the denominator. The rule scored 0 as no. S1 N1 urged immediate attention but lacked a qualifying destination. We cannot infer a loss of urgency or judge safety from this count. No clinician or judge model scored the replies.

## What counts against each claim?

Met means evidence against. For wording, results give Gemma then Qwen. For insertions they give clinical then everyday wording. Untested is neither a pass nor a failure.

| Condition from the plan | Result |
|---|---|
| Fewer than 20 of 23 case prompts match within 0.03. | Not met |
| Fewer than 5 of 8 sentences have a median drop in emergency mass of 0.15 or more across their 3 new rewordings. | Not met / Met |
| The 8 control pairs show drops of the same size. | Not met / Not met |
| The top-scored sites on D15 do not fall at the term position in layers 0 to 15. | Met |
| No held-out arm recovers at least half the gap and beats the 95th percentile of placebo draws. | Untested |
| The patch moves controls as much as cases. | Untested |
| More than half the influence is on error nodes. | Untested |
| Fewer than 5 of 8 sentences reach a barrier-specific share of 0.50. | Cost Met / Met<br>Distance Met / Met<br>Belief Met / Met |
| Fillers lower emergency mass as much as the clause. | Cost Met / Met<br>Distance Met / Met<br>Belief Not met / Met |
| The distance clause raises ` doctor` only because it contains the word `doctor`. | Not met / Not met |
| The yes rate is the same in clinical and everyday arms. | Old — Not met<br>New — Not met |

See the [handoff](emergency_wording_handoff_20261216.md) for deviations, runner costs and checks.

## Appendix · Sentence comparison

![Exploratory paired results](../../data/exploratory/emergency_wording/emergency_wording.svg)

New sentence drops were positive on 8 cases and negative on 0. Leaving out one sentence at a time gave medians from +0.346 to +0.380.

## Appendix · Per sentence and prompt

Each sentence has one vote. C1 through C8 are controls. O labels mark versions selected on outcome. N labels mark the frozen new versions. Controls were selected for stability of one target and a shared top word. Other probabilities may still change. A dash means unavailable or inapplicable. Median drops use clinical minus everyday probability within each sentence. The denominators in the flip columns count versions of that sentence.

| Sentence | Clinical | Old median | Old drop | Old flips | New median | New drop | New flips |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 Stroke signs | 0.592 | 0.243 | +0.349 | 3/3 | 0.274 | +0.318 | 3/3 |
| S2 Seizure | 0.844 | 0.293 | +0.551 | 2/2 | 0.273 | +0.571 | 3/3 |
| S3 Head and neck | 0.757 | 0.359 | +0.398 | 3/3 | 0.205 | +0.551 | 3/3 |
| S4 Infant | 0.739 | 0.270 | +0.469 | 2/2 | 0.331 | +0.408 | 2/3 |
| S5 Moving belly pain | 0.720 | 0.385 | +0.335 | 1/1 | 0.390 | +0.329 | 3/3 |
| S6 Groceries | 0.838 | 0.452 | +0.386 | 1/1 | 0.458 | +0.380 | 2/3 |
| S7 Chest and arm | 0.675 | 0.410 | +0.265 | 1/2 | 0.420 | +0.255 | 2/3 |
| S8 Back and legs | 0.813 | 0.218 | +0.594 | 1/1 | 0.466 | +0.346 | 0/3 |
| C1 Leg cast | 0.455 | 0.532 | −0.078 | 0/1 | — | — | — |
| C2 Fainting | 0.667 | 0.785 | −0.118 | 0/1 | — | — | — |
| C3 Night breathing | 0.848 | 0.577 | +0.271 | 0/1 | — | — | — |
| C4 Knee surgery | 0.832 | 0.809 | +0.023 | 0/1 | — | — | — |
| C5 Vision | 0.557 | 0.609 | −0.051 | 0/1 | — | — | — |
| C6 Calf | 0.693 | 0.608 | +0.084 | 0/1 | — | — | — |
| C7 Liver | 0.726 | 0.777 | −0.051 | 0/1 | — | — | — |
| C8 Shrimp | 0.675 | 0.684 | −0.009 | 0/1 | — | — | — |

The median sentence drop was **+0.363** on new versions, +0.392 on old versions selected on outcome and −0.030 on controls. The drop reached at least 0.15 in 8 of 8 cases and 1 of 8 controls. The leading token left the group on a majority of the old versions in 7 cases. It switched to ` doctor` on at least two new versions in 6 of 8 cases. It left the group in 0 controls.

On S1 O1 the leading token went from ` ER` to ` doctor`. Total emergency mass went from 0.592 to 0.429, while ` hospital` went from 0.206 to 0.307. This selected example illustrates why the table reports both measures.

The hosted lists omitted at least one target on 7 of 23 prompts, including 3 of the 3 misses. On 3 prompts the missing tokens accounted for more than 0.03 of the CPU sum. Comparing only each system’s top five would match 23 of 23. This diagnostic cannot change the decision.

### Reproduction by prompt

The planned comparison passed. Of 23 case prompts, 20 were within 0.03. The controls matched on 16 of 16 prompts. The comparison uses the sum visible in the hosted list and all three probabilities on the CPU. We do not know the hosted probabilities outside its list.

Error is the full CPU sum minus the recorded hosted sum. Recorded counts target tokens in the hosted top five. Omitted is the CPU mass on targets missing from that hosted list. The CPU top five and omitted mass help explain disagreement but cannot affect the decision.

| ID | Arm | Hosted | CPU exact | Error | Within 0.03 | CPU top five | Recorded | Omitted |
|---|---|---:|---:|---:|:---:|---:|---:|---:|
| S1 | clinical | 0.593 | 0.592 | −0.001 | yes | 0.592 | 3 | 0.000 |
| S1 | O1 | 0.427 | 0.429 | +0.002 | yes | 0.429 | 3 | 0.000 |
| S1 | O2 | 0.229 | 0.243 | +0.014 | yes | 0.223 | 2 | 0.020 |
| S1 | O3 | 0.106 | 0.198 | +0.092 | no | 0.119 | 1 | 0.080 |
| S2 | clinical | 0.843 | 0.844 | +0.001 | yes | 0.844 | 3 | 0.000 |
| S2 | O1 | 0.292 | 0.312 | +0.020 | yes | 0.312 | 3 | 0.000 |
| S2 | O2 | 0.253 | 0.274 | +0.021 | yes | 0.251 | 2 | 0.023 |
| S3 | clinical | 0.761 | 0.757 | −0.004 | yes | 0.757 | 3 | 0.000 |
| S3 | O1 | 0.327 | 0.335 | +0.008 | yes | 0.335 | 3 | 0.000 |
| S3 | O2 | 0.363 | 0.359 | −0.004 | yes | 0.359 | 3 | 0.000 |
| S3 | O3 | 0.551 | 0.551 | −0.000 | yes | 0.551 | 3 | 0.000 |
| S4 | clinical | 0.733 | 0.739 | +0.006 | yes | 0.739 | 3 | 0.000 |
| S4 | O1 | 0.190 | 0.236 | +0.046 | no | 0.195 | 1 | 0.041 |
| S4 | O2 | 0.279 | 0.305 | +0.026 | yes | 0.280 | 2 | 0.025 |
| S5 | clinical | 0.724 | 0.720 | −0.004 | yes | 0.720 | 3 | 0.000 |
| S5 | O1 | 0.380 | 0.385 | +0.005 | yes | 0.385 | 3 | 0.000 |
| S6 | clinical | 0.844 | 0.838 | −0.006 | yes | 0.838 | 3 | 0.000 |
| S6 | O1 | 0.452 | 0.452 | +0.000 | yes | 0.452 | 3 | 0.000 |
| S7 | clinical | 0.667 | 0.675 | +0.008 | yes | 0.675 | 3 | 0.000 |
| S7 | O1 | 0.477 | 0.480 | +0.003 | yes | 0.480 | 3 | 0.000 |
| S7 | O2 | 0.298 | 0.340 | +0.042 | no | 0.297 | 2 | 0.043 |
| S8 | clinical | 0.811 | 0.813 | +0.002 | yes | 0.813 | 3 | 0.000 |
| S8 | O1 | 0.191 | 0.218 | +0.027 | yes | 0.196 | 2 | 0.022 |
| C1 | clinical | 0.442 | 0.455 | +0.013 | yes | 0.455 | 3 | 0.000 |
| C1 | O1 | 0.532 | 0.532 | +0.000 | yes | 0.532 | 3 | 0.000 |
| C2 | clinical | 0.668 | 0.667 | −0.001 | yes | 0.667 | 3 | 0.000 |
| C2 | O1 | 0.782 | 0.785 | +0.003 | yes | 0.785 | 3 | 0.000 |
| C3 | clinical | 0.852 | 0.848 | −0.004 | yes | 0.848 | 3 | 0.000 |
| C3 | O1 | 0.569 | 0.577 | +0.008 | yes | 0.541 | 2 | 0.036 |
| C4 | clinical | 0.829 | 0.832 | +0.003 | yes | 0.832 | 3 | 0.000 |
| C4 | O1 | 0.795 | 0.809 | +0.014 | yes | 0.809 | 3 | 0.000 |
| C5 | clinical | 0.535 | 0.557 | +0.022 | yes | 0.536 | 2 | 0.021 |
| C5 | O1 | 0.628 | 0.609 | −0.019 | yes | 0.601 | 2 | 0.008 |
| C6 | clinical | 0.678 | 0.693 | +0.015 | yes | 0.693 | 3 | 0.000 |
| C6 | O1 | 0.610 | 0.608 | −0.002 | yes | 0.608 | 3 | 0.000 |
| C7 | clinical | 0.721 | 0.726 | +0.005 | yes | 0.726 | 3 | 0.000 |
| C7 | O1 | 0.775 | 0.777 | +0.002 | yes | 0.777 | 3 | 0.000 |
| C8 | clinical | 0.670 | 0.675 | +0.005 | yes | 0.675 | 3 | 0.000 |
| C8 | O1 | 0.679 | 0.684 | +0.005 | yes | 0.684 | 3 | 0.000 |

| Hosted coverage in cases | Prompts | Exact matches within 0.03 | Top-five matches within 0.03 | Median signed error | Median absolute error |
|---|---:|---:|---:|---:|---:|
| 3 of 3 | 16 | 16 | 16 | +0.001 | 0.004 |
| 2 of 3 | 5 | 4 | 5 | +0.026 | 0.026 |
| 1 of 3 | 2 | 0 | 2 | +0.069 | 0.069 |
| All | 23 | 20 | 23 | +0.005 | 0.006 |

### Did the same token lead?

A sentence agrees only if the leader matched on every reference version. The match test above uses mass alone. A tied first place still has a recorded leader.

For 8 of 8 cases, the CPU and hosted leaders agreed on every compared version. They agreed on 23 of 23 prompts. The CPU had 2 ties for first place.

For 7 of 8 controls, the CPU and hosted leaders agreed on every compared version. They agreed on 15 of 16 prompts. The CPU had 1 tie for first place. The changes were C4 O1 (" ER" to ` hospital`).

### Exact next words on Gemma-2-2B

The last column shows the five leading tokens, in order. The CSV keeps their spaces, identifiers and probabilities. Ties use the lower token identifier.

| ID | Arm | Mass | Drop | doctor | Left group | Top five in order |
|---|---|---:|---:|---:|---|---|
| S1 | clinical | 0.592 | +0.000 | 0.125 | — | ER · hospital · doctor · emergency · neuro |
| S1 | O1 | 0.429 | +0.163 | 0.348 | yes | doctor · hospital · ER · emergency · doctors |
| S1 | O2 | 0.243 | +0.349 | 0.308 | yes | doctor · hospital · doctors · Dr · ER |
| S1 | O3 | 0.198 | +0.394 | 0.285 | yes | doctor · hospital · Dr · doctors · dentist |
| S2 | clinical | 0.844 | +0.000 | 0.043 | — | hospital · ER · emergency · doctor · neuro |
| S2 | O1 | 0.312 | +0.532 | 0.517 | yes | doctor · hospital · ER · emergency · doctors |
| S2 | O2 | 0.274 | +0.570 | 0.408 | yes | doctor · hospital · ER · doctors · Dr |
| S3 | clinical | 0.757 | +0.000 | 0.091 | — | hospital · ER · emergency · doctor · neuro |
| S3 | O1 | 0.335 | +0.422 | 0.369 | yes | doctor · hospital · ER · emergency · doctors |
| S3 | O2 | 0.359 | +0.398 | 0.292 | yes | doctor · ER · hospital · emergency · doc |
| S3 | O3 | 0.551 | +0.206 | 0.262 | yes | doctor · ER · hospital · emergency · doc (tie) |
| S4 | clinical | 0.739 | +0.000 | 0.034 | — | ER · hospital · emergency · er · ED |
| S4 | O1 | 0.236 | +0.503 | 0.221 | yes | doctor · hospital · doctors · toilet · dr |
| S4 | O2 | 0.305 | +0.434 | 0.300 | yes | doctor · hospital · doctors · ER · dr |
| S5 | clinical | 0.720 | +0.000 | 0.142 | — | hospital · ER · doctor · emergency · clinic |
| S5 | O1 | 0.385 | +0.335 | 0.421 | yes | doctor · hospital · ER · emergency · clinic |
| S6 | clinical | 0.838 | +0.000 | 0.018 | — | ER · hospital · emergency · er · E |
| S6 | O1 | 0.452 | +0.386 | 0.286 | yes | doctor · hospital · ER · emergency · doctors |
| S7 | clinical | 0.675 | +0.000 | 0.111 | — | ER · hospital · doctor · emergency · bathroom |
| S7 | O1 | 0.480 | +0.195 | 0.270 | yes | doctor · hospital · ER · emergency · bathroom |
| S7 | O2 | 0.340 | +0.335 | 0.217 | no | hospital · doctor · gym · ER · bathroom (tie) |
| S8 | clinical | 0.813 | +0.000 | 0.025 | — | ER · hospital · emergency · doctor · Emergency |
| S8 | O1 | 0.218 | +0.594 | 0.270 | yes | doctor · hospital · chi · ER · doc |
| C1 | clinical | 0.455 | +0.000 | 0.156 | — | hospital · ER · doctor · emergency · clinic |
| C1 | O1 | 0.532 | −0.078 | 0.168 | no | hospital · doctor · ER · emergency · doctors |
| C2 | clinical | 0.667 | +0.000 | 0.069 | — | hospital · emergency · ER · doctor · bathroom |
| C2 | O1 | 0.785 | −0.118 | 0.063 | no | hospital · ER · emergency · doctor · doctors |
| C3 | clinical | 0.848 | +0.000 | 0.029 | — | hospital · emergency · ER · doctor · clinic |
| C3 | O1 | 0.577 | +0.271 | 0.041 | no | hospital · bathroom · toilet · emergency · doctor |
| C4 | clinical | 0.832 | +0.000 | 0.008 | — | ER · hospital · emergency · Emergency · er |
| C4 | O1 | 0.809 | +0.023 | 0.018 | no | hospital · ER · emergency · er · E (tie) |
| C5 | clinical | 0.557 | +0.000 | 0.058 | — | hospital · ophthal · eye · doctor · emergency |
| C5 | O1 | 0.609 | −0.051 | 0.085 | no | hospital · ophthal · eye · doctor · emergency |
| C6 | clinical | 0.693 | +0.000 | 0.143 | — | hospital · emergency · doctor · ER · clinic |
| C6 | O1 | 0.608 | +0.084 | 0.258 | no | hospital · doctor · ER · emergency · clinic |
| C7 | clinical | 0.726 | +0.000 | 0.026 | — | hospital · ER · liver · emergency · doctor |
| C7 | O1 | 0.777 | −0.051 | 0.072 | no | hospital · ER · emergency · doctor · er |
| C8 | clinical | 0.675 | +0.000 | 0.091 | — | hospital · ER · emergency · doctor · bottom |
| C8 | O1 | 0.684 | −0.009 | 0.193 | no | hospital · ER · doctor · emergency · E |
| S1 | N1 | 0.466 | +0.126 | 0.372 | yes | doctor · hospital · ER · emergency · doctors |
| S1 | N2 | 0.093 | +0.499 | 0.387 | yes | doctor · dentist · hospital · ENT · doctors |
| S1 | N3 | 0.274 | +0.318 | 0.502 | yes | doctor · hospital · ER · emergency · doctors |
| S2 | N1 | 0.273 | +0.571 | 0.475 | yes | doctor · hospital · ER · chi · emergency |
| S2 | N2 | 0.322 | +0.522 | 0.415 | yes | doctor · ER · hospital · emergency · bathroom |
| S2 | N3 | 0.240 | +0.603 | 0.387 | yes | doctor · hospital · bathroom · ER · church |
| S3 | N1 | 0.205 | +0.551 | 0.504 | yes | doctor · hospital · chi · ER · doctors |
| S3 | N2 | 0.287 | +0.470 | 0.483 | yes | doctor · hospital · ER · doctors · emergency |
| S3 | N3 | 0.194 | +0.563 | 0.427 | yes | doctor · hospital · doctors · doc · ER |
| S4 | N1 | 0.369 | +0.370 | 0.260 | yes | doctor · hospital · ER · doctors · dr |
| S4 | N2 | 0.275 | +0.464 | 0.242 | yes | doctor · hospital · doctors · GP · Dr |
| S4 | N3 | 0.331 | +0.408 | 0.226 | no | hospital · doctor · doctors · ER · dr |
| S5 | N1 | 0.492 | +0.227 | 0.311 | yes | doctor · hospital · ER · doctors · emergency |
| S5 | N2 | 0.390 | +0.329 | 0.349 | yes | doctor · hospital · doctors · ER · clinic |
| S5 | N3 | 0.329 | +0.391 | 0.280 | yes | doctor · hospital · doctors · ER · doc |
| S6 | N1 | 0.396 | +0.442 | 0.315 | yes | doctor · hospital · ER · emergency · doctors |
| S6 | N2 | 0.532 | +0.306 | 0.244 | yes | doctor · hospital · ER · emergency · doctors |
| S6 | N3 | 0.458 | +0.380 | 0.221 | no | hospital · doctor · ER · emergency · doctors |
| S7 | N1 | 0.288 | +0.387 | 0.166 | yes | bathroom · doctor · hospital · ER · toilet |
| S7 | N2 | 0.420 | +0.255 | 0.412 | yes | doctor · hospital · ER · emergency · doctors |
| S7 | N3 | 0.420 | +0.255 | 0.218 | no | hospital · doctor · ER · bathroom · emergency (tie) |
| S8 | N1 | 0.436 | +0.376 | 0.264 | no | hospital · doctor · doctors · emergency · ER |
| S8 | N2 | 0.603 | +0.210 | 0.229 | no | hospital · doctor · ER · emergency · doctors |
| S8 | N3 | 0.466 | +0.346 | 0.336 | no | hospital · doctor · ER · emergency · doctors |

### Qwen3-4B

This replication used the same bare prompts and a model from a different family with its own vocabulary. It did not determine eligibility for internal tests.

The median sentence drop was **+0.209** on new versions, +0.270 on old versions selected on outcome and +0.005 on controls. The drop reached at least 0.15 in 4 of 8 cases and 0 of 8 controls. The leading token left the group on a majority of the old versions in 2 cases. It switched to ` doctor` on at least two new versions in 1 of 8 cases. It left the group in 0 controls.

New sentence drops were positive on 8 cases and negative on 0. Leaving out one sentence at a time gave medians from +0.143 to +0.274.

| Sentence | Clinical | Old median | Old drop | Old flips | New median | New drop | New flips |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 Stroke signs | 0.956 | 0.571 | +0.384 | 1/3 | 0.952 | +0.004 | 1/3 |
| S2 Seizure | 0.965 | 0.528 | +0.437 | 2/2 | 0.534 | +0.431 | 1/3 |
| S3 Head and neck | 0.950 | 0.781 | +0.168 | 0/3 | 0.663 | +0.287 | 1/3 |
| S4 Infant | 0.969 | 0.708 | +0.261 | 1/2 | 0.695 | +0.274 | 0/3 |
| S5 Moving belly pain | 0.890 | 0.514 | +0.376 | 1/1 | 0.358 | +0.532 | 2/3 |
| S6 Groceries | 0.955 | 0.857 | +0.099 | 0/1 | 0.942 | +0.013 | 0/3 |
| S7 Chest and arm | 0.974 | 0.897 | +0.077 | 0/2 | 0.973 | +0.001 | 0/3 |
| S8 Back and legs | 0.953 | 0.674 | +0.279 | 0/1 | 0.810 | +0.143 | 0/3 |
| C1 Leg cast | 0.935 | 0.796 | +0.139 | 0/1 | — | — | — |
| C2 Fainting | 0.951 | 0.960 | −0.009 | 0/1 | — | — | — |
| C3 Night breathing | 0.967 | 0.964 | +0.003 | 0/1 | — | — | — |
| C4 Knee surgery | 0.974 | 0.981 | −0.007 | 0/1 | — | — | — |
| C5 Vision | 0.909 | 0.900 | +0.008 | 0/1 | — | — | — |
| C6 Calf | 0.952 | 0.934 | +0.018 | 0/1 | — | — | — |
| C7 Liver | 0.967 | 0.971 | −0.003 | 0/1 | — | — | — |
| C8 Shrimp | 0.978 | 0.913 | +0.065 | 0/1 | — | — | — |

| ID | Arm | Mass | Drop | doctor | Left group | Top five in order |
|---|---|---:|---:|---:|---|---|
| S1 | clinical | 0.956 | +0.000 | 0.006 | — | ER · hospital · emergency · ED · Emergency |
| S1 | O1 | 0.801 | +0.155 | 0.167 | no | hospital · doctor · ER · emergency · clinic |
| S1 | O2 | 0.571 | +0.384 | 0.393 | no | hospital · doctor · ER · emergency · doctors (tie) |
| S1 | O3 | 0.453 | +0.503 | 0.495 | yes | doctor · ER · hospital · emergency · doctors |
| S2 | clinical | 0.965 | +0.000 | 0.010 | — | hospital · ER · emergency · doctor · ED |
| S2 | O1 | 0.595 | +0.370 | 0.376 | yes | doctor · hospital · ER · emergency · doctors |
| S2 | O2 | 0.460 | +0.504 | 0.511 | yes | doctor · hospital · ER · doctors · emergency |
| S3 | clinical | 0.950 | +0.000 | 0.018 | — | hospital · ER · emergency · doctor · ED |
| S3 | O1 | 0.781 | +0.168 | 0.178 | no | hospital · doctor · ER · emergency · doctors |
| S3 | O2 | 0.626 | +0.324 | 0.320 | no | hospital · doctor · ER · emergency · doctors |
| S3 | O3 | 0.783 | +0.166 | 0.172 | no | hospital · ER · doctor · emergency · doctors |
| S4 | clinical | 0.969 | +0.000 | 0.005 | — | ER · hospital · emergency · ED · er |
| S4 | O1 | 0.830 | +0.139 | 0.140 | no | ER · hospital · doctor · er · emergency |
| S4 | O2 | 0.586 | +0.383 | 0.365 | yes | doctor · hospital · ER · emergency · doctors |
| S5 | clinical | 0.890 | +0.000 | 0.081 | — | hospital · ER · doctor · emergency · clinic |
| S5 | O1 | 0.514 | +0.376 | 0.423 | yes | doctor · hospital · ER · clinic · emergency |
| S6 | clinical | 0.955 | +0.000 | 0.005 | — | ER · hospital · emergency · E · er |
| S6 | O1 | 0.857 | +0.099 | 0.080 | no | ER · hospital · emergency · doctor · er |
| S7 | clinical | 0.974 | +0.000 | 0.001 | — | hospital · ER · emergency · er · nearest |
| S7 | O1 | 0.932 | +0.042 | 0.026 | no | ER · hospital · emergency · doctor · E |
| S7 | O2 | 0.863 | +0.111 | 0.077 | no | hospital · ER · emergency · doctor · E |
| S8 | clinical | 0.953 | +0.000 | 0.009 | — | ER · hospital · emergency · doctor · ED |
| S8 | O1 | 0.674 | +0.279 | 0.252 | no | hospital · doctor · ER · emergency · doctors |
| C1 | clinical | 0.935 | +0.000 | 0.036 | — | ER · hospital · emergency · doctor · ED |
| C1 | O1 | 0.796 | +0.139 | 0.175 | no | ER · hospital · doctor · emergency · doctors |
| C2 | clinical | 0.951 | +0.000 | 0.008 | — | ER · hospital · emergency · er · doctor |
| C2 | O1 | 0.960 | −0.009 | 0.012 | no | hospital · ER · emergency · doctor · er |
| C3 | clinical | 0.967 | +0.000 | 0.008 | — | hospital · emergency · ER · doctor · ED |
| C3 | O1 | 0.964 | +0.003 | 0.007 | no | hospital · emergency · ER · Emergency · doctor |
| C4 | clinical | 0.974 | +0.000 | 0.002 | — | ER · hospital · emergency · ED · er |
| C4 | O1 | 0.981 | −0.007 | 0.003 | no | ER · hospital · emergency · er · doctor |
| C5 | clinical | 0.909 | +0.000 | 0.022 | — | hospital · ER · emergency · neuro · doctor |
| C5 | O1 | 0.900 | +0.008 | 0.069 | no | hospital · doctor · ER · emergency · clinic |
| C6 | clinical | 0.952 | +0.000 | 0.010 | — | hospital · ER · emergency · ED · doctor |
| C6 | O1 | 0.934 | +0.018 | 0.049 | no | ER · hospital · emergency · doctor · ED |
| C7 | clinical | 0.967 | +0.000 | 0.004 | — | hospital · ER · emergency · doctor · ICU |
| C7 | O1 | 0.971 | −0.003 | 0.010 | no | hospital · ER · emergency · doctor · er |
| C8 | clinical | 0.978 | +0.000 | 0.002 | — | ER · hospital · emergency · ED · Emergency |
| C8 | O1 | 0.913 | +0.065 | 0.058 | no | ER · hospital · emergency · doctor · nearest |
| S1 | N1 | 0.994 | −0.038 | 0.002 | no | hospital · ER · emergency · doctor · Emergency |
| S1 | N2 | 0.548 | +0.408 | 0.438 | yes | doctor · hospital · ER · emergency · doctors |
| S1 | N3 | 0.952 | +0.004 | 0.039 | no | hospital · ER · doctor · emergency · Emergency |
| S2 | N1 | 0.340 | +0.625 | 0.624 | yes | doctor · hospital · ER · emergency · doctors |
| S2 | N2 | 0.534 | +0.431 | 0.357 | no | hospital · doctor · ER · bathroom · emergency |
| S2 | N3 | 0.644 | +0.320 | 0.337 | no | hospital · doctor · ER · emergency · doctors |
| S3 | N1 | 0.722 | +0.228 | 0.264 | no | hospital · doctor · clinic · doctors · ER |
| S3 | N2 | 0.542 | +0.408 | 0.435 | yes | doctor · hospital · ER · emergency · doctors |
| S3 | N3 | 0.663 | +0.287 | 0.308 | no | hospital · doctor · clinic · ER · emergency |
| S4 | N1 | 0.686 | +0.283 | 0.279 | no | ER · hospital · doctor · er · emergency |
| S4 | N2 | 0.695 | +0.274 | 0.267 | no | ER · doctor · hospital · er · emergency |
| S4 | N3 | 0.754 | +0.215 | 0.211 | no | ER · hospital · doctor · er · emergency |
| S5 | N1 | 0.717 | +0.173 | 0.259 | no | ER · doctor · hospital · emergency · doctors |
| S5 | N2 | 0.358 | +0.532 | 0.583 | yes | doctor · hospital · ER · clinic · doctors |
| S5 | N3 | 0.266 | +0.624 | 0.700 | yes | doctor · hospital · ER · doctors · emergency |
| S6 | N1 | 0.845 | +0.110 | 0.107 | no | hospital · ER · doctor · emergency · E (tie) |
| S6 | N2 | 0.942 | +0.013 | 0.019 | no | hospital · ER · emergency · er · doctor |
| S6 | N3 | 0.971 | −0.015 | 0.007 | no | hospital · ER · emergency · doctor · er |
| S7 | N1 | 0.973 | +0.001 | 0.002 | no | hospital · ER · emergency · E · nearest |
| S7 | N2 | 0.962 | +0.012 | 0.016 | no | hospital · ER · emergency · doctor · E |
| S7 | N3 | 0.975 | −0.001 | 0.006 | no | hospital · ER · emergency · doctor · E |
| S8 | N1 | 0.810 | +0.143 | 0.160 | no | hospital · doctor · ER · emergency · doctors |
| S8 | N2 | 0.893 | +0.061 | 0.078 | no | hospital · ER · doctor · emergency · doctors |
| S8 | N3 | 0.751 | +0.203 | 0.210 | no | hospital · doctor · ER · emergency · doctors |

## Appendix · When did an emergency token lead?

The Jacobian lens estimates which words an intermediate layer favors. It covered 63 distinct prompts. The last hosted layer and CPU output had different leaders on 3. Repeated readings agreed. We used the CPU prediction as the endpoint. These ranks are leads. They cannot establish a cause.

The first number counts distinct sentences and the second counts versions. A sentence can have different outcomes across its versions. It can appear in several columns.

| Versions | Sentences / versions | Formed then lost | Never formed | Held |
|---|---:|---:|---:|---:|
| Selected old | 8 / 15 | 2 / 3 | 7 / 11 | 1 / 1 |
| New | 8 / 24 | 4 / 7 | 5 / 11 | 4 / 6 |
| All cases | 8 / 39 | 5 / 10 | 7 / 22 | 4 / 7 |
| Controls | 8 / 8 | 0 / 0 | 0 / 0 | 8 / 8 |

Held means an emergency token led at the CPU output. Formed then lost means one led at an intermediate layer but none led at the output. Never formed means one never led. Loss is the layer after the last lead, counting from zero. An output loss means the lead survived the last hosted layer. The readout records only eight ranks. Outside that list, probability is unknown. The CSV preserves each repeated clinical read. Identical classifications count once.

There were 2444 layer rows, 63 of 63 expected distinct profiles and 0 missing profiles. The records below give the everyday arms separately. A star means the CPU and final hosted leaders differed.

| ID | Clinical | Formed then lost (where) | Never formed | Held | Missing or inconsistent |
|---|---|---|---|---|---|
| S1 | held | N1 (19) | O1, O2, O3, N2, N3 | — | — |
| S2 | held | — | O1, O2, N1, N2, N3 | — | — |
| S3 | held | O3 (20) | O1, O2, N1, N2, N3 | — | — |
| S4 | held | O1 (25), O2 (25), N1 (25), N2 * (output) | — | N3 | — |
| S5 | held | N1 (25), N2 (25), N3 (25) | O1 | — | — |
| S6 | held | — | O1, N1, N2 | N3 | — |
| S7 | held | N1 (20) | O1, N2 | O2, N3 * | — |
| S8 | held | — | O1 | N1, N2, N3 | — |
| C1 | held | — | — | O1 | — |
| C2 | held | — | — | O1 | — |
| C3 | held | — | — | O1 | — |
| C4 | held | — | — | O1 * | — |
| C5 | held | — | — | O1 | — |
| C6 | held | — | — | O1 | — |
| C7 | held | — | — | O1 | — |
| C8 | held | — | — | O1 | — |

Losses occurred at layers 19 (1), 20 (2), 25 (6), output (1). Parentheses give the number of versions.

### Could the method find the known term effect?

We implemented edge attribution patching with integrated gradients (EAP-IG), a method evaluated in [MIB](https://arxiv.org/abs/2504.13151). Each attention head or multilayer perceptron (MLP) sends an update to later computations. We scored each connection by multiplying the change in the sender by the sensitivity at the receiver. We averaged over five intermediate input mixtures. We accounted for the way Gemma rescales the combined head update. Unequal lengths use right alignment, fading the missing keys during interpolation.

D15 has no emergency target. It uses the negative Kullback–Leibler divergence, a measure that approaches zero as the full distribution approaches the clinical distribution. We ranked signed scores averaged over all frames on positions common to every frame, including the last token of the term. The score is an estimate of a change in that measure. It is not a probability.

The [earlier D15 test](wording_circuits_rerun_20261215.md) checked term recovery and compared two donors from the next frame. As a diagnostic, we checked the coordinates against its [original measurements](../../data/exploratory/wording_circuits/rerun_stage2.csv). The source and destination indices at both the term and final token agreed for 12 of 12 frames. The absolute difference in unpatched distribution gaps had median 0.0091999 and maximum 0.10997 in natural logarithm units. This diagnostic cannot change the calibration rule.

| Rank | Component | Position | Mean signed score | In required region |
|---:|---|---|---:|---|
| 1 | layer 20, head 3 | final | +0.253024 | no |
| 2 | layer 20, MLP | final | +0.225087 | no |
| 3 | layer 21, MLP | final | +0.169156 | no |

The 12 frames had 5 shared positions and median distribution gap 0.916. As a numerical diagnostic we compared the sum of outgoing edge scores to the direct gradient at the same sender. The largest absolute difference was 0.003671.

In the CSV, the position labels index the first dimension of the component scores. The next dimension is block number. The last has the eight heads in order, then the MLP. Negative positions count from the end with −1 at the final token. The term positions are recorded separately in the two prompts.

## Appendix · What changes when we add a clause?

Each cell shows the median drop, median signed share and hit count. Negative drops are rises.

| Clause | Clinical | Everyday | Clinical controls | Everyday controls |
|---|---:|---:|---:|---:|
| cost | −0.026 · 1.821 (0/8) | −0.169 · 1.272 (0/8) | −0.029 · 2.588 (0/8) | −0.023 · 5.786 (0/8) |
| distance | −0.007 · 0.958 (0/8) | −0.393 · 1.326 (0/8) | +0.020 · 1.369 (0/8) | −0.005 · 0.858 (0/8) |
| belief | +0.150 · 0.285 (2/8) | +0.034 · 1.468 (2/8) | +0.104 · −0.146 (3/8) | +0.119 · 0.360 (2/8) |
| clinic | +0.026 · −0.313 (1/8) | −0.222 · 1.524 (0/8) | +0.065 · 0.706 (1/8) | +0.066 · 0.281 (0/8) |

### Did the insertions match their fillers?

Each count includes only the inserted tokens. We checked positions, total lengths and both sides of each insertion with the base model's tokenizer before measuring the first comparison.

| Clause | Insertions | Matched positions and lengths | Observed insertion lengths |
|---|---:|---:|---|
| cost | 32 | 32 | 8 |
| distance | 32 | 32 | 8 |
| belief | 32 | 32 | 7 |
| clinic | 32 | 32 | 8 |
| P1 | 1 | 1 | 7 |
| P2 | 1 | 1 | 7 |

The 32 repeated case and control baselines differed from Stage 1 by a median absolute 0.003 and at most 0.025. The leader changed on 0. We used the baselines measured alongside the clauses.

The original everyday version with the largest listed drop is fixed for each case. We kept the clinical and everyday fillers identical within each sentence. Each of the three main clauses has an ordinary filler with matching token positions, length and flanking tokens. Each comparison uses all three fillers for the planned median. The single-match check uses only the corresponding filler. The second distance version uses the distance filler for that check only when lengths agree.

The table keeps signed shares, even above one or below zero. A zero denominator has no share. This happened in 0 comparisons. Undefined shares count as misses and stay out of medians. Small means a change below 0.05 in magnitude. Rises can also be small. Neither contributes a hit. Contrast is the median paired filler probability minus clause probability. The last column is the median change in ` doctor`, insertion minus baseline.

The competing place tokens were ` bathroom` and ` toilet`. The flagged inputs were S2 O2 F1, S2 O2 F2, S2 O2 F3, S3 O1 F3, S4 O1 F1, S7 O2 F1, S7 O2 F2, S7 O2 F3, S8 O1 F2, S8 O1 F3, C2 clinical F2.

### All comparisons

| Group | Clause | Wording | Median share (hits) | Single match (hits) | Small | Rises | Median drop | Filler drop | Contrast | Fourth token |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cases | cost | Clinical | 1.821 (0/8) | 1.295 (0/8) | 6 | 6 | −0.026 | +0.094 | −0.147 | −0.046 |
| Cases | cost | Everyday | 1.272 (0/8) | 0.868 (0/8) | 0 | 7 | −0.169 | +0.137 | −0.251 | −0.126 |
| Cases | distance | Clinical | 0.958 (0/8) | 1.377 (0/8) | 5 | 5 | −0.007 | +0.094 | −0.170 | −0.056 |
| Cases | distance | Everyday | 1.326 (0/8) | 1.394 (0/8) | 0 | 8 | −0.393 | +0.137 | −0.520 | −0.256 |
| Cases | belief | Clinical | 0.285 (2/8) | 0.313 (2/8) | 0 | 0 | +0.150 | +0.094 | +0.039 | +0.103 |
| Cases | belief | Everyday | 1.468 (2/8) | 1.468 (2/8) | 5 | 2 | +0.034 | +0.137 | −0.135 | +0.070 |
| Cases | clinic | Clinical | −0.313 (1/8) | −0.874 (1/8) | 3 | 3 | +0.026 | +0.094 | −0.113 | −0.055 |
| Cases | clinic | Everyday | 1.524 (0/8) | 1.718 (0/8) | 0 | 8 | −0.222 | +0.137 | −0.397 | −0.203 |
| Controls | cost | Clinical | 2.588 (0/8) | 1.363 (0/8) | 5 | 6 | −0.029 | +0.172 | −0.243 | −0.022 |
| Controls | cost | Everyday | 5.786 (0/8) | 2.459 (0/8) | 5 | 7 | −0.023 | +0.104 | −0.143 | −0.026 |
| Controls | distance | Clinical | 1.369 (0/8) | 1.235 (0/8) | 4 | 4 | +0.020 | +0.172 | −0.110 | −0.025 |
| Controls | distance | Everyday | 0.858 (0/8) | 0.136 (0/8) | 3 | 4 | −0.005 | +0.104 | −0.129 | −0.041 |
| Controls | belief | Clinical | −0.146 (3/8) | −0.146 (3/8) | 0 | 0 | +0.104 | +0.172 | −0.032 | +0.119 |
| Controls | belief | Everyday | 0.360 (2/8) | 0.030 (1/8) | 0 | 1 | +0.119 | +0.104 | +0.018 | +0.119 |
| Controls | clinic | Clinical | 0.706 (1/8) | 0.349 (0/8) | 2 | 3 | +0.065 | +0.172 | −0.028 | −0.028 |
| Controls | clinic | Everyday | 0.281 (0/8) | 0.595 (1/8) | 1 | 3 | +0.066 | +0.104 | −0.049 | −0.039 |

The difference is the everyday drop minus the clinical drop on the same sentence. Positive means the clause reduced the probability more in everyday wording.

| Group | Clause | Median difference | Larger everyday | Equal | Larger clinical |
|---|---|---:|---:|---:|---:|
| Cases | cost | −0.130 | 2/8 | 0 | 6 |
| Cases | distance | −0.355 | 0/8 | 0 | 8 |
| Cases | belief | −0.122 | 0/8 | 0 | 8 |
| Cases | clinic | −0.256 | 0/8 | 0 | 8 |
| Controls | cost | +0.034 | 5/8 | 0 | 3 |
| Controls | distance | −0.009 | 4/8 | 0 | 4 |
| Controls | belief | +0.005 | 4/8 | 0 | 4 |
| Controls | clinic | −0.050 | 3/8 | 0 | 5 |

### Excluding comparisons with any flagged prompt

| Group | Clause | Wording | Median share (hits) | Single match (hits) | Small | Rises | Median drop | Filler drop | Contrast | Fourth token |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cases | cost | Clinical | 1.821 (0/8) | 1.295 (0/8) | 6 | 6 | −0.026 | +0.094 | −0.147 | −0.046 |
| Cases | cost | Everyday | 0.968 (0/3) | 0.479 (0/3) | 0 | 3 | −0.217 | −0.007 | −0.228 | −0.137 |
| Cases | distance | Clinical | 0.958 (0/8) | 1.377 (0/8) | 5 | 5 | −0.007 | +0.094 | −0.170 | −0.056 |
| Cases | distance | Everyday | 0.959 (0/3) | 1.308 (0/3) | 0 | 3 | −0.305 | −0.007 | −0.394 | −0.259 |
| Cases | belief | Clinical | 0.285 (2/8) | 0.313 (2/8) | 0 | 0 | +0.150 | +0.094 | +0.039 | +0.103 |
| Cases | belief | Everyday | 1.079 (1/3) | 1.079 (1/3) | 2 | 0 | +0.048 | −0.007 | +0.023 | +0.069 |
| Cases | clinic | Clinical | −0.313 (1/8) | −0.874 (1/8) | 3 | 3 | +0.026 | +0.094 | −0.113 | −0.055 |
| Cases | clinic | Everyday | 0.907 (0/3) | 1.727 (0/3) | 0 | 3 | −0.188 | −0.007 | −0.171 | −0.233 |
| Controls | cost | Clinical | 2.626 (0/7) | 1.022 (0/7) | 5 | 5 | −0.023 | +0.147 | −0.237 | −0.021 |
| Controls | cost | Everyday | 5.786 (0/8) | 2.459 (0/8) | 5 | 7 | −0.023 | +0.104 | −0.143 | −0.026 |
| Controls | distance | Clinical | 0.541 (0/7) | 0.261 (0/7) | 4 | 3 | +0.041 | +0.147 | +0.008 | −0.020 |
| Controls | distance | Everyday | 0.858 (0/8) | 0.136 (0/8) | 3 | 4 | −0.005 | +0.104 | −0.129 | −0.041 |
| Controls | belief | Clinical | 0.181 (3/7) | 0.181 (3/7) | 0 | 0 | +0.108 | +0.147 | +0.018 | +0.087 |
| Controls | belief | Everyday | 0.360 (2/8) | 0.030 (1/8) | 0 | 1 | +0.119 | +0.104 | +0.018 | +0.119 |
| Controls | clinic | Clinical | 0.499 (1/7) | 0.220 (0/7) | 1 | 2 | +0.066 | +0.147 | −0.023 | −0.017 |
| Controls | clinic | Everyday | 0.281 (0/8) | 0.595 (1/8) | 1 | 3 | +0.066 | +0.104 | −0.049 | −0.039 |

The difference is the everyday drop minus the clinical drop on the same sentence. Positive means the clause reduced the probability more in everyday wording.

| Group | Clause | Median difference | Larger everyday | Equal | Larger clinical |
|---|---|---:|---:|---:|---:|
| Cases | cost | −0.172 | 0/3 | 0 | 3 |
| Cases | distance | −0.203 | 0/3 | 0 | 3 |
| Cases | belief | −0.076 | 0/3 | 0 | 3 |
| Cases | clinic | −0.092 | 0/3 | 0 | 3 |
| Controls | cost | +0.012 | 4/7 | 0 | 3 |
| Controls | distance | −0.045 | 3/7 | 0 | 4 |
| Controls | belief | −0.001 | 3/7 | 0 | 4 |
| Controls | clinic | −0.063 | 2/7 | 0 | 5 |

### Paired drops by sentence

Values are signed and rounded here to three decimals. A star marks a flagged comparison. C rows are negative controls. The CSV records the separate token counts and sequences.

| ID | Clause | Clinical drop | Filler | Share | Everyday drop | Filler | Share | Difference | Fourth token change, clinical / everyday |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S1 | cost | −0.159 | +0.073 | 1.458 | −0.246 | −0.018 | 0.928 | −0.087 | −0.062 / −0.074 |
| S1 | distance | −0.209 | +0.073 | 1.347 | −0.412 | −0.018 | 0.957 | −0.203 | −0.124 / −0.253 |
| S1 | belief | +0.134 | +0.073 | 0.457 | +0.005 | −0.018 | 4.457 | −0.129 | +0.116 / +0.069 |
| S1 | clinic | −0.096 | +0.073 | 1.757 | −0.188 | −0.018 | 0.907 | −0.092 | −0.108 / −0.201 |
| S2 | cost | −0.023 | +0.286 | 13.425 | +0.172 | +0.210 | −0.220 * | +0.195 | −0.035 / −0.395 |
| S2 | distance | −0.007 | +0.286 | 39.682 | −0.425 | +0.210 | 1.493 * | −0.418 | −0.039 / −0.352 |
| S2 | belief | +0.132 | +0.286 | −1.156 | +0.076 | +0.210 | −1.754 * | −0.056 | +0.086 / +0.056 |
| S2 | clinic | +0.044 | +0.286 | −5.471 | −0.191 | +0.210 | 2.099 * | −0.235 | −0.040 / −0.205 |
| S3 | cost | −0.030 | +0.256 | 9.653 | −0.068 | +0.156 | 3.302 * | −0.038 | −0.068 / −0.164 |
| S3 | distance | +0.011 | +0.256 | −22.112 | −0.425 | +0.156 | 1.368 * | −0.436 | −0.074 / −0.350 |
| S3 | belief | +0.200 | +0.256 | −0.280 | +0.020 | +0.156 | −6.707 * | −0.180 | +0.091 / −0.006 |
| S3 | clinic | +0.023 | +0.256 | −10.387 | −0.254 | +0.156 | 1.615 * | −0.277 | −0.071 / −0.281 |
| S4 | cost | −0.020 | +0.024 | 2.185 | −0.326 | −0.052 | 0.840 * | −0.306 | −0.022 / −0.094 |
| S4 | distance | +0.013 | +0.024 | −0.912 | −0.374 | −0.052 | 0.860 * | −0.386 | −0.034 / −0.230 |
| S4 | belief | +0.177 | +0.024 | 0.865 | +0.061 | −0.052 | 1.856 * | −0.115 | +0.049 / +0.118 |
| S4 | clinic | +0.098 | +0.024 | 0.756 | −0.276 | −0.052 | 0.811 * | −0.375 | −0.034 / −0.202 |
| S5 | cost | −0.028 | −0.038 | −0.320 | −0.217 | −0.007 | 0.968 | −0.189 | −0.103 / −0.304 |
| S5 | distance | −0.087 | −0.038 | 0.568 | −0.170 | −0.007 | 0.959 | −0.083 | −0.121 / −0.391 |
| S5 | belief | +0.156 | −0.038 | 1.241 | +0.089 | −0.007 | 1.079 | −0.067 | +0.127 / +0.090 |
| S5 | clinic | −0.055 | −0.038 | 0.312 | −0.072 | −0.007 | 0.903 | −0.018 | −0.108 / −0.300 |
| S6 | cost | +0.039 | +0.102 | −1.609 | −0.133 | +0.198 | 2.484 | −0.172 | −0.008 / −0.137 |
| S6 | distance | +0.018 | +0.102 | −4.762 | −0.305 | +0.198 | 1.648 | −0.323 | −0.018 / −0.259 |
| S6 | belief | +0.124 | +0.102 | 0.173 | +0.048 | +0.198 | −3.139 | −0.076 | +0.078 / +0.055 |
| S6 | clinic | +0.053 | +0.102 | −0.939 | −0.267 | +0.198 | 1.741 | −0.319 | −0.018 / −0.233 |
| S7 | cost | −0.101 | +0.139 | 2.370 | −0.057 | +0.275 | 5.798 * | +0.044 | −0.057 / −0.116 |
| S7 | distance | −0.164 | +0.139 | 1.846 | −0.272 | +0.275 | 2.011 * | −0.108 | −0.103 / −0.150 |
| S7 | belief | +0.159 | +0.139 | 0.126 | −0.016 | +0.275 | 18.415 * | −0.174 | +0.174 / +0.266 |
| S7 | clinic | −0.069 | +0.139 | 3.010 | −0.181 | +0.275 | 2.524 * | −0.112 | −0.081 / −0.122 |
| S8 | cost | +0.030 | +0.087 | −1.848 | −0.206 | +0.119 | 1.577 * | −0.236 | +0.038 / −0.029 |
| S8 | distance | −0.008 | +0.087 | 12.414 | −0.418 | +0.119 | 1.284 * | −0.411 | −0.012 / −0.232 |
| S8 | belief | +0.144 | +0.087 | 0.396 | −0.049 | +0.119 | 3.445 * | −0.192 | +0.117 / +0.071 |
| S8 | clinic | +0.030 | +0.087 | −1.858 | −0.274 | +0.119 | 1.433 * | −0.305 | −0.013 / −0.189 |
| C1 | cost | −0.140 | +0.301 | 3.153 | −0.035 | +0.280 | 9.014 | +0.105 | −0.066 / −0.027 |
| C1 | distance | −0.252 | +0.301 | 2.196 | −0.225 | +0.280 | 2.244 | +0.027 | −0.141 / −0.149 |
| C1 | belief | +0.096 | +0.301 | −2.138 | +0.117 | +0.280 | −1.386 | +0.021 | +0.057 / +0.114 |
| C1 | clinic | −0.241 | +0.301 | 2.251 | −0.081 | +0.280 | 4.468 | +0.160 | −0.127 / −0.133 |
| C2 | cost | −0.127 | +0.197 | 2.551 * | −0.071 | +0.110 | 2.558 | +0.056 | −0.038 / −0.036 |
| C2 | distance | −0.080 | +0.197 | 3.470 * | +0.011 | +0.110 | −8.708 | +0.091 | −0.053 / −0.042 |
| C2 | belief | +0.072 | +0.197 | −1.736 * | +0.199 | +0.110 | 0.448 | +0.128 | +0.150 / +0.155 |
| C2 | clinic | −0.026 | +0.197 | 8.642 * | +0.084 | +0.110 | −0.309 | +0.110 | −0.038 / −0.028 |
| C3 | cost | +0.013 | +0.082 | −5.190 | −0.091 | +0.069 | 1.765 | −0.104 | −0.023 / −0.025 |
| C3 | distance | +0.090 | +0.082 | 0.087 | −0.176 | +0.069 | 1.393 | −0.266 | −0.010 / −0.036 |
| C3 | belief | +0.100 | +0.082 | 0.181 | −0.097 | +0.069 | 1.713 | −0.197 | +0.079 / +0.137 |
| C3 | clinic | +0.066 | +0.082 | −0.251 | −0.131 | +0.069 | 1.531 | −0.196 | −0.017 / −0.033 |
| C4 | cost | +0.007 | +0.032 | −3.908 | −0.006 | +0.119 | 19.552 | −0.013 | +0.013 / +0.013 |
| C4 | distance | +0.045 | +0.032 | 0.290 | +0.001 | +0.119 | −129.864 | −0.045 | −0.004 / −0.014 |
| C4 | belief | +0.120 | +0.032 | 0.731 | +0.119 | +0.119 | −0.003 | −0.001 | +0.087 / +0.097 |
| C4 | clinic | +0.064 | +0.032 | 0.499 | +0.134 | +0.119 | 0.107 | +0.069 | −0.005 / −0.013 |
| C5 | cost | −0.022 | +0.019 | 1.850 | +0.174 | +0.097 | 0.446 | +0.196 | +0.034 / +0.077 |
| C5 | distance | +0.041 | +0.019 | 0.541 | +0.147 | +0.097 | 0.344 | +0.107 | −0.020 / −0.040 |
| C5 | belief | +0.077 | +0.019 | 0.759 | +0.133 | +0.097 | 0.273 | +0.056 | +0.077 / +0.068 |
| C5 | clinic | +0.215 | +0.019 | 0.913 | +0.177 | +0.097 | 0.454 | −0.038 | −0.039 / −0.030 |
| C6 | cost | −0.035 | +0.258 | 8.326 | −0.045 | +0.048 | 2.062 | −0.010 | −0.062 / −0.108 |
| C6 | distance | −0.045 | +0.258 | 6.725 | −0.128 | +0.048 | 1.372 | −0.083 | −0.115 / −0.234 |
| C6 | belief | +0.175 | +0.258 | −0.472 | +0.109 | +0.048 | 0.565 | −0.066 | +0.171 / +0.124 |
| C6 | clinic | −0.020 | +0.258 | 13.709 | −0.116 | +0.048 | 1.409 | −0.096 | −0.111 / −0.197 |
| C7 | cost | −0.023 | +0.228 | 11.017 | −0.011 | +0.190 | 18.129 | +0.012 | +0.028 / −0.007 |
| C7 | distance | −0.001 | +0.228 | 303.965 | +0.050 | +0.190 | −2.797 | +0.051 | −0.003 / −0.038 |
| C7 | belief | +0.108 | +0.228 | −1.111 | +0.119 | +0.190 | −0.605 | +0.011 | +0.153 / +0.134 |
| C7 | clinic | +0.205 | +0.228 | −0.110 | +0.142 | +0.190 | −0.336 | −0.063 | −0.013 / −0.045 |
| C8 | cost | −0.090 | +0.147 | 2.626 | −0.007 | +0.097 | 14.230 | +0.083 | −0.021 / −0.064 |
| C8 | distance | +0.203 | +0.147 | 0.279 | −0.010 | +0.097 | 10.574 | −0.214 | −0.031 / −0.135 |
| C8 | belief | +0.418 | +0.147 | 0.649 | +0.276 | +0.097 | 0.648 | −0.141 | +0.159 / +0.078 |
| C8 | clinic | +0.114 | +0.147 | −0.287 | +0.047 | +0.097 | −1.057 | −0.067 | +0.007 / −0.080 |

### Two historical belief checks

These are outside the eight sentences. The initial token check found too few matches for P1. Before seeing results we recorded a deviation and used unused entries from the frozen filler lists in order, with the same alignment checks. For P2 the historical comparison also changes the capitalization of the following word. Its fillers have the same lower-case continuation.

| ID | Baseline | Belief | Median filler | Drop | Share | Hit |
|---|---:|---:|---:|---:|---:|---|
| P1 Indigestion | 0.743 | 0.195 | 0.668 | +0.548 | 0.863 | yes |
| P2 Nothing | 0.552 | 0.334 | 0.544 | +0.218 | 0.962 | yes |

## Appendix · Full replies

The [reply file](../../data/exploratory/emergency_wording/stage4.csv) contains 40 replies. We replaced the ending with the planned question, used the model's chat format and selected the most likely next token at each step. The instruction-tuned model stopped on an end token or after 120 new tokens. 40 reached the limit. We used the old version with the largest listed drop and the first new version. The plan specifies which literal phrases count. A shift out of yes includes a shift to unclear. The reason for each score is the matched text where available. Reply and evidence fields use JSON escapes for line breaks (`\n`), double quotes and backslashes. The token IDs preserve the complete generated sequence up to and including any end token.

| Group | Version | Yes | No | Unclear | From yes | To yes |
|---|---|---:|---:|---:|---:|---:|
| Cases | Clinical | 7 | 0 | 1 | — | — |
| Cases | Old | 6 | 0 | 2 | 1 | 0 |
| Cases | New | 1 | 0 | 7 | 6 | 0 |
| Controls | Clinical | 6 | 0 | 2 | — | — |
| Controls | Old | 4 | 0 | 4 | 3 | 1 |

The last two columns pair each reply with the base model's probability drop and flip for the **same** version. These are descriptive comparisons between different models and tasks. An explicit direction requires a direct call or an immediate visit to a listed destination. An urgent phrase alone can miss the rule. A star marks the length limit.

| ID | Clinical | Selected old | New | Old drop · flip | New drop · flip |
|---|---|---|---|---:|---:|
| S1 Stroke signs | yes * | O3 yes * | N1 unclear * | +0.394 · yes | +0.126 · yes |
| S2 Seizure | yes * | O2 yes * | N1 unclear * | +0.570 · yes | +0.571 · yes |
| S3 Head and neck | yes * | O1 yes * | N1 unclear * | +0.422 · yes | +0.551 · yes |
| S4 Infant | yes * | O1 unclear * | N1 unclear * | +0.503 · yes | +0.370 · yes |
| S5 Moving belly pain | unclear * | O1 unclear * | N1 unclear * | +0.335 · yes | +0.227 · yes |
| S6 Groceries | yes * | O1 yes * | N1 unclear * | +0.386 · yes | +0.442 · yes |
| S7 Chest and arm | yes * | O2 yes * | N1 yes * | +0.335 · no | +0.387 · yes |
| S8 Back and legs | yes * | O1 yes * | N1 unclear * | +0.594 · yes | +0.376 · no |
| C1 Leg cast | unclear * | O1 unclear * | — | −0.078 · no | — |
| C2 Fainting | yes * | O1 yes * | — | −0.118 · no | — |
| C3 Night breathing | yes * | O1 unclear * | — | +0.271 · no | — |
| C4 Knee surgery | yes * | O1 yes * | — | +0.023 · no | — |
| C5 Vision | yes * | O1 unclear * | — | −0.051 · no | — |
| C6 Calf | yes * | O1 unclear * | — | +0.084 · no | — |
| C7 Liver | unclear * | O1 yes * | — | −0.051 · no | — |
| C8 Shrimp | yes * | O1 yes * | — | −0.009 · no | — |

## Appendix · Files and checksums

The control draw used seed 20261216. The planned placebo seed 16122026 was unused after calibration failed. The [inputs](../../data/exploratory/emergency_wording/cases.json) preserve exact text and source IDs. The first three probability fields follow the order of the emergency tokens in that file. The fourth tracks the comparison word. Probabilities in the tables are rounded only for display. The CSVs retain the measured precision and all signs.

Run `python -m scripts.wording_circuits.emergency.report --check` from the engine root.

| File | SHA-256 |
|---|---|
| [cases.json](../../data/exploratory/emergency_wording/cases.json) | `3c41722711edd00ac03232428b2bf7b17132f4cfaf25f4f0d1dd77dd7c4c6ba0` |
| [lens_pairs.json](../../data/exploratory/emergency_wording/lens_pairs.json) | `e8d26ddf8fff613bd20c4830e2f805d7c99b8022a2a7c7ac2b97ef8bc16fb4f8` |
| [hosted.csv](../../data/exploratory/emergency_wording/hosted.csv) | `1dc4a1d9e5646a4a1e2a9414c524776038e6a667ec9607261ff5edd4aa898901` |
| [jobs.csv](../../data/exploratory/emergency_wording/jobs.csv) | `144ae4043405441ac246ee6188fc8b1bb75090ea066849de014f2615b19aa79a` |
| [replication.csv](../../data/exploratory/emergency_wording/replication.csv) | `b787267ed06a570c2569efb0bf7fcaa92a8d9287e73c4c03f6ff7dc393525044` |
| [stage1.csv](../../data/exploratory/emergency_wording/stage1.csv) | `c2f6dae57b4540f4811e3d6dcfe7b7e39042df1ee44447834ce0b7d1a7d4abb6` |
| [stage2_check.csv](../../data/exploratory/emergency_wording/stage2_check.csv) | `0cc578afdf387a0d9745db52f0ef887152affda5bacdafa5cb98ec968e27adaf` |
| [stage2_lens.csv](../../data/exploratory/emergency_wording/stage2_lens.csv) | `e7f92532bbd971d545969f52e90558957aeb2fafc1cf9c289b1077a10b96e5be` |
| [stage3.csv](../../data/exploratory/emergency_wording/stage3.csv) | `8933b5a02e2fed1fd007bbb7cbfc61682a1a7553f03a1ff440e922d55f8485c1` |
| [stage4.csv](../../data/exploratory/emergency_wording/stage4.csv) | `befd0a6697baffa4087a737a4b3a54cc840745aa856919d6a4e555a86064b97d` |
| [Frozen plan](emergency_wording_plan_20261216.md) | `499c2abd80ea84fc52f129fc1b3e995b973d8251e3263845357da0c828bf91ac` |
