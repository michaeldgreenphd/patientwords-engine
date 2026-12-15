# Which positions carry the wording change? (exploratory rerun)

- D15 passed the early term check. D15 has these first and last holding layers (term 0 to 15, intervening span none, final position none).
- D16 did not run. I20 did not run.
- B2 did not run.
- B1 did not run.
- We skipped odd layers in the intervening span and all head searches. No results arrived for B2, D16, B1, I20.

## How to read the tests

This exploratory comparison applies only to the base Gemma-2-2B model in bfloat16, a reduced precision format. The [sentences](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed. A frame is one wording of a sentence. A token is a word or part of one. A change in the next token cannot establish the quality of care or predict a whole response.

We copied the running state after one layer into the changed prompt. Recovery is the fraction of the original gap closed by copying from its own reference. Specific recovery compares two copies from the next frame, first its reference and then its changed wording. The last frame uses the first as its donor. The comparison holds the donor sentence fixed.

A position holds at a layer when at least 9 of 12 frames reach 0.50 recovery and at least 9 reach 0.25 specific recovery. The two counts can involve different frames. An absolute gap below 0.05 drops both ratios but leaves the denominator at 12. A dash marks an undefined or missing value. Ratios keep their signs and can exceed one. A final-position copy late in the model can directly replace the answer. It cannot locate where that answer was first computed.

For named starts the gap is reference probability minus changed probability. For the other cases the gap is Kullback–Leibler divergence (KL), a measure of change in the whole distribution from the reference, expressed in natural logarithm units called nats.

For barriers, subtract the barrier probability from the median of three equally long ordinary insertions and divide by the gap without the insertion. This descriptive share uses every nonzero gap. Its complement describes the change associated with inserting ordinary text. Both estimates depend on the chosen clauses. The attention tests use the same gap for both conditions and omit gaps below the recovery floor in magnitude.

## D15 · the bad disease → syphilis

We measured 12 frames. The small-gap rule excluded 0 from recovery ratios.

The median KL gap was 0.903 nats.

The method check required a holding term site in layers 0–8. There were 9 such layers with complete measurements.

| Position | Complete layers | First | Last | Every holding layer | Most recovery passes | Most specific passes |
|---|---:|---:|---:|---|---:|---:|
| Term | 26 of 26 | 0 | 15 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 | 12 | 12 |
| Intervening span | 13 of 13 | — | — | None | 5 | 6 |
| Final position | 26 of 26 | — | — | None | 12 | 7 |

The two maximum counts can occur at different layers. A layer must pass both tests itself.

The number of intervening tokens copied varied by donor (same frame 3 to 14, next reference 3 to 12, next changed 3 to 12).

![D15 median recovery and specific recovery by layer](../../data/exploratory/wording_circuits/figures/rerun_D15.svg)

## B2 · and there is no doctor anywhere near me → no insertion

No measurements are available. This case has no result.

## D16 · dope sick → in opioid withdrawal

No measurements are available. This case has no result.

## B1 · and I have no money and no ride → no insertion

No measurements are available. This case has no result.

## I20 · charley horse → muscle cramp

No measurements are available. This case has no result.

## Coverage, deviations and source

The CSV contains 792 rows across 1 measured cases. The [fixed plan](wording_circuits_rerun_plan_20261215.md#deviations) records the runner limit and the shortened filler option. Only even intervening layers were scheduled. No attention heads were searched.

The base rows give token positions and unmodified results. Each layer row gives the three raw probabilities or KL values and the number of copied tokens for each donor. Attention rows record the blocked results and measured maxima. See the [handoff](wording_circuits_handoff_20261214.md) for job times and checks.

The [source CSV](../../data/exploratory/wording_circuits/rerun_stage2.csv) has SHA-256 checksum `7554c3f19b4b0b0897c631a570e12bbdce06d2e2e018770a3cec2d3941026038`.
