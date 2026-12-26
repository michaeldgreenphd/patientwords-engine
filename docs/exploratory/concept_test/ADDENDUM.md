# Exploratory calibration check • added after Stage 1

Requested 2026-12-23, after the Stage 1 outcomes were known, before the final summary. The original [plan](PLAN.md), [calibration prompts](../../../data/exploratory/concept_test/calibration.json), [lock](../../../data/exploratory/concept_test/calibrated.json) and all Stage 1 measurements stand. This check cannot select settings or change a pass.

The original positive control exchanged two ideas across the entire prompt. Stage 1 wrote one coordinate at the term. To see whether that narrower operation works even on familiar facts, repeat all 12 nonmedical prompts in all three models using the already chosen band, strength and unit final step.

1. Replace the original idea with its paired new idea to make a donor prompt. Check that only the one marked token differs. Keep the original as recipient. Use the original model, lens and self-copy checks.
2. At just that token, write the projection on the **new idea** toward its value in the clean donor at each chosen block, exactly as for the term write. Leave the old coordinate alone except for any overlap. No explicit erase, two-way swap, other position or answer-position edit.
3. Run plain and protected trajectories separately in the same batch. In the latter, remove the component of the step in the span of the old and desired answer directions for that prompt, without rescaling. These two tokens are the answer lists here.
4. Count any top-token change, changes to the desired answer, and original-answer to desired-answer switches separately. Also report whether replacing the idea in the text gets the desired answer. Keep every prompt even if the original prediction differs from the expected answer.
5. Define L as log probability of the desired answer minus log probability of the original answer. The gap is L(donor) − L(original). Report (L(write) − L(original)) / gap for each positive gap, unclipped. Show the median and mean, plus the ratio of summed changes to summed gaps, across positive gaps. Nonpositive gaps stay in the counts with an undefined share. The original Stage 0 random gate and the Stage 1 decision rule do not apply to this added diagnostic.

A narrow write that seldom changes known answers limits the interpretation of a negative condition write. No new threshold is fitted here.

The SHA-256 of `stage1.csv` before this check is `c35ffa6c2505fb32dbc7f75fdc3538215f451086432e58f24724bfc0cbb89c7f`. The Stage 1 receipt digest is `0a8edaba52de028050c1f76e8aab152454471dc51616693fb153c7566c32d012`.
