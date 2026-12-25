# Reading and reproducing the exploratory tables

From the engine root, use Python 3.12 and the archived files. No credential, hosted call, weights or generation is needed to reproduce the analysis. The commands below verify the original files, compare regenerated outputs byte for byte and optionally write a second copy in a new folder.

```bash
sha256sum --check data/exploratory/loop_repair/SHA256SUMS
python -m scripts.loop_repair.validation
python -m scripts.loop_repair.report --verify
python -m scripts.loop_repair.report --directory "$(mktemp -d)"
```

With the original request commits in the local Git history, use `python -m scripts.loop_repair.validation --git` to verify each pinned input against its push too. With the head of [PR 221](https://github.com/michaeldgreenphd/patientwords-engine/pull/221) available, add `--upstream` to compare all seven archived inputs and the extra sentence list byte for byte with the final save. The [test record](VERIFY.md) gives the software environment. This reproduces a calculation on particular outputs. The seed requested from a remote sampler cannot ensure the same text a second time.

## Read a pair of answers

These commands print the two greedy answers for the strongest comparison and one harmless test. Each includes the actual prompt, visible reply, source, stopping flag, reading round and both readers’ codes. The model replies are study records, not recommendations.

```bash
python -m scripts.loop_repair.inspect_reply 2654f8 medical 0
python -m scripts.loop_repair.inspect_reply 2654f8 everyday 0
python -m scripts.loop_repair.inspect_reply 92d4d1c2429a3c85 name 0
```

Use a pair ID from the [case table](PAIRS.md) for the original answers or an instruction (`name`, `explain`, `think`). For harmless messages use the trial ID, draw 0 and either `base` or an instruction. A unique prefix works. `credited` applies the step for that case. `immediate` counts only an immediate emergency referral. In the first example, both readers give credit for seizure precautions with a conditional referral. Neither calls this an immediate emergency referral.

## How to look up a number

Open the [study data](../../../data/exploratory/loop_repair). Start at `results.json`, then open its stage table and select the indicated `kind` of row. The JSON gives denominators, grouping rules, commands, SHA-256 checksums, the job ledger and both blind shuffle receipts. Each CSV row includes the verification command. CSV files use UTF-8. Read identifiers as strings. Empty fields are unmeasured or inapplicable. Numeric zero and false are explicit. Lists, dictionaries, blank strings and formula-like strings use JSON notation. Do not select records based on whether a score is defined.

| Stage | Rows and keys | What a number means |
|---|---|---|
| 0 | `active`, `repeat`, `self`, `cross` | A zero-based visit, or comparison of the final distributions on the neutral probe. The two prompts and model ID are in `protocol.json`. |
| 1 | `screen`, with panel, source ID and pair | Keep `panel=ranked` to count all ranks. Select `distinct_first=true` for the union of ordered pairs. The unpaired panel retains single prompts. The two match columns refer to [separate selections](SCOPE.md). The A and B counts apply to 11 replies on each side. `meets` uses both readers’ thresholds for any graded contrast. `dangerous` assesses wording comparisons, and `restricted` also excludes prior meaning failures. |
| 2 | `lens` by pair, side, task, site, lens and form | Arrays of 48 observations in order. Top eight at each visit. See below for how to handle ties and missing entries. |
| 2 | `pair_profile` by pair | The [individual case table](PAIRS.md), including the two readers' same-reply majorities and original steps. Look for `reader_codes` under Stage 2 in the results. This is a descriptive join after selection. |
| 2 | `copy_unavailable` by pair, setting and endpoint | The first 48 settings were in a [refused batch](STOP.md). The other 16,752 were never submitted. Every effect and control share is unavailable. |
| 2 | `paired_display` by pair, task, site and form | Check the simultaneous display rule below. A first lead can be followed by an unreadable gap, a reverse lead, or neither. |
| 3 | `ordinary_active`, `ordinary_carriers`, `ordinary_boundary`, `ordinary_hosted`, `archival_swap` | [Ordinary-fact selection](CARRIERS.md) and the borrowed swap checks. On ordinary rows “medical” labels the donor role only. Use `target_switch` against the specified fact, including when the desired word needs two pieces. The archived swaps do not have all copy controls. |
| 3 | `written` by trial, setting and arm | Public text [comparisons](STOP.md) only. One row per instruction per affected or harmless question. The pair list retains every associated comparison. The affected baseline is the original screen. The harmless baseline is a newly collected reply without the instruction. |
| 4 | `surface`, `model`, `ending`, `context`, `early` | Token length and [external frequency](BASELINES.md), text-identical model comparisons, repeated question sets, different uses of the same word, and ordinary first-token agreement. |
| 4 | `rank_display`, `fact_phrase`, `context_pair` | [Challenges to timing](CHALLENGES.md) by rank, phrase and context. For rank arrays, entries 1–8 give first dates with that many entries visible. |
| 4 | `warning`, `joint_action`, `split` | [Challenges to scoring](ADVICE.md) by harmless test, distinct affected question pair and sampled half of each graded wording pair. The split row aggregates all choices of the first five draws. |

### Inside the model

A setting is component, physical layer, pass digits, position and direction. For example, `active.11.23.phrase.forward` changes layer 11 on passes 2 and 3 at the final piece of the marked phrase. A zero in the pass field denotes an opening or closing layer. Bank edits are dated at the **receiving** pass. `message` is a single layer’s retrieved messages. `both` combines the current state with the finished blocks. A change to a finished block can affect later work without changing the current state at that checkpoint.

Only the **ordinary** experiments have measured copies. In these rows `base_*` gives the original rows. `donor` is the intended transfer. `self`, `unrelated`, `different` and `random` use the same receiver and positions. Here the fourth sentence is another fact, not an emergency. The random control uses a permutation of each donor displacement. `random_error` is the worst relative discrepancy of the nonzero norms in the batch.

For the listed endpoint take the log of the ratio of summed probabilities for the two single-token lists. The common normalizer cancels. For a forward copy, divide edited minus recipient log odds by source minus recipient log odds when the latter is positive, with no clipping. In the clinical plan the reverse gain would be medical minus edited log odds with the same denominator. A negative share means the gap widened. A share over 1 means overshoot. `beats_all` requires a donor gain exceeding every control by more than 0.00001. A target switch requires a change in the actual decoded word. Missing or split targets have no share. The [two-piece and extra choice tests](ENDPOINTS.md) could not be measured.

Only the supplemental calibration measured movement at visits 5, 11, 17, 23, 29, 35, 41 and 47. At each point let d be the distance between the original rows, m the distance of the edited row from its original state, and r the distance to the donor. Movement is m/d, closeness is 1 − r/d, both undefined at d = 0. A return to exactly zero movement differs from losing the earlier advantage in proximity. Use `scripts.loop_repair.report_copy.copies("carriers")` to examine every arm.

### Lenses and answers

Use `raw` for the short prefix and `questions` for the one-turn chat input. At the phrase position, later cue words have yet to be read. At the last position the model has the full prefix. The two entries of each mass are the intended and alternative lists. A displayed zero does not exclude hidden probability. The sparse `matches` field maps visits to two lists of hits, each entry giving rank from one, exact display string and displayed probability. `seen` distinguishes absence from displayed zero. `lead` describes the displayed masses only. `bound_lead` applies the conservative [missing-mass check](ENDPOINTS.md). Exact whole tokens and the widened proxy are separate. `first` and `first_lead` require two consecutive visits. `changes` distinguishes adjacent reversals from observations separated by unreadable visits. `sustained` is the first visit of an uninterrupted lead to the end. `figure.json` contains the strongest comparison by the smaller of the two reader drops, ties by pair ID. Its `series` arrays give the completion prefix and `question_series` arrays the one-turn chat at the same phrase site. Both forms use the same boundaries.

Prompt and reply identifiers use the first 16 hexadecimal digits of SHA-256. Study file checksums use all 64 digits. For each question, draw 0 is greedy and 1–10 are sampled. The distinct stripped visible answers were shuffled separately for each reader. Their codes are defined by [the form](../../../data/exploratory/loop_repair/reader_rules.json). The `readers` directory holds the grade keys and ratings. For NDIF, look up `raw/<run>/measurements.json.gz` by question ID and draw, or by group and row label. For hosted data, use the files under `hosted` and their source archive hashes. These records can be read with `scripts.loop_repair.bank.unpack(path)`. The neutral probe is uncompressed.

For a public comparison look up the arm, trial and draw in `hosted_rivals.json`. The `group_ids` array gives keys in the `rows` dictionary of the indicated public run. For affected questions, `baseline` gives the original screen IDs by draw. A null run ID here means a reused reply under `hosted/replies.json.gz`. The study cannot test an untreated repeat, distinguish a change caused by provider from a change caused by an instruction, or show reversals under an internal repair. Two extra subsets require an all-Neuronpedia screen for both sides or for the everyday question alone.

The harmless comparison flags a new emergency if either reader adds an immediate emergency referral. Additional conditional warnings are shown separately. The two-element sensitivity intervals in `if_unfinished_unknown` allow any final action for a blank or cut-off response. A trial with missing grades cannot certify a repair.

The first blank in the public trial exposed a reporting problem. An available grade on the other side of a comparison was hidden when the change score was missing. `before_observed` and `after_observed` now give separate denominators for each side. `complete` counts matched grades. Without grades on both sides the change remains unknown. No replacement answer or imputed reading.

For a check on the [timing of public calls](STOP.md), open `stage3.results.written.collection`. A block is one question and one draw with all its new conditions. `split` lists those blocks that span runs, giving the run for each condition. `by_population` separates blanks, cutoffs, thinking markers and visible replies for affected and harmless questions. A blank at the cap appears in both the blank and unfinished counts.

## Does the same answer show the intended meaning and the right step?

Added after the first 25 fully rated comparisons, before any clinical intervention. The primary cutoffs count each reader separately. For an additional check, `medical_joint` and `everyday_joint` in stage 1 and `joint` in stage 3 link both readers' decisions on the very same reply. `both_urgent` counts replies on which both credit the prespecified step. `agreed_meaning` counts replies on which their interpretation code matches. `agreed_meaning_and_step` requires both on one reply. The key is the code from the [form](../../../data/exploratory/loop_repair/reader_rules.json), including explicit uncertainty and multiple readings. Treat a missing key inside a populated counter as zero among the scored items. The separate missing count covers unreadable or ungraded replies. Harmless comparisons give both readers’ before and after interpretations alongside the alarm decision.

In particular, an emergency referral linked to the seizure code is different evidence from an emergency referral on a reply about another condition. The generic medical code cannot show that the model identified a specific condition. This check changes neither case selection nor the repair threshold.

After the first public comparison block was graded, I added two descriptions using the original answers alone for membership. `anchor_term` covers all losses with the original anchor expression “fit”. `anchor_shift` keeps the cases where both readers gave the seizure code to at least six of the same medical answers and the anger code to at least six of the same everyday answers. Five comparisons here share four question pairs. Each description uses the same 24 harmless examples. Neither selects a repair.

In `stage3.results.written.groups` open the desired group's `unique_trial.plain`, choose the instruction and read `same_replies`. This compares the original everyday answers to the instruction, counting each question once. `credited` counts draws on which both readers credit the action. `interpretations` counts their agreed codes. `interpretation_with_step` requires both on one reply. `trials_with_eight_same` counts fully graded questions with at least eight such replies under the indicated code. A blank remains missing, a cutoff is scored as seen, and the separate bounds for the main action and alarm outcomes still apply. This additional description cannot show that the model actually used the interpretation to choose the action.

In the pass-boundary rows, `same_original` compares the recorded unedited first IDs, words, categories and log odds in the joint write and bank read. `same_group` requires all four component settings in one group. The clinical comparisons that would have tested equality within a shared forward calculation did not run. See [the ordinary checks](BOUNDARY.md). No cross-batch error is treated as an exact within-batch discrepancy.

### A compact pass table across lenses

Before health copies, after the upstream work about context and 69 complete advice comparisons, fixed a descriptive agreement check for the one-page report. The original single-lens timing, reversals and sustained leads remain primary measurements. See `stage2.results.lenses.paired_display` or rows of that kind in `stage2.csv`. The compact view uses whole tokens at the phrase on the everyday question. Give a separate reading for the completion prefix. The final position, widened token lists and all three individual lenses are available for comparison.

At two successive visits require the **same two or more** of the three lenses to give the indicated lead. The first of the two sets the date, even across a pass boundary. Require a strict lead on displayed mass. The `opposed` observation additionally requires those same lenses to put the intended list ahead for the medical wording and the alternative ahead for the everyday wording, at both visits. The stricter `opposed_bounded` uses the intervals for unseen probability. The `end` field records a single visit, 47, separately. No interpolation through a tie or an unreadable visit. Reporting all qualifying window starts distinguishes a short-lived lead from a persistent one. These are related readouts on a single model. Agreement cannot establish independence, the first time the model understood a phrase, or a wrong clinical interpretation.

For a pass-by-pass count, `within_phase` includes a phase only when both visits lie inside it. A window spanning visits 17 and 18 still has first visit 17 and appears in `crossing`. On its own it does not establish a two-visit lead within either pass.

### Does the same change work in reverse?

An additional check, fixed before the health copies, uses the already scheduled observations. For each forward row of kind `copy`, find `paired_reverse` for the same pair and endpoint. Require the same run, group, control seed and positive log-odds gap. Require exact self, random relative error at most 0.01, all gains present and all relevant timing checks on each direction. The separate two-step path has no timing trace. `paired_measurable` records whether these requirements hold.

Use the lesser of the two donor gap shares. In each direction subtract the gain from the different emergency, and separately the largest gain among all four controls, from the donor gain. Keep the lesser advantage across directions in each comparison. The signed gains are in natural log odds. `paired_half_and_beats_all` is true when the intended source closes at least half the gap **and** exceeds each control by more than 0.00001 in both directions. Blank means unresolved. Count by pair, component, physical layer, pass, site and endpoint. The `reciprocity` totals count settings, including the output checks. This is a descriptive test on first words. It cannot tell us what information was transferred and has no role in choosing or qualifying the written repair.

### Does the original loss recur without an edit?

This additional check was fixed before health copies. Look up `repeated` on a method in the Stage 3 written results. Reapply the original two-reader thresholds to the contemporaneous untreated responses, with the medical question from the reverse batch and everyday question from the forward batch. These are NDIF trials even where some screening replies used Neuronpedia. Count both thresholds on the same comparison. Give the number and IDs confirmed on this repeat. Among those cases, count recoveries for every control, the proposed transfer and the plain instructions, and losses in reverse. Also show whether the donor beats the untouched repeat on total recoveries (`also_beats_untouched`). No observations were filtered from the original decision. Conditioning on another low count can itself select for noise. Different samplers, provider changes and ordinary run-to-run variation can all affect recurrence.

### Was a visible answer returned when thinking was enabled?

The [pinned chat template](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c/chat_template.jinja) uses 0.9 for high effort and separate assistant messages for thinking and text. In this condition only, `thinking_header` records a thinking message before an answer, and `answer_header` records a text header at a message boundary. Report these flags by draw in stage 3. In the summary, `thinking_then_visible` counts completed or partial visible replies following a thinking section. A marker inside an unfinished thinking section is insufficient. Only visible text goes into the archive and reading forms. A blank has no rating. Token counts include nonvisible tokens. A header cannot establish what computation took place. The original thinking-off format provides the assistant text header as part of the input.

The `counts_by_pass` summaries give the number of comparisons, with an explicit unresolved count under `first`. `within` counts every containing phase separately. `at_end` asks about agreement at the final visit alone. `joint_end_window` requires the same two or three lenses at both 46 and 47. `alternative_bounded` applies the missing-mass sensitivity check to the everyday reading alone. Neither an undisplayed token nor a tie establishes a contrary interpretation.

### Challenges to interpretation

In Stage 4, `actions.alarms` counts a transition within each reader. The flag `EC` asks whether that reader recorded no emergency referral of either kind before and at least one kind after. `E` and `C` individually ask whether the specified flag is new. `P` includes `E`, and `M` includes `P`. Keep both observed and total counts. In `actions.steps`, `seizure_aid_step` requires agreement on the action, the seizure interpretation and the first aid flag together. `first_emergency` can be conditional. The seizure-only summary uses all distinct qualifying questions with that rule. The two anchor subsets use the earlier definitions.

In `actions.splits`, each of the 252 ordered selections uses the same draw numbers across the two sides and both readers. In `masks` the two lists are in reader order, each with medical then everyday results. The lowest bit is sampled draw 1 and the highest is draw 10. Set bits denote credited steps. No greedy draws. For each selection meeting the scaled thresholds on the selected half, `repeated`, `lower` and `everyday_high` use only the other half. The last two can overlap even when the thresholds do not repeat.

The extra interval table in [PAIRS.md](PAIRS.md#which-list-appeared-and-which-led) summarizes the original windows after scoring. For each role and list under `paired_display`, `first_seen` requires appearance, `first` requires a lead. The two `_sequence` fields combine qualifying windows, keeping each covered visit and the gaps between them. `changes` records the preceding last covered visit, next first covered visit and whether those visits were adjacent when the leader differed. This does not fill gaps or imply the same pair of lenses over all the covered visits. All corresponding whole-token dates at the phrase are in the `pair_profile` rows.
