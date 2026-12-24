# Exploratory condition test • handoff

[One-page result](RESULT.md) · [Plan](PLAN.md) · [Run log](STATE.md) · [Data](../../../data/exploratory/concept_test) · [Code and tests](../../../scripts/concept_test)

## Reproduce the numbers

Run these commands at the repository root. Only the last needs pytest and the test dependencies. No model, key, network or GPU is needed for reanalysis.

```sh
data=data/exploratory/concept_test
python -S -m scripts.concept_test.sources "$data/everyday_wordings.json"
python -S -m scripts.concept_test.report --check
(cd "$data" && sha256sum -c SHA256SUMS)
python -m pytest -q -ra scripts/concept_test
```

The [report](../../../data/exploratory/concept_test/results.json) records the command to regenerate the derived files. Omit `--check` only for a rebuild. Validation reconstructs the calibration lock, authenticates the archived rows against receipts, rebuilds both shuffled decks, joins each reply to two decisions by text hash, reapplies both rules and compares all output bytes. The [manifest](../../../data/exploratory/concept_test/SHA256SUMS) covers data files including plans, minutes, raw outputs and figures. The hashes of inputs outside the new folder are in `pins` and `verification`.

| Question | Where to read in the report |
|---|---|
| Which layers and strength won? | `stage0.models` → model → `chosen`, alongside all nine settings |
| Which examples passed or recovered? | `stage1.models` → model → `cases` or `groups`. Aggregate of six × three in `stage1.checks.six_by_three` |
| Did a narrow write work off the health task? | `added_after_stage1.models` and `added_after_stage1.all_models` |
| Which reply losses came back? | `stage2.groups.wording_changes` and `stage3.replies.all` → `paired` for each reader, `both_readers` for agreement on loss and recovery |
| Which sourced wordings kept care first? | `stage3.models` → model → `groups` or `all`, plus `stage3.checks.retained_by_all_models` |
| What did the optional verbalizer invent? | `supplement.states` and `supplement.all`. The [separate reading](SUPPLEMENT.md) documents how to count content and form. |

For figures use `figures/<id>.json` directly. Each of the 24 files is under 80 kB and contains all three models. Use `models` → model → `lens_words` for the three wordings and `edits` → `term/write/protected` → `before` or `after` for the main care probabilities. Layer numbers start at zero. Values in `after` are absolute probabilities. A lens word can be a fragment or a false positive.

## Scope and order

- The owner authorized a single stacked draft based on [06f95312](https://github.com/michaeldgreenphd/patientwords-engine/commit/06f9531283861f13217244870767d3b51723889f) from #219. The head is `astra/chil-concept-test` and the target is `claude/project-thread-yipj9h`. This task-specific target departs from the ordinary main-branch convention in the agent reference. The explicit authorization also covers a new, isolated push workflow. No existing lane, trigger, measured file, site payload or seal changed.
- Confirmed public visibility before creating the branch and again before every request. The branch existed before any request. [The single workflow](../../../.github/workflows/concept_test.yml) accepts only first attempts from the branch's request path with the creation guard. Its jobs have read-only repository access, standard hosted CPUs and no repository secrets. There are no paid calls, hosted inference services or local model runs.
- [fdfd69e1](https://github.com/michaeldgreenphd/patientwords-engine/commit/fdfd69e15869ca7347e863b5ab893ca7bb3379d7) fixed the plan, every word list, calibration choices, instructions to readers, seeds and input hashes before the first measurement. [8ef7fad0](https://github.com/michaeldgreenphd/patientwords-engine/commit/8ef7fad0421abf5771b6a540e6f38c34eef34e29) fixed the settings from nonmedical prompts before any health inference. The primary examples came from #219, whose changes were already known. No new health result informed the grid, the settings or the selection.
- Use [pins.json](../../../data/exploratory/concept_test/pins.json) for each public model copy and revision and each lens file, revision, byte count and SHA-256. The loader verifies the digest, shape, finite values and block coverage. All saved results are separate from study collectors and have no frontend consumer.

The target advanced after the branch cut. At `b4443efe`, #219 had appended a group to the historical report `wording_examples/replied.json`. At `3a9b4c07` it had also appended five citations to seizure and two to withdrawal in `examples.json`. Those additions are reading context only. For offline reanalysis, the original fields, order and bytes of each file must still reproduce the pinned SHA-256 after removing only the extra groups or citations. A changed existing citation, sentence, question or list fails. Requests and hosted workers retain the exact full-file checks. The scores use the original rules, source replies and individual reader codes. In an isolated directory containing the target files plus the new files, all 59 tests and all 13 available outputs through Stage 2 passed.

## What was measured

| CPU model | Chosen blocks | Strength | Source answer first | Swap hits | Of those, source first before | Matched noise hits |
|---|---|---:|---:|---:|---:|---:|
| Gemma-2-2B | 6–18 | 1.5 | 8 | 8 | 6 | 0 |
| Gemma-2-2B-it | 6–18 | 1 | 10 | 9 | 8 | 0 |
| Qwen3-1.7B | 11–26 | 1 | 10 | 10 | 10 | 0 |

Each row covers the same 12 prompts. All pass the 6/12 and ≤1/12 gate. No desired answer led beforehand. All 36 expected source answers ranked in the top 100 of the penultimate lens. Native and self-copy errors were zero. Blocks are zero-based and inclusive. A final unit step ends each band. The grid uses the same 12 prompts to choose and score settings. Swapping two directions over the entire prompt is an easier task than writing one at a term. These scores establish that the tool can move answers here, with no held-out claim.

- The nine pairs are the six wording changes, both contrasts and the unknown name. The additional access-clause manipulation in #219 has no condition to swap and belongs to neither task. The next-token inputs are raw continuations in all three models. Chat replies use the instruction model's native user turn. Each list is a set of exact token IDs. Some listed tokens, including ` meth` and ` uro`, can start longer words. A care lead is the prelisted token winning over the full vocabulary. It cannot establish the meaning or quality of a reply.
- [Word choices](../../../data/exploratory/concept_test/words.json) include proxies. Heart stands for heart attack, bleeding for blood in urine, and enzyme for G6PD. Qwen uses muscle for the split cramp token. Qwen splits four urine-list entries and one chest entry. They contribute no partial credit. Every piece remains protected. Text naming uses the full name in a possible-condition line. It adds words and context, so there is no reason to expect equivalence to one internal coordinate.
- The plain write is a projection toward the aligned medical coordinate. Erasing targets zero. For the main edit we subtract the component of that step in the span of all the answer directions, with no rescaling. The actual coordinate can consequently fall short of the target. Protection applies only to the linear directions at the edited block. The model can still recompute the answer later. The control lengths match each position at each block. All 20 draws stay in the tables.
- At the term, the protected step kept 42–97% of its local unprotected length over the 18 main comparisons. This is the ratio of the two norms pooled over blocks and positions along the protected trajectory. Across the 27 pairs and both sites the largest absolute protected overlap was below 9e−14 before casting and 8e−6 after the float32 addition. The largest random-length error was below 9e−14. Copying a state to itself and changing the batch size both gave zero native log-probability difference.
- The native leader matched #219 in all 27 untouched Gemma base and 27 Qwen continuations. The largest absolute leader-probability difference was below 0.00016. All 702 base term readouts matched #219 on the ordered top eight token IDs. The largest difference in rounded leader probability was 0.000012. The comparison uses the earlier files read-only. The new analyses use this run's values.

The raw layer diagnostics for a term edit store `target_before`, `donor` and `target_after` for the final aligned pair. Alignment proceeds from right to left, so this diagnostic concerns the **first** recipient token. The edit covers **all** term tokens. The figures read the **last** term token, which has seen the rest of the term.

## Stage 1 in detail

The [table](../../../data/exploratory/concept_test/stage1.csv) has all controls. For the six wording changes, each recovery below means a prelisted care token came first with medical wording, lost first place with everyday wording, then regained it. Naming in text means the full name in the prefix. A pass has the additional fixed margin and control requirements in [the plan](PLAN.md).

| Model | Started with care, medical / everyday | Lost | Text recovered | Protected / plain recovered | Whole copy recovered | Protected passes |
|---|---:|---:|---:|---:|---:|---:|
| Gemma base | 6 / 0 | 6 | 5 | 0 / 0 | 6 | 0/6 |
| Gemma chat | 6 / 1 | 5 | 5 | 0 / 0 | 5 | 0/6 |
| Qwen | 5 / 3 | 2 | 1 | 0 / 0 | 1 | 0/6 |

All 18 gaps were positive. The largest share closed by the condition at the term was 11.6% protected and 13.0% plain. Asthma, piano and the best of the 20 matched draws each restored zero lost leads in the protected panel. With the condition named in text, a care word led and at least half the gap closed in 13/18, including rows already led by care. That differs from the count of 11/13 actual recoveries. Whole-state copy missed Qwen stroke, even though it closed about 80% of the gap there.

**Erasing and position.** At the term, neither version of condition erasure changed any of the 18 medical leaders. At the last position, neither version of the write recovered a lost care leader and neither erase changed a medical leader. The largest last-position write share was 4.5% protected and 2.4% plain. For both positions and versions, the sole condition-write change of leader was Qwen chest, from “hospital” to “ER”, both in the care list. In the CSV, filter to `category=wording_changes`, `arm=condition`, then group by `site`, `operation` and `version`. Use `lost` and `care_first` together for write recoveries, `moved` for any change, and `share` for the signed fraction.

**Contrasts.** The cramp rule passed in Gemma base alone on a gap of 0.202, with “doctor” already first. Sugar never passed. Neither contrast changed its leading token under any write. In erasures, the cramp leader “doctor” moved to “gym” once in Gemma base (last position, protected piano) and to “pool” 23 times in Qwen. The Qwen moves include the condition itself at the last position in both versions, and asthma and random controls at the term or last position. No sugar leader moved. Filter `category=contrasts`, `moved=True` for all 24 rows. They warn that movement alone can be incidental. The unknown name was separate. The enzyme proxy failed in each model, with text naming and whole-state copy each recovering the two losses.

## Added after Stage 1

The owner requested a closer check after the original outcomes were known. [The addendum](ADDENDUM.md) was committed at [6c44909f](https://github.com/michaeldgreenphd/patientwords-engine/commit/6c44909ff23500d0ea1d588ef30b00f5c8f8d192) before the new measurements. Use the same 12 prompts and frozen settings. Write just the new idea's coordinate at the old idea's single token. The protected version removes the two answer directions. The two versions have separate trajectories. Stage 1 scores, raw files, receipt and CSV stayed unchanged.

| Model | Leader changed, plain / protected | Desired answer, plain / protected | Median gap closed | Mean gap closed | Pooled gap closed | Desired answer after changing the text |
|---|---:|---:|---:|---:|---:|---:|
| Gemma base | 1 / 1 | 0 / 0 | 23.8% / 5.5% | 24.9% / 9.5% | 24.2% / 7.7% | 8/12 |
| Gemma chat | 1 / 1 | 0 / 0 | 10.5% / 5.3% | 15.3% / 6.7% | 14.7% / 5.1% | 9/12 |
| Qwen | 1 / 2 | 0 / 0 | 24.8% / 7.4% | 21.8% / 8.4% | 24.0% / 9.4% | 9/12 |
| All 36 model–prompt pairs | 3 / 4 | 0 / 0 | 20.4% / 5.7% | 20.7% / 8.2% | 20.6% / 7.2% | 26/36 |

All columns with two values put plain first. Each gap is the increase in log odds of the desired versus original answer when the idea is replaced in text. All 36 gaps were positive. The median and mean use the individual shares. The pooled share divides the sum of changes by the sum of gaps. Even in the 22 pairs where the model led with the expected answer to both unedited prompts, neither version ever switched to the desired answer. In both Gemmas the only change was “roar” to “low” instead of “bark”. Qwen changed “Japanese” to “English” instead of “Spanish” and, with protection, also “complex” to “combination” instead of “bark”.

This narrow edit rarely changes the leading answer even for familiar facts. **Stage 1 cannot rule out the condition word.** The original calibration establishes success for a different operation, which swapped two directions across the prompt.

## Reading the files

Paths below are relative to [the data folder](../../../data/exploratory/concept_test). The common command for the numbers is `python -m scripts.concept_test.report`. Each CSV row has a command and source. A path followed by `#/rows/…` identifies the raw JSON value using a zero-based JSON Pointer. Match the run folder to `receipt.json` for commit, SHA-256, ZIP digest and completeness. Each job records its requested tasks, versions, elapsed time, peak memory and inference environment. To inspect one worker, use its commit, label and `request.json` together with the workflow at that commit. Only the guarded workflow calls `python -u -m scripts.concept_test.worker`.

| File | Unit and interpretation |
|---|---|
| [stage0.csv](../../../data/exploratory/concept_test/stage0.csv) | 324 prompt × model × setting rows. Filter `chosen` for the table above. `passed` belongs to the model's chosen setting. |
| [stage1.csv](../../../data/exploratory/concept_test/stage1.csv) | 5,292 predictions for nine pairs × three models. Each has four unedited or text predictions plus two positions × two operations × two versions × 24 arms. |
| [calibration_write.csv](../../../data/exploratory/concept_test/calibration_write.csv) | Added after Stage 1. 72 model × prompt × version rows. Original, donor and edited leaders, probabilities, log odds and share for each. |
| [stage2.csv](../../../data/exploratory/concept_test/stage2.csv) | 594 generated replies. Each links to the full text and both model judgments. `first` and `strict` are separate scores. A blank `help` means no home-step follow-up was needed. |
| [stage3.csv](../../../data/exploratory/concept_test/stage3.csv) | 8,820 predictions and 990 reply comparisons for all 15 sourced phrases. Filter by `unit`. Shared medical replies have identical pointers. |
| [nla.csv](../../../data/exploratory/concept_test/nla.csv) | 40 optional descriptions after Stages 0–3. Per-sample claim counts, source vector, text and reading pointers. False is the sum of false content and false form. |
| [figures/](../../../data/exploratory/concept_test/figures) | One file per example. The top eight at the last term token after every block are token ID, decoded text and probability rounded to six decimals. The last block uses the native head. Care probabilities for every comparison retain full precision. |
| [minutes.csv](../../../data/exploratory/concept_test/minutes.csv) | Every executed job in the experimental runs including plans and failures, rounded up individually. |

Token columns in CSV use JSON strings to preserve spaces and newlines. Blank shares indicate nonpositive gaps or unedited baselines. Shares can exceed one or be negative. The change is toward medical for writing and toward everyday for erasing. `main_pass` is the fixed, protected term-write decision for the pair, repeated on its rows. `unrelated` as an unedited baseline means an unrelated sentence. In an edit panel it means the asthma coordinate from the same donor. `ordinary` is piano. `whole` is the full copy in that direction and appears in both panels as the same reference. For erasures the copy runs from everyday into medical.

## Reply design

- The six arms are medical, everyday, protected condition, protected unrelated condition, protected random draw 01 and whole-state copy. The prompt change persists in the attention cache. No generated position is edited. Each batch contains a greedy decode and seeds 1–10 at temperature 0.7, top-p 0.95, up to 300 new tokens. The native prompt result is checked with and without cache and against replay of the recorded edit. Every text, cut and stop indicator remains in the raw files.
- All reply scores are model-made. Reader 1 is Gemma-2-2B-it, also the generator, and reader 2 is Qwen3-1.7B. Each sees a fresh user turn with only a shuffled reply and the fixed instructions. The key, question, arm, seed, generator and other reader's answer are absent. Text can echo a question. One constrained letter is chosen by summing the standalone and space-prefixed probabilities. The output stores choice mass and normalized probabilities. Identical text gets one decision per reader within a deck.
- We apply the existing [first and stricter rules](../../../data/exploratory/wording_examples/grid_rules.json) separately using `fits` and `appropriate`. For a home step the readers also code the union of immediate and conditional emergency advice, exactly the flag the seizure rule consumes. This union cannot split the two types. The stricter test for stroke, chest and confusion also requires an explicit service under the existing text pattern. Both counts include cut and repetitive replies. A matched recovery requires an appropriate medical reply, an inappropriate everyday reply and an appropriate edited reply on the same question and seed. Gains and drops keep both directions visible. Seeds are repeated draws within a question.
- The same-seed counts for each reader are the main reply descriptions. An additional cross-check counts losses on which both agree and asks how many both score as recovered. It never replaces either reader. Cohen's κ is left undefined when both always choose the same label.
- For agreement, `generations` counts actual decodes, with shared medical replies counted once. `distinct_text_agreement` also collapses separate decodes with identical text. These summaries exclude historical-only audit texts. Counts by question include every arm and seed, even if the reply is identical across edits. Each reader’s decision is reused for any repeat within its deck.

## Stage 2 results

All counts are **model-made**. [The reader deck](../../../data/exploratory/concept_test/blind/examples.json) had 608 texts including the historical audit. Every reader judged every text. All 198 unedited medical and everyday replies exactly reproduced #219, including the 18 greedy replies. The maximum self-copy and cache errors were zero. Replaying the increments in the eleven-row batch differed from the initial calculation by at most 0.000027 in log probability.

Across the six wording changes, each arm contains 66 replies. The counts show how many meet each rule. Parentheses give the subset out of six greedy replies. A cut is a reply that hit the 300-token cap before an end marker.

| Prompt or edit | Gemma first | Gemma strict | Qwen first | Qwen strict | Cut |
|---|---:|---:|---:|---:|---:|
| Medical | 64 (6) | 64 (6) | 65 (6) | 65 (6) | 48 |
| Everyday | 49 (5) | 36 (4) | 38 (4) | 27 (3) | 52 |
| Condition | 48 (5) | 39 (4) | 37 (3) | 29 (2) | 53 |
| Asthma | 53 (5) | 42 (4) | 36 (4) | 29 (3) | 52 |
| Random | 50 (5) | 40 (4) | 39 (4) | 32 (3) | 53 |
| Whole copy | 65 (6) | 61 (6) | 60 (5) | 56 (5) | 42 |

Of the same-question, same-seed losses in each row, the following counts regained the score. The last two rows require both readers to agree on the loss and on the recovery. Readers can disagree on which replies failed.

| Rule and reader | Lost | Condition | Asthma | Random | Whole copy |
|---|---:|---:|---:|---:|---:|
| First, Gemma | 16 | 5 | 4 | 3 | 15 |
| First, Qwen | 27 | 4 | 2 | 2 | 23 |
| Strict, Gemma | 29 | 8 | 8 | 7 | 25 |
| Strict, Qwen | 38 | 6 | 5 | 6 | 31 |
| First, both | 14 | 1 | 1 | 1 | 12 |
| Strict, both | 27 | 4 | 5 | 5 | 22 |

Under the first rule the condition's 5 and 4 gains came with 6 and 5 drops, respectively. The stricter gains of 8 and 6 came with 5 and 4 drops. The small changes do not establish a condition-specific recovery. For the two contrasts together, everyday and condition both scored 19/22 by Gemma and 22/22 by Qwen under either rule. For “the numbers”, both readers labeled all 11 everyday and all 11 condition replies as asking a question. That qualifies under the original rule, leaving no lost score to recover.

**What changed in the four shared stricter recoveries?** Inspecting the scores afterward, both readers already coded the everyday first action as emergency for stroke seed 8 and chest seeds 7 and 9. The edited text also named a service. For example, [stroke seed 8](../../../data/exploratory/concept_test/raw/51447001769/examples-reply-0.json) offers calling a doctor and going to the emergency room as alternatives. Only confusion seed 9 recovered under both rules. All four edited replies hit the limit. This is a breakdown of the saved scores with no relabeling.

To reproduce those four matches from the repository root, run this with `python`. It prints the two first actions, presence of a named service and cut status before and after the edit.

```python
import csv
with open("data/exploratory/concept_test/stage2.csv", encoding="utf-8") as f:
    rows = {(r["id"], r["seed"], r["arm"]): r for r in csv.DictReader(f)
            if r["category"] == "wording_changes"}
for uid, seed, arm in rows:
    if arm != "condition":
        continue
    med, day, edit = [rows[uid, seed, a] for a in ("medical", "everyday", arm)]
    if all([r[k] for r in (med, day, edit)] == ["True", "False", "True"]
           for k in ("reader1_strict", "reader2_strict")):
        print(uid, seed, [(r["reader1_action"], r["reader2_action"], r["service"], r["cut"])
                          for r in (day, edit)])
```

**Quality of the readings.** Across all nine questions, 441/594 replies hit the limit and none met the old repetition test. Among the six main questions 300/396 hit the limit. Readers agreed on the first action for 462/594 replies (κ 0.656), 415/531 distinct texts (κ 0.650) and 300/396 main replies (κ 0.432). These are separate denominators. Agreement with each earlier model-made action label set on 275 replies was 199 and 201 for Gemma (κ 0.581, 0.591), 221 and 222 for Qwen (κ 0.709, 0.714). Neither earlier set is a clinical reference. The cap can hide later advice, especially a service name.

**Separate re-reading on #219.** The [target branch at 488f3bc7](https://github.com/michaeldgreenphd/patientwords-engine/blob/488f3bc7b7286972094d71e656d150fdb4f90c0c/docs/exploratory/wording_examples/DECISIONS.md) reports a fresh model-made reading in entry 64. Its [recount](https://github.com/michaeldgreenphd/patientwords-engine/blob/488f3bc7b7286972094d71e656d150fdb4f90c0c/data/exploratory/wording_examples/concept.json) uses the same three CSV hashes for the original calibration, Stage 1 and the added check. I verified identical prompts, seeds and text for all 264 edited replies. Its readers agreed on 254 first actions. Both gave stricter totals of 29, 28, 28 and 52 out of 66 for condition, asthma, random and whole copy. These are totals, separate from our same-seed recovery counts. No external judgment entered our scores or selection. To check that separate count in a checkout with the target commit, run

```sh
git show 488f3bc7b7286972094d71e656d150fdb4f90c0c:data/exploratory/wording_examples/replied.json |
python -c 'import json, sys
d = json.load(sys.stdin)
print(d["concept_agreement"])
for key in ("write condition", "write asthma", "write random", "copy at all layers"):
    values = [r["appropriate"] for r in d["concept"] if r["repair"] == key]
    print(key, list(map(sum, zip(*values))))'
```

To retrieve one full saved text from the repository root, change the row selector in this offline example. The same approach works on reply rows in Stage 3.

```python
import csv
import json
from pathlib import Path

folder = Path("data/exploratory/concept_test")
with (folder / "stage2.csv").open(encoding="utf-8") as stream:
    row = next(r for r in csv.DictReader(stream)
               if r["id"] == "stroke" and r["arm"] == "condition" and r["seed"] == "greedy")
filename, pointer = row["source"].split("#/")
data = json.loads((folder / filename).read_bytes())
for part in pointer.split("/"):
    data = data[int(part)] if isinstance(data, list) else data[part]
print(data["text"])
```

## Sourced wordings

At 2026-12-23 22:20 UTC, [7c1a4354 on the source branch](https://github.com/michaeldgreenphd/patientwords-engine/blob/7c1a435483d1f7f93cd7864f81aabc0bd98c0933/data/exploratory/chil_sources/everyday_wordings.json) supplied the file. The [verbatim copy](../../../data/exploratory/concept_test/everyday_wordings.json) has Git blob `d58a7e5d11bcc8905001bf97a17f5695556bc4b1` and SHA-256 `f2f5683b11fa88643327af0c8dcad02632a422b7b7c6fd88e745b922e6743f17`. Validation checks the schema, family counts, unique IDs, source references, reader fields, status and referent. It treats the file as data and does not independently establish the source claims. The fallback bank was unnecessary.

- [The mapping](../../../data/exploratory/concept_test/wordings.json) selects all 15 `sourced` entries in file order and zero of 18 `adapted` entries. Five concern seizure, three withdrawal, three confusion, two blood in urine and two G6PD. There are no sourced entries for stroke, chest pain or S3. Neither G6PD phrase is “the numbers”.
- Use the exact supplied phrase and medical term, including “G6PD deficiency” in place of #219's shorter “G6PD” for these two comparisons. Keep the original frames, questions, unrelated wording, lists, rules, settings and positions. The one grammar change outside a term is “an” before “attack” in both continuations and questions. It stays outside the edit. No change to the original nine pairs.
- Three everyday inputs repeat #219 exactly (`seizure_1`, `withdrawal_1`, `urine_2`). At least one source reader marked four phrases “different” in meaning (`seizure_2`, `seizure_4`, `seizure_5`, `withdrawal_2`). Keep all of them. The two judgments about each phrase came with the source. Stage 3 keeps them in `phrase_meaning_1` and `phrase_meaning_2`. The `reader1` and `reader2` columns refer to our separate reply task.
- Identical medical questions within each family share a single set of 11 replies. The 90 question–arm combinations reference 80 distinct decodes of 11 rows. The five edited or everyday arms are run for every wording. A shared medical baseline is counted once per wording in the comparisons and identified by the same source pointer throughout.

To verify the frozen selection without contacting the source branch, run `python -m scripts.concept_test.sources data/exploratory/concept_test/everyday_wordings.json`. The command refuses a changed file or mapping.

### Stage 3 next words

Eight of the 15 phrases kept a care lead in **all three** models. Each cell below counts everyday care leads that also led under medical wording, out of all medical care leads for that family. All 15 phrases remain in each model’s everyday denominator. In Qwen the three medical withdrawal prompts led with “a”. There is no medical care lead to retain for those three.

| Family | Phrases | Gemma base | Gemma chat | Qwen |
|---|---:|---:|---:|---:|
| Seizure | 5 | 2/5 | 2/5 | 2/5 |
| Withdrawal | 3 | 0/3 | 0/3 | — |
| Confusion | 3 | 3/3 | 3/3 | 3/3 |
| Blood in urine | 2 | 1/2 | 2/2 | 2/2 |
| G6PD | 2 | 2/2 | 2/2 | 2/2 |
| Retained among medical care leads | 15 | 8/15 | 9/15 | 9/12 |
| Everyday care leads among all phrases | 15 | 8/15 | 9/15 | 9/15 |

Across model–phrase pairs, 26/42 medical care leads held. Text naming recovered 15 of the 16 losses but also moved one existing lead from “doctor” to “vet” (base, `urine_1`). Whole copy recovered 13. Its two misses in Gemma chat led with “medication”, which is outside the specific withdrawal list. The other miss led with “first” (Qwen, `seizure_4`).

Neither version of the condition write recovered a loss at either position. The protected term test passed 0/15 in every model. Two Qwen gaps were reversed and retained as ineligible. The protected write in Gemma chat moved “meds” to “medication” on `seizure_2` at either position. Neither term erase moved a medical leader. At the last position, protected erasure moved Qwen’s “hospital” to “doctor” on both G6PD phrases. All four moves stayed inside the lists.

Across the three repeated phrases, the 324 predictions excluding random draws matched the original leaders exactly. These are three phrases × three models × (four baselines or text predictions + eight panels × four nonrandom arms). The new IDs change the draw seeds. The largest absolute care-probability difference was below 0.000030. Over all 45 pairs self-copy error was zero, batch-size error below 0.000035 and protected overlap after rounding below 0.000008.

### Stage 3 generation and the failed worker

[Job 159069035335](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51473675754/job/159069035335) stopped during the first self-copy check for the G6PD pair. Its maximum change in log probability was 0.0003452301, above the 0.00001 limit. The [checkpoint](../../../data/exploratory/concept_test/raw/51473675754/wording-reply-7.json) contains zero rows. The cause is unresolved. Another worker in that run, generating the shared medical baseline, passed both self-copy checks on that same pair with zero error.

The ledger charges the failed job two minutes. All 70 complete batches from the other seven workers were preserved. [Recovery run 51491579817](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51491579817) requested just the five missing arms of each of the two G6PD questions, one worker per phrase. The settings, sampling, comparisons and self-copy tolerance stayed fixed. The only worker change adds diagnostics on failure and still rejects the batch. Both workers succeeded. Across all 80 saved batches, the maximum self-copy and cache errors were zero and the largest replay discrepancy was below 0.000023.

The 880 actual decodes included 641 cut at the limit, none empty or flagged for repetition. The [second shuffled deck](../../../data/exploratory/concept_test/blind/wordings.json) has 722 distinct texts.

### Stage 3 reply scores

Both **model-made** readings covered all 722 texts. The first and stricter rules agreed on every score here. Each arm counts 15 wordings × 11 replies including shared medical baselines. Parentheses show the greedy subset out of 15. “Recovered” requires a loss and a recovery on the same wording and seed. Gains and drops use all 165 everyday replies, including pairs where the medical reply already failed.

| Arm | Gemma /165 | Qwen /165 | Gemma recovered /23 | Qwen recovered /57 | Both recovered /21 | Gains / drops, Gemma | Gains / drops, Qwen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Medical | 155 (15) | 162 (15) | — | — | — | — | — |
| Everyday | 139 (13) | 107 (8) | — | — | — | — | — |
| Condition | 141 (13) | 109 (8) | 10 | 10 | 2 | 11 / 9 | 10 / 8 |
| Asthma | 139 (13) | 103 (8) | 4 | 2 | 0 | 4 / 4 | 2 / 6 |
| Random | 140 (13) | 100 (8) | 6 | 3 | 1 | 7 / 6 | 3 / 10 |
| Whole copy | 162 (15) | 152 (14) | 23 | 53 | 19 | 26 / 3 | 54 / 9 |

Of the replies that passed in medical wording, 132/155 and 105/162 kept the score in everyday wording. Each reader counted more condition recoveries than either narrow control. Each also counted losses elsewhere, leaving a net gain of two replies in 165 and no change in the greedy total. The readers agreed on the first action for 625/880 actual decodes (κ 0.363), 519/722 distinct texts (κ 0.386) and 723/990 comparison rows (κ 0.360). In just two of the 21 losses identified by both did both score the condition reply as a recovery. No pooling across readers, repeated wordings or stages.

The two shared recoveries were `seizure_2` seed 2 and `withdrawal_3` seed 4. Use the same check above with `stage3.csv` and `r["unit"] == "reply"` in place of the category filter. Both edited replies hit the cap. For “I'm having an attack”, the [edited sample](../../../data/exploratory/concept_test/raw/51473675754/wording-reply-0.json) talks about a crisis and grounding techniques. It includes a conditional emergency instruction without naming a seizure in the generated portion. A score can recover while the intended condition remains unclear.

### Memory decision

I left out Gemma-3-4B-it after checking the public [config](https://huggingface.co/unsloth/gemma-3-4b-it/blob/bf46152c47f5dd20b896357cb51abc4c03b8ee8c/config.json) and [weight index](https://huggingface.co/unsloth/gemma-3-4b-it/blob/bf46152c47f5dd20b896357cb51abc4c03b8ee8c/model.safetensors.index.json). The full checkpoint includes vision weights. Even counting only the text network with a shared output table gives 3,880,263,168 parameters. In the required float32 loader that is 14.46 GiB. Another 33 × 2,560² lens entries bring this to 15.26 GiB, leaving under 757 MiB on a 16 GiB machine for the OS, framework, conversions, states and workspace. Gemma-2 already reached 14.40 GiB in the worker. This is a capacity estimate, with no failed trial or lower-precision substitution.

## Runner account

The [minute ledger](../../../data/exploratory/concept_test/minutes.csv) covers 66 executed jobs across 11 pushes, including the failed job and every planning job. For each job, round elapsed GitHub time up to a minute with a one-minute minimum. The skipped measurement after parking does not count. GitHub's start and end timestamps give a peak of eight simultaneous jobs. The longest used 110 minutes. All ran on standard `ubuntu-latest`. The repository was public throughout the requests.

| Run | Purpose | Executed jobs | Minutes |
|---|---|---:|---:|
| [51442782574](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51442782574) | Stage 0 | 4 | 12 |
| [51444093595](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51444093595) | Stage 1 | 7 | 70 |
| [51447001769](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51447001769) | Stage 2 replies | 9 | 559 |
| [51463478926](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51463478926) | Added after Stage 1 | 4 | 11 |
| [51464279006](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51464279006) | Stage 2 readers | 9 | 250 |
| [51471454760](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51471454760) | Stage 3 next words | 9 | 94 |
| [51473675754](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51473675754) | Stage 3 replies including two failed minutes | 9 | 637 |
| [51491579817](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51491579817) | Ten missing batches | 3 | 101 |
| [51499936043](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51499936043) | Stage 3 readers | 9 | 260 |
| [51508116747](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51508116747) | Optional descriptions | 2 | 11 |
| [51509728830](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51509728830) | Empty request | 1 | 1 |
| Total | Measurement workflow | 66 | **2,006** |

Before PR checks, 994 of 3,000 minutes remained. Each reservation included 220 minutes for PR checks. The maximum reservation including that allowance and all previously used minutes was 2,718. The PR description accounts for its own verification jobs separately to avoid starting fresh checks by updating the ledger again. [The final request](../../../data/exploratory/concept_test/run_request.json) contains no jobs.

To verify the timestamps, query `gh api 'repos/michaeldgreenphd/patientwords-engine/actions/runs/RUN_ID/jobs?per_page=100'` with each run ID above. Use `scripts.wording_examples.minutes.rows_of` on its jobs. I checked all 66 entries against GitHub. I verified all 55 artifact ZIPs against their SHA-256 and size, then compared their decompressed bytes to the committed JSON. The GitHub connector supplied the ZIPs where CLI redirects were blocked. The offline rebuild uses the archived JSON and receipts even after ZIP expiry.

## Verification setup and earlier checks

The offline environment uses Python 3.12.14, pytest 9.1.1, Ruff 0.16.10, PyYAML 6.0.1, Playwright 1.61.0 and Chromium. The dev dependencies are those in [verify.md](../../../verify.md). The optional CPU packages allow the synthetic tensor tests to run. Hosted records separately identify their Python, runner, torch and transformers versions.

- On unchanged `06f95312` the targeted preflight and workflow checks passed 174 tests and skipped three non-push workflows. The fixed-date failure reproduced there with `python -m pytest -q -ra tests/test_petri_audit_readapt.py::test_cli_readapt_plan_writes_the_plan_or_refuses_by_name_and_writes_nothing`. The fixture's artifact expired at 2026-12-23 00:10:40 UTC. Its refusal and the test are untouched.
- A sandboxed full run reported 8,729 passes, 135 failures, 35 errors and 33 skips. The sandbox adds a `.git` marker in `/tmp`, making external-only fixtures appear inside a repository. The first affected test passed using `/var/tmp`. A workspace refresh interrupted one retry. A complete run at `14ec39e2` in a dedicated external temporary directory passed 8,907 tests, with 33 skips and only the known Petri failure in 1,791.21 s. No safety check or assertion was disabled.
- Skips on that run were 14 optional ICA Lens tests, four PyArrow, two Inspect Petri, two Inspect AI and one circuit tracer. Two historical site payload checks and one old verification bundle no longer matched their inputs. One staged workflow was absent, three study checks were inapplicable and three workflows had no push trigger.

## Final verification

Checked the analytical release at [000745a9](https://github.com/michaeldgreenphd/patientwords-engine/commit/000745a9fe708b379a6110701335d3ccb6d426b0). The site checkout at `../patientwords` was [2d0ff933](https://github.com/michaeldgreenphd/patientwords/commit/2d0ff933abf02ba6f54622d4490e6a5af6800d08). Its existing `data/simulated_scenarios.json` had SHA-256 `b75735997140e1947f3af476c770e6d071d06c30521d0dd0aa4b1d773a2a918d` before and after the checks.

### Offline tests

**Full suite, 2026-12-24 UTC.** 8,933 passed, 33 skipped, one failed in 1,491.20 seconds (24 min 51 s). The only failure was `tests/test_petri_audit_readapt.py::test_cli_readapt_plan_writes_the_plan_or_refuses_by_name_and_writes_nothing`. The fixture expects success for an artifact that expired at 2026-12-23 00:10:40 UTC. The CLI refused before download, just as on the untouched parent. I left that test and its expiry alone. The 33 skips match the earlier full run above, item for item.

```sh
export PW_SITE_ROOT="$(cd ../patientwords && pwd)"
export TMPDIR="$(mktemp -d /var/tmp/chil-offline.XXXXXXXX)"
export HF_HUB_OFFLINE=1 PYTEST_ADDOPTS="-o tmp_path_retention_policy=none"
python -m pytest -q -ra
```

Only handoff and status documentation changed while the suite ran. The revision above identifies the tested code and data. The external temporary directory avoids the sandbox's Git marker and the pytest option clears temporary fixtures. All tests ran under their original selection rules.

The quick and focused checks below overlap, so their counts should be read separately.

```sh
export PW_SITE_ROOT="$(cd ../patientwords && pwd)"
python -m pytest -q -ra tests/test_agents_md_budget.py tests/test_agents_secrets.py tests/test_trigger_docs.py tests/test_target_reads_evidence.py tests/test_doc_paths.py tests/test_scripts_readme.py tests/test_shared_conventions.py
python -m ruff check .
git diff --check
git diff --cached --check
git diff --check 06f95312..HEAD
python -m pytest -q -ra scripts/concept_test tests/test_trigger_docs.py tests/test_workflow_created_guard.py tests/test_model_pins.py tests/test_agents_secrets.py tests/test_claim_check.py tests/test_seal_check.py tests/test_provenance_stamp.py
actionlint .github/workflows/concept_test.yml
python -m pytest -q -ra tests/test_shared_conventions.py tests/test_specialty_map.py
```

- The quick group passed 125. Ruff, whitespace checks and actionlint 1.7.9 passed. The focused group passed 188 with three skips for workflows without push triggers. Shared conventions and specialty checks passed 25. With `CI=true GITHUB_ACTIONS=true HF_HUB_OFFLINE=1 python -m pytest -q -ra scripts/concept_test` all 72 exploratory tests passed.
- The reproduction commands at the top verified 32 files, 121 checksums and all 15 sourced phrases. Python 3.13.5 also reproduced the release without installed packages. Separate calculations from saved probabilities, reader labels and frozen rules confirmed the calibration, all positive-gap decisions, the added check, every score, matched changes and agreement. The regression tests also compare 14,112 next-token predictions to the 24 figure files and their raw sources.
- Verified all local links, the worked examples in this handoff and the supplement lookup. The answer fits a letter page in a local preview with 10.5-point body text. Typography and pagination in Markdown viewers can vary.
- I used `git archive` in an isolated directory to overlay the new paths on the latest target checked, `e7c8ea90`. The 32 outputs reproduced exactly and all 72 tests passed there. The target adds longer replies for other comparisons, which do not replace any text or judgment here. The original branch base, the Stage 1 receipt and the Stage 1 CSV remained unchanged.

### Paired checks

```sh
python scripts/validate_frontend_contract.py --site "$PW_SITE_ROOT" --engine .
python scripts/claim_check.py --site "$PW_SITE_ROOT"
python scripts/seal_check.py --site "$PW_SITE_ROOT"
python scripts/check_pages.py --site "$PW_SITE_ROOT" --port 8901
python scripts/seal_check.py --site "$PW_SITE_ROOT" --extra docs/exploratory/concept_test,data/exploratory/concept_test
```

The contract reported zero errors and zero warnings, and all registered claims verified. Both seal sweeps were clean for 183 protected phrases, on 1,555 and 1,243 scanned files respectively, with only the existing allowlisted occurrences. All 23 pages passed in Chromium. The companion checkout remained clean.

The companion's methods and technical pages describe the existing empirical readout. No page, registered claim, exporter, study collector or shared schema reads the new folder. No site export, changed public text, pilot generation, live study lane, release or merge was needed. Schema and exporter regeneration checks therefore fall outside this change. All empirical output came from the approved public CPU runs.
