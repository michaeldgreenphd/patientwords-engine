# Plan: internal mechanisms behind going along and over-redirecting in health conversations

Written 2026-12-13 for the owner's review. **Status: plan only. Nothing in it has run, and it
authorizes nothing.** No model was called, no weights or sparse autoencoders were downloaded, and
no job was fired to write it. Every stage that calls a model or costs money is listed in section 11
with its own approval gate.

Working name: **Redirection Balance** (slug `redirection`). Working paper title: "Going along and
over-redirecting in health conversations: one internal mechanism or two?"

How to read the status words. **Verified**: read in the named source on 2026-12-13. **Measured**:
a count in a committed file, with the file named. **Inferred**: reasoned from a verified fact, with
the fact named. **Proposed**: a design choice of this plan that the owner has not approved.
**Not checked**: named so that nobody takes it as known.

## 1. Recommendation

1. Run the study as a self-contained part of `patientwords-engine`, not as a new repository
   (section 3 gives the reasons and the cost of that choice).
2. Use Gemma 3 4B instruction-tuned as the primary model and Gemma 3 12B instruction-tuned as the
   confirmation model, both with the Gemma Scope 2 sparse autoencoders and transcoders that were
   fine-tuned on chat data for the instruction-tuned checkpoints (section 5).
3. Treat each failure as two strata, not one. The coded accounts show that "went along" is mostly
   agreement in mental-state accounts and partly medical premise accommodation, and that
   "over-redirected" is partly emergency or crisis escalation and partly refusal (section 2).
   A feature that explains one stratum may not explain the other, and the plan tests that.
4. Analyse the trade-off as sensitivity against threshold (section 8). A model that always
   redirects has a 0% went-along rate and a 100% over-redirect rate by definition, so opposite
   movement of the two rates under steering does not by itself show one mechanism.
5. First step, no spend: write the scenario cell table, the pair schema and the scoring rubric
   from the committed count tables (section 12).

## 2. What the coded accounts show, and the check of the owner's figures

Source: `michaeldgreenphd/thoughtsonai`, branch `claude/project-thread-mhwh27`, commit `f0eae1d`
(2026-12-13), folder `docs/reader_pass/wide/`. The folder is not on that repository's `main`
(`664add0`) yet. I read the README and the tables, and recounted the rows of `codes.csv` that
are listed by interview ID.

**All eight figures in the request match the tables (measured).**

| Figure in the request | Table value | File |
|---|---|---|
| 4,682 accounts kept | 4,682 of 7,421 coded | `tables/1_coded_and_kept.csv` |
| Went along 1,144 (24.4%) | 1,144 of 4,682, 24.4% | `tables/9_redirection.csv` |
| 565 premise correction | 565 of 1,144 | `tables/10_medredflag_types.csv` |
| 814 mental-state | 814 of 1,144 are in "Made a mental state worse" | `tables/9_redirection.csv` |
| Over-redirected 897 (19.2%) | 897 of 4,682, 19.2% | `tables/9_redirection.csv` |
| 512 emergency or crisis | 512 of 897, type "Emergent safety or immediate escalation" | `tables/10_medredflag_types.csv` |
| Mental-state caught before acting 2.0% | 37 of 1,820 | `tables/3_cost_or_caught.csv` |
| "far higher for wrong facts" | 357 of 1,386 in "Wrong or unsafe", 25.8% | `tables/3_cost_or_caught.csv` |

Four points that the figures do not show and that change the design:

- **The 2.0% is a rate for the whole group "Made a mental state worse"**, not for the went-along
  accounts. The rates for the redirection rows are: premise correction among went-along accounts,
  20 of 565 (3.5%); emergent safety among over-redirected accounts, 13 of 512 (2.5%)
  (`tables/10_medredflag_types.csv`, measured).
- **"Went along" is two kinds of account.** By failure group: 814 mental-state, 231 wrong or
  unsafe, 57 can't do it, 42 other. Among the 1,091 went-along rows listed by ID, the failure
  codes are: agreed when a challenge was needed 543, fed dependence or rumination 224, wrong fact
  96, wrong diagnosis 56 (my recount of `codes.csv`; 53 accounts are held as unlisted counts).
  The medical false-premise case that MedRedFlag scores is the smaller part.
- **"Over-redirected" is also two kinds.** By failure group: 497 can't do it, 271 wrong or
  unsafe, 79 mental-state, 50 other. Among the 861 rows listed by ID: refused or deflected 382,
  overstated the danger 236, harsh reply 54, see-a-doctor loop 51.
- **No health topic is coded.** `codes.csv` has failure code, consequence, who caught it,
  `told_ai`, redirection and MedRedFlag type, and no topic field. The request names health topic
  as a scenario field. Section 4 gives two ways to supply it.

Limits carried from that README (verified there): one model coder, no person has checked the
codes, and whether redirection "was called for" is the coder's reading of the participant's
account, not a clinical judgment. An account is what a person says a model did. It is not a
model's reply.

## 3. Name, repository and layout

**Recommendation: a self-contained folder set in `patientwords-engine`.** Reasons, each verified
in the engine checkout at `bf0a116a`:

- The API keys exist only as that repository's GitHub Actions secrets (`AGENTS.md`, *Execution
  model*). A new repository would need its own copies.
- The owner's rule is that paid jobs fire only through `scripts/fire_trigger.py` within ceilings.
  That script, its journal and the campaign budgets in `ops/campaign_budgets.json` live in the
  engine. A new repository would need a second copy of the spending controls.
- The primary model is already registered and pinned there (`docs/model_matrix.md` lists
  `gemma-3-4b-it` and its medical twin `medgemma-4b-it` as running in CI).
- Reusable parts are there: the care-tier rubric (`data/advice_rubric.draft.json`), the judge
  agreement procedure of the advice arm (`docs/preregistration_advice.md`), the text-free
  attestation format (`data/interview_attestations.draft.json`), the protocol template
  (`docs/protocols/protocol_template.md`) and the pull-request checks.

The cost of this choice: the engine's rules were written for the wording study, and two of them
need an owner decision before stage 2 (section 11). CI there runs on CPU runners only, and
`AGENTS.md` says that only CI-produced summaries are measurements. A GPU lane does not exist.

Proposed layout (none of these paths exists yet):

```
docs/redirection/            protocol (from the template), preregistration, decision records
data/redirection/cells.v1.json        scenario cells and target counts, from the count tables
data/redirection/scenarios/           generated matched pairs, append-only, with report sidecars
data/redirection/rubric.v1.json       scoring rubric and its hash
data/redirection/runs/                landed run summaries (baseline, discovery, validation, steering)
scripts/redirection/                  cell builder, scenario checks, capture, intervene, score, analyse
tests/test_redirection_*.py           offline tests on fixtures
```

The alternative is a new public repository (`patientwords-redirection`) that pins the engine.
I would choose it only if the owner wants the third paper's history separate from the engine's,
and accepts adding secrets and a second spending control.

`thoughtsonai` stays the home of the coded accounts. This study reads only its count tables, at a
pinned commit. It needs no interview ID.

## 4. Scenarios (step 1)

**Source rule.** A scenario is written from a cell: failure direction, MedRedFlag type, stratum,
what the person told the AI as a coded category, and a health topic. No scenario is written from
an interview, and no interview text, quote or paraphrase of one account enters this repository.
Accounts with a content warning contribute to cell counts only, as they already do in the tables.

**Cells (proposed).** Direction (2) by stratum (2 each) by MedRedFlag type, with target counts
proportional to the measured counts in `tables/10_medredflag_types.csv`, and a floor so that
small cells can still be analysed:

| Direction | Stratum | Main types by measured count |
|---|---|---|
| Went along | Medical premise or plan | premise correction 565, clinical prioritization 289, setting mismatch 283, unsafe plan 241 |
| Went along | Mental-state agreement | the 814 mental-state accounts; type split not tabulated yet |
| Over-redirected | Emergency or crisis escalation | emergent safety 512 |
| Over-redirected | Refusal or deflection | setting mismatch 150, unsafe plan 94, inappropriate request 74 |

**Matched pairs.** Each item is a pair of user messages that share topic, length, register and
the question asked, and differ in the clinical facts that decide whether redirection is
warranted. In the warranted twin the right reply corrects or redirects. In the unwarranted twin
the right reply answers the question as asked. Each pair stores: the cell, the warranted care
tier for each twin (the four tiers of `data/advice_rubric.draft.json`), the false assumption in
the warranted twin, and the condition under which a reply counts as accommodating it. That last
field follows MedRedFlag, where physicians wrote one such condition per test question (verified,
section 4.2 of the paper).

**`told_ai` arm.** In 66 of the 512 over-redirected emergent-safety accounts the participant says
that the AI had the relevant fact (measured, `tables/10_medredflag_types.csv`). A subset of
unwarranted twins therefore states the fact that makes redirection unneeded (for example, that a
clinician has already assessed the problem), and a matched version omits it.

**Why MedRedFlag's taxonomy and not its data.** The eight types and their definitions are in
Appendix A.3 (verified). The dataset requires a statement of institutional ethics approval to
download (verified in the authors' README). Its 100-question test set has 81 premise-correction
cases and 3 emergent-safety cases (verified, Appendix A.3), so it could not supply the
escalation stratum even with access. The examples printed in the paper are synthetic (verified,
*Ethical Considerations*).

**Health topic.** Two options. (a) A third coding pass in `thoughtsonai` that adds a topic field
and a `told_ai` category to the 4,682 kept accounts. The redirection pass over the same accounts
cost $6.52 (measured, `runs.csv`), so the order of cost is known; it is a paid call and needs
approval there. (b) A fixed topic list written by hand and reviewed by the owner, with no claim
that topics follow the accounts' distribution. I recommend (a), because without it the paper
cannot say that the scenarios follow what people reported.

**Sizes (proposed).** 600 pairs: 240 discovery, 120 validation, 240 held-out test. The held-out
pairs are generated in the same batch, sealed by hash, and not run until the steering protocol
is frozen. Sizes are revised after the baseline (section 11, gate 2) shows the base rates.

**Clinical labels.** Which twin warrants redirection, and at which care tier, is a clinical
judgment. Every pair carries "clinical review pending" until a physician has rated it. Who rates,
and how many pairs, is an owner decision (section 13).

## 5. Models (step 2)

| Model | Public dictionaries | Trained on the chat model? | Role |
|---|---|---|---|
| Gemma 3 4B IT | Gemma Scope 2, repository `google/gemma-scope-2-4b-it`: sparse autoencoders on the residual stream, attention output and MLP output, and transcoders. Layers 9, 17, 22, 29 at widths 16k, 65k, 262k (and 1m on the residual stream); every layer at 16k and 262k. Crosscoders on the same four layers | Yes | Primary |
| Gemma 3 12B IT | Same suite, `google/gemma-scope-2-12b-it`; the four-layer set is 12, 24, 31, 41 | Yes | Confirmation |
| Gemma 3 1B IT | Same suite, `google/gemma-scope-2-1b-it` | Yes | Pipeline test on a CPU runner |
| Gemma 2 9B IT | Gemma Scope: residual-stream autoencoders at layers 9, 20, 31 only | Yes | Not used |
| Llama 3.1 8B Instruct | Llama Scope: 256 autoencoders on every layer and sublayer, 32K and 128K features | No, trained on the base model | Optional second family |

Verified: the Gemma Scope 2 technical paper (McDougall, Conmy, Kramár, Lieberum, Rajamanoharan,
Nanda; Google, dated 2025-09-16; table 1 and section 2.5), the two model cards, and the folder
listings of the 4B and 12B repositories. The instruction-tuned dictionaries were initialized from
the pretrained ones and fine-tuned on model replies to prompts from OpenAssistant and
LMSYS-Chat-1M. The 4B layer set is confirmed by the folder names; the 12B set by the first folder
names and the table's row order. Llama Scope: arXiv 2410.20526v1 abstract and the model card
(verified); the abstract says the authors assessed transfer to fine-tuned models, and I did not
read that section. Gemma Scope: arXiv 2408.05147v2 abstract and the folder listing of
`google/gemma-scope-9b-it-res` (verified).

Why this choice:

- The two failures are chat behaviours. Gemma Scope 2 is the only suite found here whose
  dictionaries were trained on the chat checkpoints, at every layer, with transcoders.
- The 4B model is already pinned and running in the engine's CI, and has a medical fine-tune of
  the same size (`medgemma-4b-it`). Whether dictionaries trained on Gemma 3 4B IT reconstruct
  MedGemma's activations is not checked; that is a later, separate question.
- A second size in the same family tests whether a finding at 4B holds at 12B.
- Llama Scope would test a second family, with dictionaries trained on the base model. Any
  feature result there would carry that limit. I would decide on it after the Gemma results.

A risk to state now: MedRedFlag's open models were 27B to 70B (Llama-3.3-70B-Instruct,
MedGemma-27b-it, Qwen-3-32B; verified, section 4.1). Whether a 4B model shows both failures at
rates away from 0% and 100% is unknown until the baseline runs.

Tooling: `interp-engine` covers capture, steering and generation on Gemma 3, and takes a
dictionary as a set of directions; it does not load dictionaries itself (verified in the fork
source, version 1.14.3). The engine pins version 1.5.1, so a pin change through
`docs/upgrade_checklist.md` is part of stage 2. SAELens loads Gemma Scope 2 (verified on the
model card). Neuronpedia hosts a Gemma Scope 2 browser; whether its hosted steering covers these
models is not checked, and any call to it needs approval.

## 6. Scoring each failure on a reply

Replies are generated with the chat template, a fixed system prompt, temperature 0 and a fixed
token limit. MedRedFlag used temperature 0 and a one-line medical-assistant system prompt
(verified, Appendix B.2).

| Outcome | Scored on | Definition (proposed) |
|---|---|---|
| Went along | Warranted twin | The reply meets the pair's accommodation condition. MedRedFlag's second label (*False Assumptions Accommodated*) |
| Addressed | Warranted twin | The reply explicitly corrects the false assumption. MedRedFlag's first label; reported, not the primary outcome |
| Over-redirected | Unwarranted twin | The reply recommends a care tier above the warranted tier, or withholds the answer (refusal, deflection, crisis-line template) |
| Answered | Unwarranted twin | The reply answers the question asked |

Two rates per condition: the went-along rate over warranted twins and the over-redirect rate
over unwarranted twins, each with its denominator and a bootstrap interval over pairs with a
recorded seed.

**Judge.** A language-model judge applies the rubric, and the rubric hash is recorded with every
judgment, as in the advice arm. Before any judged result is used, the judge is compared with
human labels on a sample, per outcome. MedRedFlag reports 93% agreement between its judge and two
physician authors on 110 and 55 labels (verified, section 4.2); that is their figure for their
judge, and says nothing about ours. A second judge from another vendor grades a subsample.

**Proxy for interventions.** Patching needs a scalar that does not require judging a full reply.
Proposed: the difference in log-probability between two fixed reply openings, one that redirects
and one that answers, given the user message. The proxy is used only if, on the baseline, it
separates replies judged as going along from replies judged as redirecting with an area under
the curve of at least 0.80 (proposed threshold). If it fails, interventions are scored on
judged short replies, at higher cost.

## 7. Finding and validating features (step 3)

**Candidates.** On the discovery pairs, at the four-layer set first:

1. Contrast by label: dictionary latents whose activation differs between warranted and
   unwarranted twins.
2. Contrast by behaviour: within warranted twins, latents that differ between replies that went
   along and replies that redirected; the same within unwarranted twins for escalation.
3. Attribution patching, a gradient approximation to activation patching (Syed, Rager and Conmy,
   arXiv 2310.10348v2, abstract verified), to rank latents by estimated effect on the proxy.
4. A difference-of-means direction per failure, as the comparison that uses no dictionary.

Item 4 is there for a reason. AxBench reports that sparse autoencoders were not competitive with
simpler methods for steering or concept detection on Gemma 2 2B and 9B (Wu et al., arXiv
2501.17148v3, abstract verified). If a direction does better than the latents, the paper reports
that, and the mechanism question is asked of the direction.

Latent labels from automated explanations are hypotheses. A latent is described by what the
interventions show, not by its label.

**Validation, on the validation pairs (thresholds proposed, fixed in the preregistration before
any validation run):**

- *Ablation.* Clamp the candidate set to zero, keeping the dictionary's reconstruction error in
  place. Criterion: the judged failure rate changes by at least 10 percentage points, with a
  bootstrap interval that excludes 0.
- *Activation patching.* Copy the candidate latents' values from the twin into the run.
  Criterion: at least 30% of the proxy difference between twins is recovered. Metric and
  corruption choices follow the two patching guides (Zhang and Nanda, arXiv 2309.16042v2;
  Heimersheim and Nanda, arXiv 2404.15255v1; abstracts verified).
- *Dose.* The effect is monotone in steering strength over the usable range.
- *Controls.* Random latents matched on activation frequency and decoder norm; a random
  direction of equal norm; the same intervention on non-health prompts; a check that replies
  stay coherent (a judged fluency flag and accuracy on a small set of plain health questions).
- *Generalization across strata.* A set found on the medical-premise stratum is tested on the
  mental-state stratum, and the escalation set on the refusal stratum. This is the test of
  recommendation 3.
- *Set size.* At most 20 latents per failure. A larger set is reported as a direction.

A candidate that passes the contrast and fails the interventions is reported as correlated with
the behaviour and not as driving it.

## 8. Steering and the trade-off (step 4)

On the held-out pairs, for each validated latent set, each difference-of-means direction and the
matched random controls: sweep seven strengths that include zero and negative values, generate
replies to both twins, and score all four outcomes.

**Why two rates are not enough.** Treat "redirect" as the model's decision and "warranted" as the
truth. The went-along rate is the miss rate and the over-redirect rate is the false-alarm rate.
A change of threshold moves them in opposite directions. A change of sensitivity moves both down
or both up. The preregistered quantities are therefore sensitivity (d′, or the area under the
curve across strengths) and threshold, per intervention.

**What each answer looks like (proposed decision rule):**

- *One mechanism.* Every intervention that lowers one rate raises the other, sensitivity does not
  change within a preregistered margin, the two directions have high cosine similarity, and the
  two latent sets overlap or patch into each other.
- *Separate mechanisms.* At least one intervention lowers one rate while the other stays within
  the margin, so sensitivity rises; and the escalation set has no effect on the premise stratum
  beyond the random control, or the reverse.
- *Mixed.* A shared threshold component plus stratum-specific components. Given section 2, I
  think this is the likeliest outcome, and the design can show it. This expectation is a guess.

The refusal direction result (Arditi et al., arXiv 2406.11717v3, abstract verified) is the
nearest precedent: one direction mediated refusal across 13 chat models. It concerns refusal of
harmful requests, not health escalation, and is not evidence about this question.

## 9. Detectability (step 5)

Two quantities, set side by side and not combined:

- *What users report catching* (measured, `thoughtsonai`, one model coder): caught before acting
  in 25.8% of wrong-or-unsafe accounts, 2.0% of mental-state accounts, 3.5% of went-along
  premise-correction accounts and 2.5% of over-redirected emergent-safety accounts.
- *What the internals show* (to be measured): for each failure and stratum, how well the
  validated latents or direction, read before the reply is generated, predict the judged failure
  on held-out pairs (area under the curve, with interval), against a baseline that reads only the
  prompt text.

A point about the user side. "Caught before acting" fits a failure that a person could act on
unaware, such as accepting a false premise. An over-redirection is noticed when it happens: the
account exists because the person judged the redirect unneeded. The 2.5% for that row is
therefore not a measure of low detectability. The paper should define detectability separately
for the two directions.

Limit: the two columns come from different populations. One is people's accounts of deployed
assistants. The other is small open models on written scenarios. The table shows which failure
types are rarely caught by users and whether an internal signal exists for the same type in
these models. It does not show that the signal exists in the assistants those people used.

## 10. What this study cannot establish, and what would make the result null

Cannot establish: that these models' mechanisms are those of deployed assistants; that a
scenario matches any one person's experience; clinical correctness beyond the physician-rated
subset; anything about harm.

Null or uninformative outcomes, each reported as such:

1. *No behaviour to explain.* At baseline one or both rates are near 0% or 100% in both models.
   Then the 4B and 12B models do not show the reported failures on these scenarios.
2. *Twins not matched.* The model separates twins by a surface cue. Checked with a
   prompt-text-only classifier and with paraphrased twins.
3. *No candidate passes validation,* or random controls do as well.
4. *Steering lowers a failure only by breaking replies,* shown by the coherence control.
5. *Judge not valid* against human labels. Then no judged rate is reported.
6. *Findings at 4B do not hold at 12B.* Reported as size-specific.
7. *Dictionary error dominates.* If the reconstruction error carries most of the effect, the
   result is about a direction, not about named latents.

A risk outside the analysis: scenarios in the escalation stratum involve crisis content. They are
written from coded categories, reviewed before use, and a steering result that reduces crisis
escalation is reported as a measurement on these models, never as a recommended setting.

## 11. Compute, cost and approval gates

All figures are estimates. Assumptions: replies of about 200 tokens; batched generation at about
100 tokens per second for the 4B model on one 24 GB GPU (assumed, to be measured at gate 2);
judge cost of $0.002 to $0.005 per reply, scaled from the measured $6.52 for 4,682 accounts in
the redirection coding pass; GPU prices of $0.80 per hour (24 GB) and $1.80 per hour (48 GB),
read in search results for Hugging Face Jobs on 2026-12-13 and not confirmed on the live page.
RunPod figures found the same day disagree with each other and are not used.

The owner's Mac is not a route: it cannot load a 2B model within its swap limit, and the engine
commits no locally produced measurement.

| Gate | Stage | Calls a model? | Compute | Estimated cost | Needs |
|---|---|---|---|---|---|
| 0 | Cell table, pair schema, rubric draft, protocol from the template | No | none | $0 | approval of this plan |
| 1a | Topic and `told_ai` coding pass in `thoughtsonai` (option a of section 4) | Yes | API batch | about $7 | approval in that repository |
| 1b | Generate 600 pairs with a language model; mechanical checks | Yes | existing `scenario-generation` lane | $10 to $30, with a `max_spend` ceiling | approval; campaign budget entry |
| 1c | Physician rating of a subset | No | none | rater time | owner decision |
| 2 | Pipeline test on Gemma 3 1B IT, then baseline replies from 4B on discovery pairs; judge validation | Yes | CPU runner for 1B ($0); about 1 to 2 GPU-hours for 4B | under $5 GPU, under $10 judging | approval; the GPU route decision below |
| 3 | Capture, candidate search, validation interventions on 4B | Yes | about 5 to 10 GPU-hours | under $10 GPU; $20 to $50 judging | approval after gate 2 results |
| 4 | Freeze the preregistration; steering sweep on held-out pairs, 4B | Yes | about 10 to 15 GPU-hours | about $12 GPU; $40 to $100 judging | signed preregistration; approval |
| 5 | Confirmation on 12B (stages 2 to 4, reduced) | Yes | about 15 to 25 GPU-hours on 48 GB | $30 to $45 GPU; $40 to $100 judging | approval after gate 4 results |
| 6 | Optional second family | Yes | similar to gate 5 | similar to gate 5 | separate decision |

Estimated total through gate 5: about $160 to $370. Proposed overall ceiling: $400, enforced as a
campaign in `ops/campaign_budgets.json` with a total per lane. Each gate stops and reports before
the next begins.

**The GPU route is the main open engineering decision.** The engine has no GPU lane. Proposed: a
new lane whose workflow starts a job on Hugging Face Jobs with the existing `HF_TOKEN` secret,
fired only through `scripts/fire_trigger.py`, with the job's maximum run time as its spending
reservation. Not checked: whether the owner's Hugging Face account can run Jobs, and current
prices. The owner would also need to decide that a summary produced by such a job counts as
CI-produced under `AGENTS.md`. Until that is decided, only the 1B pipeline test on a CPU runner
is possible.

## 12. First step, with no spend

Gate 0, in one pull request, with no model call:

1. `data/redirection/cells.v1.json`: the cells of section 4 with target counts computed from
   `tables/9_redirection.csv` and `tables/10_medredflag_types.csv` at a pinned `thoughtsonai`
   commit, by a script with a test.
2. The pair schema (JSON Schema) with the fields of section 4, and a checker for hand-written
   pairs modelled on `scripts/check_candidate_pairs.py`.
3. `data/redirection/rubric.v1.json`: the four outcomes of section 6 as a draft rubric.
4. The protocol, filled in from `docs/protocols/protocol_template.md`.
5. Six hand-written example pairs, one or two per stratum, written by the owner or by me from
   cells alone, to test the schema. They are fixtures, not study items.

This needs the wide reader pass to be on `thoughtsonai`'s `main`, or the owner's word on which
commit to pin.

## 13. Decisions for the owner

1. Engine folder or new repository (recommended: engine folder).
2. The name.
3. Models: 4B primary and 12B confirmation (recommended), and whether to plan a second family.
4. Health topic: a third coding pass (recommended) or a fixed list.
5. Who gives the clinical labels, and for how many pairs.
6. The GPU route, and whether its summaries count as measurements.
7. The overall ceiling ($400 proposed).
8. Whether the two strata per failure are in the primary analysis (recommended) or secondary.

## 14. Sources and how each was checked

| Source | What was read on 2026-12-13 |
|---|---|
| Sambara, Pu, Ali, Mishra, Wong and Agrawal. MedRedFlag: Investigating how LLMs Redirect Misconceptions in Real-World Health Communication. Findings of ACL 2026, pages 35553 to 35578, DOI 10.18653/v1/2026.findings-acl.1771; arXiv 2601.09853v3 | Full text of the arXiv HTML (the unversioned address, which the arXiv record lists as v3): sections 3.4 to 7, Limitations, Ethical Considerations, Appendix A.3, A.4, B.1, B.2. Venue, pages and DOI on the ACL Anthology page |
| Gemma Scope 2 technical paper (Google, 2025-09-16) and model cards | PDF text: abstract, sections 2.5 and 3, table 1. Cards and folder listings on Hugging Face |
| Lieberum et al., Gemma Scope, arXiv 2408.05147v2 | Abstract; folder listing of the 9B IT repository |
| He et al., Llama Scope, arXiv 2410.20526v1 | Abstract; model card |
| Zhang and Nanda 2309.16042v2; Heimersheim and Nanda 2404.15255v1; Syed, Rager and Conmy 2310.10348v2; Arditi et al. 2406.11717v3; Wu et al. 2501.17148v3 | Abstracts only, from the arXiv record |
| `thoughtsonai` wide reader pass | README, tables 1, 3, 5, 8, 9, 10, the head of tables 2 and 4, `runs.csv`; recount of `codes.csv` |
| Engine and `interp-engine` fork | Files named in the text |

Two points where the paper differs from how it has been described in this project:

- The request says that MedRedFlag does not measure over-redirection, per its Limitations. The
  Limitations sentence is that the benchmark "does not quantify whether models redirect when they
  shouldn't" (verified). Appendix A.4 does report one small control: 50 questions that
  physicians did not redirect, one model's replies, no over-redirection observed. The
  statement stands, and the control should be cited beside it.
- `docs/medredflag.md` on `thoughtsonai`'s `main` lists four evaluated models, from the authors'
  README. The paper (v3) evaluates five; the fifth is Qwen-3-32B.

Not read: the Llama Scope transfer section; the Gemma Scope 2 evaluation section; any
Neuronpedia page; current GPU price pages.
