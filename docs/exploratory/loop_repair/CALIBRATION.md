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

Self-copies matched exactly on all 2,520 comparisons. The supplemental sweep included 9,240 checks before a change or at an untouched site. All passed. In separate batches, 284 of 288 comparisons of the bank with the preceding joint write gave the same first ID. All four disagreements occurred with different unmodified readings. At layer 23, every phrase copy left the final logits unchanged (180/180). All 48 deterministic complete copies at the last position exactly reproduced their source logits. The planned within-batch clinical comparison was [stopped](STOP.md).

Reproduce with `python -m scripts.loop_repair.report --verify`. See `stage3.results.calibration` in `results.json`, the `source_checks` fields of `active` and `carriers`, and the `ordinary_` rows in `stage3.csv`. The exact target list, switches and within-batch source words are in [the original](../../../data/exploratory/loop_repair/calibration.json) and [supplemental](../../../data/exploratory/loop_repair/carrier_calibration.json) calibration files.

## Which input reached pass three on ordinary facts?

Additional summary after the [clinical stop](STOP.md), without changing any choice. Use `stage3.results.calibration.boundary.fact_check`. At the end of pass two the previous-block copy affects the layer-11 entry that survives into pass three. The active output supplies the second entry. The table gives the median share of the original log-odds gap closed on eight facts with whole target and competitor pieces and a positive gap. It counts target-word switches on all twelve. Each copy has four controls. “Other” here means another fact. An unrelated fact cannot stand in for an emergency.

| At the phrase | Median share | Beat all four controls, of 8 | Word switches, of 12 |
|---|---:|---:|---:|
| Active state at exit 17 on pass 2 | −0.3% | 2 | 0 |
| Finished blocks at exit 17 on pass 2 | 31.6% | 8 | 1 |
| Both at exit 17 on pass 2 | 39.5% | 8 | 1 |
| Whole bank on entry to pass 3 | 39.5% | 8 | 1 |

The two-entry write and the bank transfer gave identical first IDs on all twelve and identical intended-versus-other log odds on all eight measurable facts. The finished-block share exceeded the active share on 8/8 at the phrase and 2/8 at the last position. For the earlier handoff, from pass one to two, the corresponding counts were 6/8 and 1/8. These comparisons use separate computations and each has its own unmodified rows. Do not add the single-entry estimates. The two entries can interact.

A pass-three change to the finished blocks at layer 17 switched 7/12 target words, compared with 0/12 on pass one and 1/12 on pass two. Applying it on passes two and three gave 11/12. The closing layers read the entire surviving set on pass three. There is no fourth pass. A change there cannot identify what was passed between loops. See `by_setting` for every setting, target switches and control medians and `at_exit` for the comparisons on each fact. This is a diagnostic on selected ordinary facts. The clinical effect is unknown.

## What did the existing Neuronpedia swaps show?

In the [archived study](https://github.com/michaeldgreenphd/patientwords-engine/blob/f86472f456f10b9dc8899294a435978d9f278c30/docs/exploratory/inkling_lens_results.md) the Jacobian and J++ swaps both switched 0/12 fact completions over visits 18–41, 0/12 over 30–41 and 5/12 over 30–46. None reached the frozen six. This method changes token directions across the prompt. It cannot distinguish the state being worked on from the two bank entries. All 36 archived condition swaps returned, but the original six examples had no qualifying first-word care loss on Inkling by our rule. All 36 alternative swaps were refused because the target was split. There is no estimate of a controlled recovery here. See `stage3.results.hosted_comparison.all_settings`, `stage3.results.calibration.hosted` and the `archival_swap` rows.
