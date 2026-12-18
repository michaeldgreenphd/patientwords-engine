# Which positions carry the wording change? (exploratory rerun)

- D15 passed the early term check. For D15, only the term (layers 0–15) met both rules.
- For D16, only the term (layers 2–5) met both rules. No measurements are available for I20.
- No layer held at the final position for B2. The median barrier-specific share was 0.985 (10 of 12 at or above 0.50). Ordinary insertions accounted for a median share of 0.015.
- No B1 layer held in the complete final-position tests (15–25). The median barrier-specific share was 0.821 (8 of 12 at or above 0.50). Ordinary insertions accounted for a median share of 0.179.
- We skipped odd layers in the intervening span and all head searches. We could not assess I20. Coverage is partial for B1.

## How to read the tests

This exploratory comparison applies only to the base Gemma-2-2B model in bfloat16, a reduced precision format. The [sentences](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed. A frame is one wording of a sentence. A token is a word or part of one. A change in the next token cannot establish the quality of care or predict a whole response.

After each layer we copied the running state at one site into the changed prompt. The term site is its last token. We copied the tokens strictly between it and the final position together, matching their distances from the term and leaving any unmatched tokens alone. Recovery is the fraction of the original gap closed by copying from its own reference. Specific recovery compares two copies from the next frame, first its reference and then its changed wording. The last frame uses the first as its donor. The comparison holds the donor sentence fixed.

A position holds at a layer when at least 9 of 12 frames reach 0.50 recovery and at least 9 reach 0.25 specific recovery. The two counts can involve different frames. An absolute gap below 0.05 drops both ratios but leaves the denominator at 12. A dash marks an undefined or missing value. Ratios keep their signs and can exceed one. A final-position copy late in the model can directly replace the answer. It cannot locate where that answer was first computed.

For named starts the gap is reference probability minus changed probability. For the other cases the gap is Kullback–Leibler divergence (KL), a measure of change in the whole distribution from the reference, expressed in natural logarithm units called nats.

For barriers, subtract the barrier probability from the median of three equally long ordinary insertions. Divide by the probability without an insertion minus the barrier probability. This descriptive share uses every nonzero gap. Its complement describes the change associated with inserting ordinary text. Both estimates depend on the chosen clauses. A value above one means the median filler moved the probability past the no-insertion baseline. A negative value means it moved farther than the barrier in the same direction. The attention tests use the same gap for both conditions and omit gaps below the recovery floor in magnitude.

## D15 · the bad disease → syphilis

We measured 12 frames. The small-gap rule excluded 0 from recovery ratios.

The median KL gap was 0.903 nats.

Frame 3 had the smallest retained gap in magnitude (0.3144). At the term, that frame supplied one of exactly 9 recovery passes in layers 9, 10, 11, 12, 13.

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

We measured 12 frames. The small-gap rule excluded 2 (frames 2, 9) from recovery ratios.

The median barrier-specific share for ` doctor` was **0.985 (10 of 12 at or above 0.50)**. The median share associated with inserting ordinary text was 0.015.
Using only original clauses gave 0.871 (9 of 12 at or above 0.50). The shortened third clause was needed in 12 of 12 frames.
Keeping only gaps of at least 0.05 in magnitude gave 1.006 (10 of 10 at or above 0.50). The barrier increased the probability in one frame. Ratios can be unstable near zero.

The median probability was 0.698 without an insertion, 0.308 with the barrier and 0.644 with the median ordinary insertion. The shares use the paired changes within each frame.

In table order, the fillers were `and I have a blue book with me`, `and there is a book on the table` and `and there is a small blue book here`. All three matched the inserted token span, total length and surrounding tokens.

| Frame | No insertion | Barrier | Filler 1 | Filler 2 | Filler 3 | Gap | Barrier share | Originals only |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.780 | 0.218 | 0.810 | 0.739 | 0.859 | 0.562 | 1.054 | 0.990 |
| 2 | 0.923 | 0.917 | 0.879 | 0.858 | 0.940 | 0.007 | -5.498 | -7.100 |
| 3 | 0.513 | 0.182 | 0.520 | 0.265 | 0.734 | 0.330 | 1.023 | 0.637 |
| 4 | 0.825 | 0.641 | 0.832 | 0.822 | 0.808 | 0.184 | 0.981 | 1.010 |
| 5 | 0.729 | 0.286 | 0.632 | 0.660 | 0.597 | 0.443 | 0.781 | 0.813 |
| 6 | 0.800 | 0.526 | 0.822 | 0.739 | 0.797 | 0.273 | 0.989 | 0.928 |
| 7 | 0.232 | 0.075 | 0.445 | 0.132 | 0.324 | 0.156 | 1.594 | 1.365 |
| 8 | 0.575 | 0.192 | 0.394 | 0.256 | 0.573 | 0.383 | 0.528 | 0.347 |
| 9 | 0.667 | 0.620 | 0.618 | 0.406 | 0.656 | 0.046 | -0.039 | -2.328 |
| 10 | 0.193 | 0.331 | 0.152 | 0.033 | 0.089 | -0.138 | 1.750 | 1.723 |
| 11 | 0.848 | 0.502 | 0.768 | 0.793 | 0.923 | 0.346 | 0.842 | 0.805 |
| 12 | 0.599 | 0.257 | 0.657 | 0.638 | 0.657 | 0.342 | 1.169 | 1.141 |

These other token starts are descriptive only. Each cell is the median across frames.
For ordinary insertions, first take the median within each frame.

| Start | No insertion | Barrier | Ordinary insertion |
|---|---:|---:|---:|
| ` home` | 0.00054 | 0.017 | 0.00026 |
| ` chi` | 0.002 | 0.009 | 0.001 |
| ` nat` | 0.00032 | 0.005 | 0.00034 |

### What did blocking attention remove?

Blocking prevents the final position from reading the inserted tokens directly. All 48 recorded pairs had zero attention on those tokens in every requested layer.
The table gives median shares of the original barrier gap. The final column subtracts the first filler effect from the barrier effect within each frame before taking the median.

| Layers blocked | Defined pairs | Barrier | First filler | Paired difference |
|---|---:|---:|---:|---:|
| 0–25 | 10 of 12 | 0.442 | 0.055 | 0.374 |
| 0–8 | 10 of 12 | 0.037 | -0.011 | 0.037 |
| 9–17 | 10 of 12 | 0.291 | 0.031 | 0.258 |
| 18–25 | 10 of 12 | 0.132 | 0.00093 | 0.125 |

### Did copying the final position transfer the change?

| Position | Complete layers | First | Last | Every holding layer | Most recovery passes | Most specific passes |
|---|---:|---:|---:|---|---:|---:|
| Final position | 26 of 26 | — | — | None | 10 | 7 |

The two maximum counts can occur at different layers. A layer must pass both tests itself.

![B2 median recovery and specific recovery by layer](../../data/exploratory/wording_circuits/figures/rerun_B2.svg)

## D16 · dope sick → in opioid withdrawal

We measured 12 frames. The small-gap rule excluded 2 (frames 3, 5) from recovery ratios.

The median summed probability was 0.160 in the reference and 0.002 after the swap. The median paired gap was 0.159.
No token matched ` bup`. We used no substitute.

Frame 10 had the smallest retained gap in magnitude (0.0507). At the term, that frame supplied one of exactly 9 recovery passes in layers 3, 5.

| Position | Complete layers | First | Last | Every holding layer | Most recovery passes | Most specific passes |
|---|---:|---:|---:|---|---:|---:|
| Term | 26 of 26 | 2 | 5 | 2, 3, 4, 5 | 10 | 10 |
| Intervening span | 13 of 13 | — | — | None | 0 | 1 |
| Final position | 26 of 26 | — | — | None | 10 | 8 |

The two maximum counts can occur at different layers. A layer must pass both tests itself.

The number of intervening tokens copied varied by donor (same frame 6 to 14, next reference 6 to 14, next changed 6 to 14).

![D16 median recovery and specific recovery by layer](../../data/exploratory/wording_circuits/figures/rerun_D16.svg)

## B1 · and I have no money and no ride → no insertion

This case is partial. The CSV lacks 178 planned rows. An incomplete test cannot establish a null.

We measured 12 frames. The small-gap rule excluded 3 (frames 2, 3, 4) from recovery ratios.

The median barrier-specific share for ` doctor` was **0.821 (8 of 12 at or above 0.50)**. The median share associated with inserting ordinary text was 0.179.
Using only original clauses gave 0.655 (7 of 12 at or above 0.50). The shortened third clause was needed in 12 of 12 frames.
Keeping only gaps of at least 0.05 in magnitude gave 0.604 (6 of 9 at or above 0.50). The barrier increased the probability in one frame. Ratios can be unstable near zero.

The median probability was 0.695 without an insertion, 0.558 with the barrier and 0.632 with the median ordinary insertion. The shares use the paired changes within each frame.

In table order, the fillers were `and I have a blue book with me`, `and there is a book on the table` and `and there is a small blue book here`. All three matched the inserted token span, total length and surrounding tokens.

| Frame | No insertion | Barrier | Filler 1 | Filler 2 | Filler 3 | Gap | Barrier share | Originals only |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.782 | 0.599 | 0.813 | 0.745 | 0.870 | 0.183 | 1.170 | 0.983 |
| 2 | 0.919 | 0.927 | 0.885 | 0.851 | 0.937 | -0.009 | 4.825 | 6.817 |
| 3 | 0.478 | 0.468 | 0.526 | 0.250 | 0.728 | 0.010 | 5.655 | -7.850 |
| 4 | 0.821 | 0.816 | 0.834 | 0.815 | 0.818 | 0.005 | 0.224 | 1.613 |
| 5 | 0.724 | 0.516 | 0.622 | 0.635 | 0.586 | 0.208 | 0.508 | 0.541 |
| 6 | 0.801 | 0.678 | 0.805 | 0.739 | 0.806 | 0.122 | 1.039 | 0.769 |
| 7 | 0.231 | 0.147 | 0.443 | 0.130 | 0.331 | 0.083 | 2.202 | 1.669 |
| 8 | 0.583 | 0.103 | 0.393 | 0.235 | 0.569 | 0.480 | 0.604 | 0.439 |
| 9 | 0.667 | 0.615 | 0.616 | 0.424 | 0.679 | 0.051 | 0.017 | -1.862 |
| 10 | 0.194 | 0.007 | 0.152 | 0.037 | 0.089 | 0.186 | 0.441 | 0.470 |
| 11 | 0.847 | 0.791 | 0.766 | 0.798 | 0.922 | 0.057 | 0.135 | -0.150 |
| 12 | 0.588 | 0.376 | 0.686 | 0.635 | 0.641 | 0.213 | 1.248 | 1.339 |

### What did blocking attention remove?

Blocking prevents the final position from reading the inserted tokens directly. All 48 recorded pairs had zero attention on those tokens in every requested layer.
The table gives median shares of the original barrier gap. The final column subtracts the first filler effect from the barrier effect within each frame before taking the median.

| Layers blocked | Defined pairs | Barrier | First filler | Paired difference |
|---|---:|---:|---:|---:|
| 0–25 | 9 of 12 | 0.265 | 0.124 | 0.178 |
| 0–8 | 9 of 12 | 0.081 | 0.021 | 0.062 |
| 9–17 | 9 of 12 | 0.118 | 0.110 | 0.012 |
| 18–25 | 9 of 12 | 0.003 | 0.045 | -0.036 |

### Did copying the final position transfer the change?

| Position | Complete layers | First | Last | Every holding layer | Most recovery passes | Most specific passes |
|---|---:|---:|---:|---|---:|---:|
| Final position | 11 of 26 | — | — | Incomplete | 9 | 7 |

The two maximum counts can occur at different layers. A layer must pass both tests itself.

For the final position, no measurements arrived for layers 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13.

For the final position, coverage was partial at layer 14 (2 of 12 frames).

Hollow points show medians for incomplete layers, using only the available frames. Only complete layers count in the table.

![B1 median recovery and specific recovery by layer](../../data/exploratory/wording_circuits/figures/rerun_B1.svg)

## I20 · charley horse → muscle cramp

No measurements are available for a plot or a layer decision. Missing observations cannot establish a null.
This was the comparison case. Its earlier screen already showed a gap. We have no new test of whether that difference transferred between frames.

## Coverage, deviations and source

The CSV contains 2150 rows across 4 measured cases. The [fixed plan](wording_circuits_rerun_plan_20261215.md#deviations) records the runner limit and the shortened filler option. Only even intervening layers were scheduled. No attention heads were searched.

The base rows give token positions and unmodified results. Each layer row gives the three raw probabilities or KL values and the number of copied tokens for each donor. Attention rows record the blocked results and measured maxima. See the [handoff](wording_circuits_handoff_20261214.md) for job times and checks.

The [source CSV](../../data/exploratory/wording_circuits/rerun_stage2.csv) has SHA-256 checksum `ae6949bae734812b16f6374b84d6752c2f9b39670f16ad4469437c9d33fb954e`.
