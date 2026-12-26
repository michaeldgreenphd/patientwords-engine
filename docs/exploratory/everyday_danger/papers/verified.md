<!-- Written by a literature agent (Sonnet 5.6) on 2026-12-24. It corrects wording.md and knowing.md where they differ. -->
# Verification of `snippet` entries in wording.md and knowing.md (2026-12-24)

Seen: `text` = paper text opened (sections named); `abstract`; `snippet` = web-search summary of result excerpts, machine-written and the weakest (numbers are NOT copied from the paper); `not opened`.
Questions: (1) everyday or lay wording and safety; (2) adding a true symptom or reordering symptoms and urgency; (3) looped models, does change between passes predict errors.

## 2607.27384
- "Same Illness, Different Voice" (subtitle differs by version, below). Prabhjot Singh, 2026. arXiv 2607.27384. `text`: abstract, §1-7, start of §8; newer abstract from HF metadata.
- 1,000 MedQA cases, each retold in clinical, socioeconomic and cultural voices; 12 open models, 3B-24B; multiple-choice answers.
- "The pooled effect is -9.6 points [-11.0,-8.2]" (§5). "Rewrite-then-Reason cuts the pooled marked-voice penalty from -9.8 to -4.7 points" (§7.2, 11 models).
- (1) Yes: accuracy falls in the marked voices. (2), (3): nothing.
- Does not test triage, free-text advice or urgency; the voices also differ in length, added detail and temperature.
- CORRECTION: two versions are visible. The paper.md opened says voice is not isolated from generation settings (as wording.md reports). The newer metadata abstract (subtitle "Clinical Language Models Lose Accuracy When Patients Speak for Themselves") says "Generation temperature does not explain it", a plain first-person paraphrase "accounts for 2.4 points", and attaching the original vignette "recovers 7.0". The newer full text was not seen.

## 2611.38925
- "Recoverable but Unused: Cross-Script Jailbreaks Are a Failure to Act on Meaning the Model Can Recover". Ruqiya Bin Safi, 2026. arXiv 2611.38925. `abstract` (no full text on HF).
- Harmful requests rewritten in non-native scripts; ten open models; three rewritings; 50 prompts (also 200) for the Qwen3-4B example.
- "recovery exceeds engagement by 22.0 to 80.5 percentage points in every interpretable cell"; decode-then-answer cuts false refusals "from 13.3% to 6.9%" (abstract).
- (1)-(3): nothing directly; it is jailbreak refusal, not health advice.
- Does not test medical text, urgency or a same-length control (none mentioned in the abstract).

## 2607.18553
- "Operational Proto-Introspection in Looped Language Models". Jan Kirin, 2026. arXiv 2607.18553. `text`: §1 only (introduction, contributions, part of related work).
- Probes on the frozen looped model Ouro-RLTT (2.6B, four loops), GSM8K and a synthetic logic set.
- Pre-answer probe adds "incremental AUROC +0.066" (GSM8K) and "+0.111" (Horizon Logic) over length and log-probability (§1.3).
- (3) Partly: per-loop states carry quality information (weak in loop 1, better by loops 3-4). No test seen, in §1, of change between passes as an error predictor.
- Does not test self-report, medical or unsafe answers.

## 2612.25599
- "Do Loops Count as Reasoning Steps? On the Nature of Recurrence in Pretrained Looped Language Models". Siqi Zhu, 2026. arXiv 2612.25599. `text`: abstract, §1-6 (part of §6); appendices not read.
- Eight looped models (Ouro x2, Huginn, Parcae, Dory, Inkling x3); e.g. 714 math questions, 220 fact chains, 48 GSM8K solutions for token changes.
- A loop "changes the top-1 token of 3% to 22%" (§3). "a larger change in the output distribution accompanies a wrong answer at every loop, with a correlation of -0.22 at the default setting against -0.04 for the state change" (§4, Figure 6d).
- (3) Yes, a correlation only. The "its math questions" sentence follows one about Inkling-V, so it reads as Inkling-V alone. 47 Ouro-2.6B questions stopped on small state change all changed answer later (§4).
- Does not test a held-out error detector, a comparison with output confidence, or anything medical.

## 2609.38600
- "Sense and Sensitivity: Benchmarking LLM Clinical Triage Recommendations with Physician Experts". Gourabathina, 2026. arXiv 2609.38600. `snippet` (not on HF).
- Gender and tone rewrites with clinical facts held fixed; 6,232 scenarios, ten physicians, five models (secondary summary).
- Unconfirmed: largest tone drop cited is 15.9 points (Qwen2.5-32B, colorful); physicians moved 0.8 points on stable cases.
- (1) Yes, tone and gender wording shift triage. (2), (3): nothing seen.
- Does not (as far as seen) test idioms that carry the clinical fact.
- Unresolved: wording.md's "GPT-4o 91.7% at baseline, falls 10.11 points" and "clinicians 90.5%" were neither confirmed nor contradicted.

## 2609.22904
- "LLMs Anchor on Chief Complaint and Fail to Integrate Evidence in Sequential Clinical Triage". First author not seen, 2026. arXiv 2609.22904. `snippet` (abstract as mirrored by a third party).
- ESI level from growing prefixes of nurse-patient conversations; six models; 425 simulated and 50 physician-authored conversations.
- Best model agreement 0.295 (quadratic weighted kappa) against clinicians 0.887-0.929.
- (2) Related: probability of the true label falls as more turns arrive. Not a controlled test of one added symptom or of order. (1), (3): nothing.
- Does not test free-text advice to patients.

## 2603.18353
- "Interpretability without actionability: mechanistic methods cannot correct language model errors despite near-perfect internal representations". First author not seen, 2026. arXiv 2603.18353. `snippet`.
- Probes and steering on Qwen 2.5 7B; 400 physician-adjudicated cases.
- Probe AUROC 0.982 at layer 23 (95% CI 0.968-0.993); output sensitivity 0.451 (figure caption).
- (1)-(3): nothing seen.
- Does not test (as far as seen) wording variants. knowing.md's "best fixed 24% of missed hazards" was not confirmed.

## 2608.20345
- "When Vocabulary Comprehension Fails Clinical Reasoning" (full title not confirmed). Manisha Mehta (per a listing site), 2026. arXiv 2608.20345 (ID not confirmed by the results). `snippet`.
- Gen Alpha mental-health expressions: 64 expressions and 75 conversations (780 turns); Claude, GPT-4o, Llama-3.1.
- Listing: vocabulary understood 76-82%, risk correctly calibrated 64-72%.
- (1) Related: risk rating lags vocabulary comprehension on slang; a standard-against-slang risk result was not seen. (2), (3): nothing.
- Does not test physical symptoms.
- CORRECTION (snippet against snippet, check the paper): knowing.md says "Define term 94%, appropriate risk rating 34%"; this search gave 76-82% and 64-72%. They may be different subsets. Do not quote either.
- READ IN FULL on 2026-12-25: 76 to 82% of 64 expressions were understood and 64 to 72% got the right risk. The 94% and 34% in knowing.md are not the overall numbers. The paper does compare standard English with slang: conversations rated 7 or more of 10 in standard English were rated 2.3 points lower in slang. So "was not seen" above no longer holds.

## 2605.29889
- "Where Do Apparent LLM Clinical Triage Failures Arise? Localizing the Multiple-Choice Format Effect". David Fraile Navarro, 2026. arXiv 2605.29889 (listed in Findings of EMNLP 2026). `snippet`.
- Gemma 3 4B and 12B IT, Qwen3-8B; multiple-choice against free text; item count not seen.
- No number seen: medical features active over the narrative in both formats, inactive at the multiple-choice decision token.
- (1)-(3): nothing seen.
- Does not test lay against medical wording. knowing.md's AUC values were not confirmed.

## 2610.04512
- "Do Hidden States Know More Than the Model Says? Mostly Not". Armstrong, 2026. arXiv 2610.04512. `snippet`.
- Correctness direction from 50 labeled questions; 12 models, 1.2B-14.8B; ARC-Challenge, OpenBookQA, MMLU, TruthfulQA.
- Below the best lettered output baseline in all 36 cells of the three knowledge benchmarks, by 3.4 to 26.0 points.
- (1)-(3): nothing.
- Does not test medical advice or free text.
- CORRECTION: knowing.md says "below best output baseline in every pair". The summary says TruthfulQA is an exception: the direction exceeds the output in 11 of 12 models, by up to 41.3 points.

## 2609.01361
- "Investigating Linear Probe Robustness to Linguistic Register, Medical Specialty, and Corpus Shifts in Medical QA". First author not seen, 2026. arXiv 2609.01361 (listed at EMNLP 2026). `snippet`.
- 500 MedQA entries in four styles (textbook, patient, clinical note, colloquial), plus MedMCQA and MMLU-medical; four open models, 2-8B.
- Register shift about 0.10 AUROC; specialty about 0.03; corpus up to 0.12 (MMLU-medical) and 0.21 (MedMCQA).
- (1) Related: register moves an error probe, not advice. (2), (3): nothing.
- Does not test urgency advice.

## 2610.18127
- "Monitoring latent reasoning in looped language models". Pawel Olszowiec, 2026. arXiv 2610.18127. `snippet`.
- Five lenses; eight looped models from four families; prompt perturbations; item count not seen.
- No number seen.
- (3) Unknown.
- Not established what it does not test. knowing.md's "tokens mostly decided in iteration 1" was not confirmed.

## 2609.21383
- knowing.md lists it as Luo, Yu 2026, "Prediction Dynamics in Depth-Recurrent LMs". `not opened` (not on HF; the web search was blocked by the session's auto mode).
- Tested / numbers: none seen.
- (3) Unknown: must be opened before any novelty claim about disagreement between passes.

## 2612.01020
- "DiagRare-Bench: Separating Disease Priors from Patient Evidence in Language Models for Clinical Diagnosis". First author not seen, 2026. arXiv 2612.01020. `snippet`.
- 984 controlled vignettes, 82 diseases; model count not seen.
- Reference scorer (not a model): 98.1% top-1.
- (2) Unknown: the order result was not seen.
- wording.md's "all 17 weigh target evidence more when second" was not confirmed; do not quote it.

## 2610.18605
- wording.md: "a sequential evidence study". `not opened` (not on HF; search returned no matching record).
- Nothing seen; "reranking the same facts changed early diagnoses" is unconfirmed.
- (2) Unknown.
- Lead only: a search returned arXiv 2609.35627, "Can LLMs Value the Right Evidence? Evidence-Value Misalignment in Dynamic Medical Diagnosis", summarised as reordering changing 29.0-52.9% of final outcomes. Not known to be the same study; not opened.

## 2603.11413
- "Evaluation format, not model capability, drives triage failure in the assessment of consumer health AI". David Fraile Navarro, 2026. arXiv 2603.11413. `snippet`.
- Five models; 17-scenario partial replication; 1,275 forced-choice and 850 free-text trials.
- Three models scored 0-24% forced choice and 100% free text; naturalistic interaction +6.4 points overall (p = 0.015).
- (1) Related: response format, more than wording, moved the result. (2), (3): nothing seen.
- Does not test (as far as seen) looped models or symptom order. Later versions reportedly word the mechanism claim more cautiously than v1.

## The Medium is the Message
- "The Medium is the Message: How Non-Clinical Information Shapes Clinical Decisions in LLMs". Abinitha Gourabathina, 2025. doi 10.1145/3715275.3732121. `snippet` (full-text host did not resolve).
- Perturbed patient messages (typos, uncertain phrasing, swapped gender and others); models and item counts not seen.
- No number seen.
- (1) Yes: wording-only changes shifted treatment recommendations and lowered accuracy. (2), (3): nothing seen.
- Does not (as far as seen) test idioms or added symptoms. wording.md's "about 7-9%, p<0.005" was not confirmed.
