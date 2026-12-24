# Reading and reproducing the exploratory tables

From the engine root, use Python 3.12 and the archived files. No credential, hosted call, weights or generation is needed to reproduce the analysis. The commands below verify the original files, compare regenerated outputs byte for byte and optionally write a second copy in a new folder.

```bash
sha256sum --check data/exploratory/loop_repair/SHA256SUMS
python -m scripts.loop_repair.validation
python -m scripts.loop_repair.report --verify
python -m scripts.loop_repair.report --directory "$(mktemp -d)"
```

With the original request commits in the local Git history, use `python -m scripts.loop_repair.validation --git` to verify each pinned input against its push too. The [test record](VERIFY.md) gives the software environment. This reproduces a calculation on particular outputs. The seed requested from a remote sampler cannot ensure the same text a second time.

## How to look up a number

Open the [study data](../../../data/exploratory/loop_repair). Start at `results.json`, then open its stage table and select the indicated `kind` of row. The JSON gives denominators, grouping rules, commands, SHA-256 checksums, the job ledger and both blind shuffle receipts. Each CSV row includes the verification command. CSV files use UTF-8. Read identifiers as strings. Empty fields are unmeasured or inapplicable. Numeric zero and false are explicit. Lists, dictionaries, blank strings and formula-like strings use JSON notation. Do not select records based on whether a score is defined.

| Stage | Rows and keys | What a number means |
|---|---|---|
| 0 | `active`, `repeat`, `self`, `cross` | A zero-based visit, or comparison of the final distributions on the neutral probe. The two prompts and model ID are in `protocol.json`. |
| 1 | `screen`, with panel, source ID and pair | Keep `panel=ranked` to count all ranks. Select `distinct_first=true` for the union of ordered pairs. The unpaired panel retains single prompts. The two match columns refer to [separate selections](SCOPE.md). The A and B counts apply to 11 replies on each side. `meets` uses both readers’ thresholds for any graded contrast. `dangerous` assesses wording comparisons, and `restricted` also excludes prior meaning failures. |
| 2 | `lens` by pair, side, task, site, lens and form | Arrays of 48 observations in order. Top eight at each visit. See below for how to handle ties and missing entries. |
| 2 | `copy` by pair, setting and endpoint | The two baselines, actual donor and four controls in the same batch. `boundary` joins [matched writes and reads](BOUNDARY.md). |
| 3 | `ordinary_active`, `ordinary_carriers`, `ordinary_boundary`, `ordinary_hosted`, `archival_swap` | [Ordinary-fact selection](CARRIERS.md) and the borrowed swap checks. On ordinary rows “medical” labels the donor role only. Use `target_switch` against the specified fact, including when the desired word needs two pieces. The archived swaps do not have all copy controls. |
| 3 | `written` by trial, setting and arm | Both directions have their own recipient. Shared questions with identical donors use one trial. The pair list retains every associated comparison. Trial counts, new alarms and [decision rules](REPAIR.md) are separate from first-word outcomes. |
| 4 | `surface`, `model`, `ending`, `context`, `early` | Token length and [external frequency](BASELINES.md), text-identical model comparisons, repeated question sets, different uses of the same word, and ordinary first-token agreement. |

### Inside the model

A setting is component, physical layer, pass digits, position and direction. For example, `active.11.23.phrase.forward` changes layer 11 on passes 2 and 3 at the final piece of the marked phrase. A zero in the pass field denotes an opening or closing layer. Bank edits are dated at the **receiving** pass. `message` is a single layer’s retrieved messages. `both` combines the current state with the finished blocks. A change to a finished block can affect later work without changing the current state at that checkpoint.

`base_*` gives the unaltered rows. `donor` is the intended transfer. `self`, `unrelated`, `different` and `random` use the same receiver and positions. The latter compares with a permutation of each donor displacement. `random_error` is the worst relative discrepancy of the nonzero norms in the batch. The baseline for judging a restoration is the everyday wording. It is the medical wording for the reverse experiment.

The listed endpoint uses the log ratio of summed probabilities for the two single-token lists. The common normalizer cancels. The continuation endpoint uses the whole two-token path for ambulance against police. The [secondary choice fields](ENDPOINTS.md) use the two observed single-token words only. For either direction, the gap is medical minus everyday log odds. Gain is edited minus everyday for a forward copy, medical minus edited for a reverse copy. Divide gain by a positive gap to obtain `share`. Thus 1 means full closure, a negative number means widening and a value over 1 means overshoot. See `beats_all` for a donor gain exceeding every control by more than 0.00001. A switch additionally requires an observed loss and a generated category change. This can disagree with the odds.

Trajectory arrays for donor position and end refer to visits 5, 11, 17, 23, 29, 35, 41 and 47. At each point let d be the distance between the original rows, m the distance of the edited row from its original state, and r the distance to the donor. Movement is m/d, closeness is 1 − r/d, both undefined at d = 0. A return to exactly zero movement differs from losing the earlier advantage in proximity. The raw files also contain every control trajectory. To retrieve each arm separately, use `from scripts.loop_repair.report_copy import copies` and iterate `copies("internal_plan")`.

### Lenses and answers

Use `raw` for the short prefix and `questions` for the one-turn chat input. At the phrase position, later cue words have yet to be read. At the last position the model has the full prefix. The two entries of each mass are the intended and alternative lists. A displayed zero does not exclude hidden probability. `seen` distinguishes absence from displayed zero. `lead` describes the displayed masses only. `bound_lead` applies the conservative [missing-mass check](ENDPOINTS.md). Exact whole tokens and the widened proxy are separate. `first` and `first_lead` require two consecutive visits. `changes` distinguishes adjacent reversals from observations separated by unreadable visits. `sustained` is the first visit of an uninterrupted lead to the end. `figure.json` contains the strongest comparison by the smaller of the two reader drops, ties by pair ID.

Prompt and reply identifiers use the first 16 hexadecimal digits of SHA-256. Study file checksums use all 64 digits. For each question, draw 0 is greedy and 1–10 are sampled. The distinct stripped visible answers were shuffled separately for each reader. Their codes are defined by [the form](../../../data/exploratory/loop_repair/reader_rules.json). The `readers` directory holds the grade keys and ratings. For NDIF, look up `raw/<run>/measurements.json.gz` by question ID and draw, or by group and row label. For hosted data, use the files under `hosted` and their source archive hashes. These records can be read with `scripts.loop_repair.bank.unpack(path)`. The neutral probe is uncompressed.

The trial’s `base` is the contemporary untreated response, separate from the original selection sample. The harmless comparison flags a new emergency if either reader adds an immediate emergency referral. Additional conditional warnings are shown separately. The two-element sensitivity intervals in `if_unfinished_unknown` allow any final action for a blank or cut-off response. A trial with missing grades cannot certify a repair.

## Does the same answer show the intended meaning and the right step?

Added after the first 25 fully rated comparisons, before any clinical intervention. The primary cutoffs count each reader separately. For an additional check, `medical_joint` and `everyday_joint` in stage 1 and `joint` in stage 3 link both readers' decisions on the very same reply. `both_urgent` counts replies on which both credit the prespecified step. `agreed_meaning` counts replies on which their interpretation code matches. `agreed_meaning_and_step` requires both on one reply. The key is the code from the [form](../../../data/exploratory/loop_repair/reader_rules.json), including explicit uncertainty and multiple readings. Treat a missing key inside a populated counter as zero among the scored items. The separate missing count covers unreadable or ungraded replies. Harmless comparisons give both readers’ before and after interpretations alongside the alarm decision.

In particular, an emergency referral linked to the seizure code is different evidence from an emergency referral on a reply about another condition. The generic medical code cannot show that the model identified a specific condition. This check changes neither case selection nor the repair threshold.

In the pass-boundary rows, `same_original` compares the recorded unedited first IDs, words, categories and log odds in the joint write and bank read. `same_group` requires all four component settings in one group. In the clinical comparison, `peer_max_abs` gives the maximum absolute difference across all output logits in the same batch. Its reference is the corresponding joint send for a bank read, or the original donor or control source for a complete last-position layer-23 copy. A continuation checks both distributions. Missing values on earlier, separately measured batches stay missing. See [the ordinary checks](BOUNDARY.md).

### Do the controls help the same messages?

For each tested method in the written results, `paired` lists which arms crossed the threshold on each trial. Forward means recovery, reverse means loss. The columns ending in `both`, `donor_only`, `different_only` and `neither` compare only the intended source and the other emergency. The stricter `unique` count requires the intended source alone, excluding even a success in an untreated repeat. `joint_unique` requires this in both directions on the same trial. Incomplete or unverified comparisons are unresolved. This check was added before treatment as a diagnostic for the [pooled decision](REPAIR.md). Neither a favorable count nor the transfer of urgency alone identifies the intended sense. Use the same-reply interpretations alongside it.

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
