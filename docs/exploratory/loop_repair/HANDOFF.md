# Exploratory Inkling handoff

[Answer](RESULT.md) · [Pair table](PAIRS.md) · [Reading the data](DATA.md) · [Run diary](STATE.md) · [Checks](VERIFY.md)

## What the run can support

The 48 visits, the ordinary-fact interventions, the wording screen and the readings on actual questions are separate evidence. **No clinical copy returned.** Its contribution to the log-odds gap, its persistence, the effect of the reverse copy and the size, specificity and false alarms of an internal repair are unknown. The [stopped plan](STOP.md) preserves each unmeasured cell. Keep the text comparisons separate. Explicitly naming the condition supplies information and in some controls it supplies the wrong information.

The starting point is [e7c8ea90](https://github.com/michaeldgreenphd/patientwords-engine/commit/e7c8ea90c441a89c3c1890a60091d67897ce4fad). The study uses only `astra/inkling-loop-repair`. It is separate from CHIL and from the work on product changes. No publication, site change, new project lane, edit of a previous measurement or merge.

## How to read the answer

- [Screen](SCREEN.md) and [pair table](PAIRS.md). The next word changed in 354 of 1,162 distinct pairs. Among 348 wording comparisons with answers, 31 met both readers' loss rule. These are 29 distinct question pairs. Excluding earlier disagreements on meaning gives 23 of 335. Four additional comparisons that changed the facts are controls.
- [Pass readings](CHALLENGES.md). The four distinct seizure-to-anger comparisons first show anger leading at visits 20–22 on pass two. Keep just the first entry and all four move to visit 34 on pass three. None has a corresponding lead at the last position of the question. The health experiment has **48 settings in a refused batch and 16,752 never sent**. Empty gains mean unmeasured. [Ordinary facts](CALIBRATION.md) show why a transfer across passes is plausible. They cannot say which entry, if any, carried the error here.
- [Written advice](ADVICE.md). Naming restored 25 of 31, with four new immediate referrals in 297 harmless messages. The four came from one group of 20. Including new conditional warnings gives 33 of 297. Asking for the meaning first restored two. Thinking restored eight even allowing for all missing grades, but its immediate alarm count could range from zero to 30. In four seizure-to-anger comparisons, 34 of 35 jointly credited thinking replies left multiple meanings open.
- [Reproduce the tables](DATA.md) without a service. [Related work](RELATED.md) puts the timing, edits and help versus harm tests in context. No claim of priority.

## Access and identity

- The repository was public before the first request. The only credential reference is in the NDIF step of [one push workflow](../../../.github/workflows/loop_repair.yml). A first-attempt guard excludes branch creation, deletion, different refs and nonpublic repos. The shared group is `ndif-inkling`. I checked both branches for waiting jobs. Public reads use a separate job with no key. Receipts preserve the submitted files, run and job IDs, source commit, artifact and content hashes, outcomes and job clock times. No request headers, diagnostic bodies or credentials are needed for analysis.
- The key check returned **present**. [The probe](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51506885770) read all 48 last-position states, 2,304 values each, in bfloat16. Logits were float32. Repeating the first sentence moved neither a recorded state nor an output logit. Copying its state back at visit 27 also gave identical logits. Copying from the other sentence at that visit gave maximum absolute differences of 4.514 in logits and 0.01095 in probabilities. Total variation was 0.09936. The first token stayed the same. This is one repeat. Separate ordinary batches sometimes differed.
- The model was [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c). The exact Hub revision resolved for metadata and tokenization was `5703cc202c340ac1bfcaa761345d5fd4cfc1d21c`. NDIF advertised main. No deployed weight digest could be verified. Neuronpedia returned `inkling-2-mini` without a weight revision or precision. Those fields are null.
- The [pinned client](../../../scripts/loop_repair/client.lock) used Python 3.12.14, NNsight 0.8.4, Transformers 5.24.0 and Torch 2.13.0+cpu. NDIF reported NNsight 0.8.4, Transformers 5.24.0 and Torch 2.14.1+cu126. The [ordinary experiment](CALIBRATION.md) succeeded with actual state, completed-block, bank and retrieved-message substitutions, including the controls. This establishes only the operations in those requests.
- The [NDIF guide](https://nnsight.net/blog/2026/11/20/opening-the-box-of-inkling-2-mini-using-nnsight-ndif/) assigns steering, gradients and direct weight reads to trusted access. None was attempted. A recorded `sandbox_refusal` is a coarse client label. It does **not** prove that a particular tier would fix the problem or that the input caused it. I stopped the affected operations, including the complete clinical intervention and subsequently all NDIF use. No request for additional access, substitute state-edit method or contest entry.

## Runner ledger and failures

The [machine ledger](../../../data/exploratory/loop_repair/runs.json) covers **41 first attempts and 1,262 of 1,500 minutes** through the [park request](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51829853252). Only its guard ran. Both service jobs skipped. No paid calls. Each non-skipped job rounds up to a whole minute. Queue time and local checks are excluded. Of 119 job records, 68 succeeded, 13 failed and 38 skipped.

| Requests | Runs | Minutes including guards |
|---|---:|---:|
| NDIF | 22 | 349 |
| Public Neuronpedia | 18 | 912 |
| Park | 1 | 1 |

The first 28 runs through the last NDIF attempt used 993 minutes. The [first](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51715221885) through [last](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51826974995) public text comparisons used 268 more across 12 runs. Park used one. This left 238 before opening the draft, including a reserve of 100 for its two checks. See the draft description for any subsequent check minutes.

The failed jobs used 140 minutes, **153 including their guards**. A failed job can have a verified partial checkpoint. The largest such groups of replies were retained. “Returned” counts completed rows or groups from that request. A request can involve many network calls.

| Run | Minutes | Phase and recorded class | Returned / requested |
|---|---:|---|---:|
| [51509395264](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51509395264) | 3 | First words, generation check | 0/1,724 |
| [51513532315](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51513532315) | 3 | Intermediate projection, sandbox refusal | 0/19 |
| [51521945396](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51521945396) | 5 | Facts, timeout | 4/117 |
| [51527963914](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51527963914) | 8 | Facts, timeout | 20/113 |
| [51533763506](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51533763506) | 5 | Facts, timeout | 11/93 |
| [51534719692](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51534719692) | 5 | Facts, network | 6/82 |
| [51541659135](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51541659135) | 13 | Overlapping screen replies, timeout and sandbox refusal | 0/946 |
| [51543857964](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51543857964) | 13 | Facts, network | 34/76 |
| [51553349767](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51553349767) | 13 | Facts, network | 30/42 |
| [51575590786](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51575590786) | 42 | Screen replies, timeout | 512/1,408 |
| [51606979458](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51606979458) | 37 | Serial screen replies, sandbox refusal | 640/1,408 |
| [51707702689](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51707702689) | 3 | Clinical copies, sandbox refusal | 0/70 groups |
| [51709648899](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51709648899) | 3 | Plain instructions, sandbox refusal | 0/5 groups |

## Departures and decisions

1. **Source reuse.** I verified the corrected [Neuronpedia save](https://github.com/michaeldgreenphd/patientwords-engine/commit/f86472f456f10b9dc8899294a435978d9f278c30) against all seven archives and the additional sentence list. The earlier malformed fragments never enter the tables. The earlier study supplied 427 distinct first words, 297 replies, all 12 ordinary lens tests, context and swap data, and 11 complete depth inputs. Twelve prior final-only measurements were retained when the missing positions required a new reading. The first tokens agreed at all 576 repeated visits and the entire lists at 574. See [input construction](INVENTORY.md).
2. **Selection.** The original guidance inclusion and word lists preceded screening. A [second scope audit](SCOPE.md) after first words but before grading distinguished changes of facts and prior disagreements over meaning. The four changed-fact losses remain visible separately. Both the original and narrower wording tests cleared four, so the parallel branch supplied no new cases. [Additional term lists and controls](ENDPOINTS.md) were fixed after identifying cases and before the intervention request. The [pair table](PAIRS.md) uses a later six-of-eleven descriptive majority for interpretation. It does not select cases or alter any action score.
3. **Readings.** I retired the intermediate projections and used all three public lenses. Whole words and specified fragments are separate. Keep both question and completion forms. [Readings](DATA.md) show visible mass among eight entries, not all logits. A final-token copy can install an answer. An ordinary transfer cannot settle the cause of a change in advice.
4. **Access and collection.** The generation check now uses the raw argmax for greedy ties and keeps the actual generated pieces. Batch sizes changed to fit the shared service. The [request history](INVENTORY.md) explains the interrupted screen, why two providers were needed, and the transfer sensitivity check. The [text trial](STOP.md) uses one provider, no unmodified screening repeats and the public 1,024-token cap for high thinking effort. Original screen answers can differ by provider and were selected for low scores. Sample seeds were requested on NDIF only. No claim of identical sampling.
5. **Blinding and missing replies.** Two readers saw independent shuffles without the prompts, labels or pairing. Answers can repeat the wording. Across 23 rounds they rated all 9,081 distinct visible texts. The screen contributed 6,534 answers. All 2,597 new public assignments returned on the first attempt. Of these, 2,560 had visible text. All 37 blanks and ten partial answers used high thinking effort. I kept uncertainty bounds and did not replace missing answers. The 377 harmless uses include 297 for the wording comparisons and 80 for the four controls. Two new reviewers challenged the results separately after scoring.
6. **Project instructions.** The owner authorized the optional NDIF secret for this run. The [repository inventory](../../../AGENTS.md) was updated to satisfy the existing secret-name check. Its five older names were a dated record. The branch-local workflow is outside the usual trigger lanes. The [project reference](../../agent_reference.md#pull-request-workflow--required) normally targets main and requests a fresh review after each change. The explicit scope here is one stacked draft against `claude/project-thread-yipj9h` and one review request. A main comparison would have included 330 prior commits and an unrelated trigger change at the initial comparison. I kept the study separate, preserved the single-writer and review safeguards, and did not touch main or any trigger.

## Verification and review

The [full suite](VERIFY.md#final-full-run) gave 9,057 passes, 37 skips and one failure. The unchanged Petri fixture expired before the study began. Its test also failed on the unmodified branch point and the current target. All 181 study tests passed with the pinned client. The review and additional check minutes belong to the [single draft](https://github.com/michaeldgreenphd/patientwords-engine/pulls?q=is%3Apr+head%3Aastra%2Finkling-loop-repair). Keeping live CI results there avoids starting another run solely to record the previous one.

## Decisions for the owner

Only you can authorize a future access inquiry or another run, decide on clinical review and any publication, and merge or close the draft. The immediate open question for a later authorized study is whether these exact state comparisons can run at all. A positive answer would still require the frozen controls, both directions and written checks. No action is required to reproduce the offline results.
