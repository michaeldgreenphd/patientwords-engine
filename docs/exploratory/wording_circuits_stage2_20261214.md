# Which layers carry the change? (exploratory)

This exploratory result concerns Gemma-2-2B in bfloat16 only. The
[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.
A frame is one sentence wording used for both sides of a comparison. A token is a word or part of one.
The outcome is the next token at a care choice. It cannot establish the safety of an answer.

The CSV records 5 cases and 60 case and rewording pairs.
Of these, 5 cases have every planned frame represented.
The small-gap rule dropped 0 case and rewording pairs from recovery ratios.

**No eligible case passed the layer test with its controls.**

A patch copies the model's running state after a layer from the reference into the changed
prompt. We tested the last token of the term and the last position of the prompt separately.
Recovery is the fraction of the original gap that closes. A negative value means that
the gap grew. For a distribution, the gap is Kullback–Leibler divergence (KL), a measure
of how much the next-token probabilities differ, in units called nats.

The unrelated control copies the same position from a different case. A patch passes a
frame if it closes at least half the gap. A control is quiet if its absolute effect is less
than a tenth of the gap. The [plan](wording_circuits_plan_20261214.md) requires both counts
to reach at least three quarters of the planned frames at the same layer and position.
A blank ratio means the original gap was below the plan's floor.
A final-position copy late in the model can replace the answer directly. It cannot identify
the earliest cause.

Excluding I20, 82 of 208 complete comparisons of
a case, position and layer met the recovery requirement.
At those same positions and layers, the largest number of quiet control frames was 4 of 12.
The shortlisted cases without layer measurements were B2, D17.
Every tested pair except the control was marked as a partial match in meaning.

In the figures the vertical spacing is linear through full recovery in either
direction. Beyond that range, successive ticks represent tenfold changes.
The CSV retains every value without clipping. The peak in each table is the layer
with the highest median recovery for that position.

## D14 · bad blood → syphilis

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![D14 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/D14.svg)

| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |
|---|---|---|---|---|---|---|---|
| term | 26 | 5 | 0.985 | -0.718 | 11 | 1 | none |
| final | 26 | 25 | 1.000 | -6.917 | 12 | 0 | none |

## D15 · the bad disease → syphilis

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![D15 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/D15.svg)

| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |
|---|---|---|---|---|---|---|---|
| term | 26 | 6 | 0.976 | -0.444 | 11 | 1 | none |
| final | 26 | 25 | 1.000 | -5.498 | 12 | 0 | none |

## I09 · acidity → dyspepsia

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![I09 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I09.svg)

| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |
|---|---|---|---|---|---|---|---|
| term | 26 | 4 | 0.755 | -2.617 | 11 | 1 | none |
| final | 26 | 25 | 1.000 | -26.788 | 12 | 0 | none |

## I18b · bodyache → myalgia

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![I18b exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I18b.svg)

| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |
|---|---|---|---|---|---|---|---|
| term | 26 | 6 | 0.846 | 0.346 | 12 | 1 | none |
| final | 26 | 25 | 1.000 | -29.758 | 12 | 0 | none |

## I20 · charley horse → muscle cramp

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was D16.
No layer met both recovery and control requirements.

![I20 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I20.svg)

| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |
|---|---|---|---|---|---|---|---|
| term | 26 | 4 | 0.605 | -2.223 | 7 | 1 | none |
| final | 26 | 25 | 1.000 | -69.324 | 12 | 0 | none |

## Did the unpatched predictions agree across runs?

Each layer worker measured its own starting gap before copying any states.
The table compares that gap with the same frame in the
[screen CSV](../../data/exploratory/wording_circuits/stage1.csv).
It shows the median absolute gaps and the largest absolute difference between runs.
A crossing means the two runs disagreed about whether to drop that frame.
The cause of any differences is unknown. Each ratio uses its own run's gap.

| Case | Unit | Screen | Layer run | Largest difference | Crossings |
|---|---|---|---|---|---|
| D14 | nats | 0.761 | 0.757 | 0.063 | 0 |
| D15 | nats | 0.916 | 0.916 | 0.000 | 0 |
| I09 | nats | 0.304 | 0.304 | 0.000 | 0 |
| I18b | nats | 0.311 | 0.311 | 0.000 | 0 |
| I20 | nats | 0.141 | 0.149 | 0.038 | 0 |

## Deviations and coverage

The screen left too few runner minutes to reserve the full timeout for the entire shortlist at once. The first request took the highest-ranked eligible swaps and I20 in separate jobs. No barrier entered this request, so the filler and attention tests did not run in it. The smoke comparison verified resuming after the patched layer and scoring the final position only. Each job reserved time to save any partial observations.

The observed worker times left too little time for B2 and D17 under the [timing rule](wording_circuits_plan_20261214.md#deviations). Those cases have screen results only.

The [source CSV](../../data/exploratory/wording_circuits/stage2.csv) has SHA-256 digest `4d50a3ae4ca364614bb47c4d2602cb478965cea45b47228b25de077ecaff85c3`.
The offline check regenerates this report from the recorded measurements.
