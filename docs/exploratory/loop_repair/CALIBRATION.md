# What the ordinary facts allowed · exploratory

Locked on [cf8143d2](https://github.com/michaeldgreenphd/patientwords-engine/commit/cf8143d231702cce1fd8005ebe2709261af1b710), before the first health edit. The same 12 facts test changes of language, capital city and animal sound. For example, the recipient begins “Most people in France speak” and the source changes France to China. The target is “Chinese”. A completion of “Mandarin” earns no point under the frozen literal rule.

| Best phrase setting in each family | Physical layer | Passes | Switches to the target out of 12 | Also had the target in the source | Eligible for the next test |
|---|---:|---|---:|---:|---|
| Active state | 11 | 2+3 | 4 | 4 | No |
| Finished blocks | 14 | 2+3 | 11 | 10 | Yes |
| Both | 8 | 1+3 | 11 | 10 | Yes |
| Bank | 6 | into 2+3 | 2 | 2 | No |
| Retrieved messages | 8 | into 2 | 0 | 0 | No |
| Active state before loop | 5 | before | 5 | 5 | No |
| Finished blocks before loop | 5 | before | 2 | 2 | No |
| Both before loop | 5 | before | 10 | 10 | Yes |

The fifth column is a later check. It counts the switches in column four for which the unedited source also generated the specified target in that batch. It does not change the rule. All three eligible choices still clear six. No control produced a target switch in these eight settings. The bank beat all four controls in log odds on the eight facts with a defined positive gap, but switched just two of the twelve words. This is one reason to check the actual output separately.

Across 210 settings at both positions, 27 cleared six with the required checks. The [selection rule](CARRIERS.md) keeps one choice per family and position. A successful end-of-prompt transfer can simply copy the answer. Only the three selected phrase settings above can advance to the formal health test. The pre-loop copy changes the common starting state used by every pass. Its location precedes the passes even though all three can be affected. At layer 17 the two entries can be separated in the [diagnostic test](BOUNDARY.md). That layer is outside the selected middle-layer union of 8, 11 and 14.

Self-copies matched exactly on all 2,520 comparisons. The supplemental sweep included 9,240 checks before a change or at an untouched site. All passed. In separate batches, 284 of 288 comparisons of the bank with the preceding joint write gave the same first ID. All four disagreements occurred with different unmodified readings. At layer 23, every phrase copy left the final logits unchanged (180/180). All 48 deterministic complete copies at the last position exactly reproduced their source logits. The clinical test puts each entry and exit comparison in one forward computation.

Reproduce with `python -m scripts.loop_repair.report --verify`. See `stage3.results.calibration` in `results.json`, the `source_checks` fields of `active` and `carriers`, and the `ordinary_` rows in `stage3.csv`. The exact target list, switches and within-batch source words are in [the original](../../../data/exploratory/loop_repair/calibration.json) and [supplemental](../../../data/exploratory/loop_repair/carrier_calibration.json) calibration files.
