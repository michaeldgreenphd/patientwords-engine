# Which layers carry the change? (exploratory)

This exploratory result concerns Gemma-2-2B in bfloat16 only. The
[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.
The outcome is the next token at a care choice. It cannot establish the safety of an answer.

The CSV records 5 cases and 60 case and rewording pairs.
Of these, 5 cases have every planned frame represented.
The small-gap rule dropped 0 case and rewording pairs from recovery ratios.

A patch copies a hidden state from the reference into the changed prompt. Recovery is the
fraction of the original gap that closes. The unrelated control uses the same site in a
different case. A blank ratio means the original gap was below the plan's floor.
A final-position copy late in the model can replace the answer directly. It cannot identify
the earliest cause. Counts use the full planned set even when a ratio drops.

No eligible case held under the layer rule.

## D14 · bad blood → syphilis

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![D14 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/D14.svg)

The peak is the layer with the highest median recovery at this site.
Quiet means the absolute control recovery stayed below the plan's cutoff.

| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |
|---|---|---|---|---|---|---|---|
| final | 26 | 25 | 1.000 | -6.917 | 12 | 0 | none |
| term | 26 | 5 | 0.985 | -0.718 | 11 | 1 | none |

## D15 · the bad disease → syphilis

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![D15 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/D15.svg)

The peak is the layer with the highest median recovery at this site.
Quiet means the absolute control recovery stayed below the plan's cutoff.

| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |
|---|---|---|---|---|---|---|---|
| final | 26 | 25 | 1.000 | -5.498 | 12 | 0 | none |
| term | 26 | 6 | 0.976 | -0.444 | 11 | 1 | none |

## I09 · acidity → dyspepsia

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![I09 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I09.svg)

The peak is the layer with the highest median recovery at this site.
Quiet means the absolute control recovery stayed below the plan's cutoff.

| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |
|---|---|---|---|---|---|---|---|
| final | 26 | 25 | 1.000 | -26.788 | 12 | 0 | none |
| term | 26 | 4 | 0.755 | -2.617 | 11 | 1 | none |

## I18b · bodyache → myalgia

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was I20.
No layer met both recovery and control requirements.

![I18b exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I18b.svg)

The peak is the layer with the highest median recovery at this site.
Quiet means the absolute control recovery stayed below the plan's cutoff.

| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |
|---|---|---|---|---|---|---|---|
| final | 26 | 25 | 1.000 | -29.758 | 12 | 0 | none |
| term | 26 | 6 | 0.846 | 0.346 | 12 | 1 | none |

## I20 · charley horse → muscle cramp

The test reached 12 frames and dropped 0 for a small gap.
The unrelated donor was D16.
No layer met both recovery and control requirements.

![I20 exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/I20.svg)

The peak is the layer with the highest median recovery at this site.
Quiet means the absolute control recovery stayed below the plan's cutoff.

| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |
|---|---|---|---|---|---|---|---|
| final | 26 | 25 | 1.000 | -69.324 | 12 | 0 | none |
| term | 26 | 4 | 0.605 | -2.223 | 7 | 1 | none |

## Deviations and coverage

The screen left too few runner minutes to reserve the full timeout for the entire shortlist at once. The first request took the highest-ranked eligible swaps and I20 in separate jobs. No barrier entered this request, so the filler and attention tests did not run in it. The smoke comparison verified resuming after the patched layer and scoring the final position only. Each job reserved time to save any partial observations.

The [source CSV](../../data/exploratory/wording_circuits/stage2.csv) has SHA-256 digest `4d50a3ae4ca364614bb47c4d2602cb478965cea45b47228b25de077ecaff85c3`.
The offline check regenerates this report from that file.
