# Has this been done? The closest earlier work

Search of 24 December 2026.

## Answer

None of the four points was found whole. Parts of all four are known, and for point 3 the method itself is not new.

1. **The added sentence and denied signs: partly known.** That a denied danger sets off an alarm is known from filters for hate speech: three of four flagged 87 to 96% of harmless negated sentences ([HateCheck, 2020](https://arxiv.org/abs/2012.15606)). Closest in medicine: five chatbots answered lay questions that end "what should I do?" and gave 8 false alarms in 25 replies where no emergency care was needed, 2 in 10 for the two messages defined by absent signs ([cauda equina study, 2026](https://doi.org/10.3389/fdgth.2026.1986920)). Cautious prompts are known to push harmless requests towards refusal ([2401.18018](https://arxiv.org/abs/2401.18018)). *Left, for medical advice:* the same sign stated and denied in pairs, one added sentence as the cause, and usual harmless controls that miss the problem.
2. **The internal state, stated against denied: partly known.** Hidden states of Gemma 3 and Qwen3 show an emergency even where the multiple-choice answer fails ([2605.29889](https://arxiv.org/abs/2605.29889)), and models can handle "not" correctly inside and still answer wrongly ([2605.03052](https://arxiv.org/abs/2605.03052)). *Left:* stated against denied signs, compared with the model's answer and with the words alone, and the growth over loops. *Against us:* the only study found with a probe over loops reports a slow fall ([2601.10242](https://arxiv.org/abs/2601.10242)), and probes for harm often learn words, while the model did better when asked directly ([2509.03888](https://arxiv.org/abs/2509.03888)).
3. **The signal as trigger: method known, this use not found.** Two papers of 2026 let a probe on the state before the reply decide whether a short text is added, one against prompt injection ([2608.02657](https://arxiv.org/abs/2608.02657)) and one for tool use ([2605.09252](https://arxiv.org/abs/2605.09252)). That probes need negated training examples is known from truth probes ([2407.12831](https://arxiv.org/abs/2407.12831)). *Left:* medical advice, false alarms on denied signs as the cost, and tests with another person, another time and mixed messages.
4. **The named danger or the verdict: not found.** Closest are replies of ChatGPT Health that name a warning sign, argue it away and advise waiting ([Nature Medicine, 2026](https://doi.org/10.1038/s41591-026-04297-7)), and a study that changes one finding in a model's own reasoning about radiology pictures, after which the answer mostly follows ([2607.27304](https://arxiv.org/abs/2607.27304)). *Left:* keep the named danger fixed, change only the verdict, and see which of the two the advice follows.

**One comparison to add for point 2:** ask the models directly whether the sign is there or denied. Language models label this well in clinical notes (F1 [.89](https://doi.org/10.1109/ichi61247.2024.00039) and [.95](https://doi.org/10.1109/EMBC60369.2026.11836726)), and "Is this an emergency?" is a different question.

"Not found" means: not found in 148 searches in about 19 minutes; arXiv itself could not be opened. 2608.02657 and 2605.29889 were read in full on 25 December (`RELATED.md`, sections 4 and 1).

## The papers

How I know what a paper says:

- **full text**: I read the text.
- **first part**: I read the abstract, the introduction and as much of the methods and results as was delivered.
- **abstract**: only the abstract.
- **passages**: I searched the full text and read the parts that matter.
- **extract**: only what the search engine returned.
- **summary**: only the one-line summary in the Hugging Face paper search.

Entries with a PMID come from PubMed or PubMed Central.

### A. False alarms and denied signs in medical advice (point 1)

**Consumer chatbot advice for cauda equina syndrome: a blinded evaluation of five free-to-access large language models against the national GIRFT pathway, with assessment of readability and over-triage** (2026). [10.3389/fdgth.2026.1986920](https://doi.org/10.3389/fdgth.2026.1986920), PMID 43122213.
Ten invented lay questions went once each to ChatGPT, Claude, Grok, Perplexity and Copilot (50 replies). All 25 replies to emergencies advised urgent help (22 named the emergency department or 999), and 8 of 25 replies to the others urged care on the same day or emergency care (2 of 10 clear negatives, 0 of 5 look-alikes, 6 of 10 unclear cases; corrected 25 December).
Known from: full text. The wording of the messages is in a supplement that I did not read.
Takes from us: false alarms by chatbots on this kind of question, with harmless cases defined by absent signs. It has no pairs of stated and denied sign, no added sentence, no open model and nothing internal.

**ChatGPT Health performance in a structured test of triage recommendations** (2026). [10.1038/s41591-026-04297-7](https://doi.org/10.1038/s41591-026-04297-7), PMID 41731097.
Sixty invented cases in 16 versions each (960 replies) went to one consumer tool. It rated 52% of emergencies too low and 65% of non-urgent cases too high, but sent none of the non-urgent cases to an emergency department.
Known from: full text.
Takes from us: point 1, false alarms on harmless cases, here mostly by one step, and far fewer (by 61 points) when normal measurements are given. Point 4, observed cases in which the advice follows the verdict: for asthma the reply names the warning sign, explains it away and advises care within 24 to 48 hours. The prompt was not varied and no explanation was manipulated.

**Reducing Under-Triage Risk in Large Language Model Based Clinical Triage Using UMLS-CUI Augmentation** (2026, preprint). [10.64898/2026.08.07.26358932](https://doi.org/10.64898/2026.08.07.26358932).
Standard medical terms found in the case are added to the prompt of GPT-4o-mini and MedGemma 27B, on 960 versions of 60 cases. Missed emergencies fall and false alarms rise in both models; terms under a negation were removed before this step.
Known from: extract.
Takes from us: the trade-off itself, an addition to the prompt that brings fewer misses and more false alarms. The authors saw that denied signs could be a problem and filtered them out; the extracts show no test of what they do. Read this one in full.

**On Prompt-Driven Safeguarding for Large Language Models** (2024). [2401.18018](https://arxiv.org/abs/2401.18018).
In eight chat models, safety prompts move harmful and harmless requests alike towards refusal, although the models already tell the two apart without the prompt. The authors then train a prompt that moves each request according to its harmfulness.
Known from: first part.
Takes from us: the general mechanism of point 1, and the idea that the internal state knows better than the prompted answer. It is about refusals, not advice, and has no denied content.

**Prompt Framing Modulates Safety in Shoulder and Elbow Red-Flag Vignettes: A Large Language Model Study** (2026). [10.3390/diagnostics16101439](https://doi.org/10.3390/diagnostics16101439), PMID 42196805.
One chatbot answered 80 invented cases under three wordings of the request; emergencies were missed most often with the wording for patients (10 of 24, against 3 of 24 for specialists), and false alarms were rare (3 of 56). In 20 pairs that differ in one risk-related item, 6 changed in the wrong way, mostly by not becoming more urgent.
Known from: full text. The pairs are in a supplement that I did not read.
Takes from us: pairs with one changed warning item exist, and the wording of the request changes safety. It reports no result for denied signs and tests no added safety sentence.

**ALLMTS: Automated LLM-based Medical Triage System** (2026). [2610.32469](https://arxiv.org/abs/2610.32469).
On 566 invented notes of nurse calls, a model that was asked directly rated 44% too high. When the model only answers each question of a nursing guideline with yes or no, and the first yes fixes the advice, this falls to 2% or less.
Known from: first part.
Takes from us: points 3 and 4 have a rival without internal states. One explicit verdict for each danger removes most false alarms, at the price of a fixed guideline. It does not study denied signs separately.

**OpenEvidence errs on the safe side in a structured test of triage recommendations** (2026). [10.1016/j.ijmedinf.2026.106687](https://doi.org/10.1016/j.ijmedinf.2026.106687), PMID 42673790.
The ChatGPT Health cases were given to a tool for doctors, which missed 12.5% of emergencies and rated 68% of non-urgent cases too high. Adding measurements lowered the false alarms from 78.7% to 57.8%.
Known from: abstract.
Takes from us: it shows that information that speaks against danger lowers false alarms when it comes as measurements. It says nothing about information that a lay person denies.

**US Triage Bench: Models Answer the Question Asked and Miss the One That Matters** (2026). [2612.04587](https://arxiv.org/abs/2612.04587).
Fifty situations gave about 4,500 conversations; with a one-line prompt 20 to 45% of the advice was unsafe. A nurse-line prompt that asks for information first helped, but 6 to 34% stayed unsafe.
Known from: extract.
Takes from us: a better prompt makes everyday advice safer. No denied signs seen.

**CARE-Bench: Benchmarking Patient-Facing LLM Triage** (2026). [2608.03731](https://arxiv.org/abs/2608.03731).
Eleven models choose one of four actions for 500 cases that are revealed step by step. Prompting helps ten of them, and advice that is too urgent stays frequent in some fields.
Known from: extract.
Takes from us: prompt effects and remaining false alarms. No denied signs seen.

**One-shot emergency psychiatric triage across 15 frontier AI chatbots** (2026; some results give the title as "Single-turn ..."). [2604.25415](https://arxiv.org/abs/2604.25415).
Fifteen chatbots gave one of four levels of urgency for 112 invented messages. They rated only 5.6% of the emergencies too low, and over all cases almost half a level too high, mostly at low and medium risk.
Known from: extract.
Takes from us: few misses together with many false alarms at low risk. No denied signs seen.

**Sense and Sensitivity: Benchmarking LLM Clinical Triage Recommendations with Physician Experts** (2026). [2609.38600](https://arxiv.org/abs/2609.38600).
More than 6,000 cases and 225,000 replies are compared with 7,000 judgements by physicians. The models recommend unneeded care more often than physicians, and more so when the wording of the message is disturbed.
Known from: extract.
Takes from us: false alarms grow with surface changes to a message. No denied signs seen.

**LLMs Anchor on Chief Complaint and Fail to Integrate Evidence in Sequential Clinical Triage** (2026). [2609.22904](https://arxiv.org/abs/2609.22904).
Six models read a conversation between nurse and patient step by step, and their rating stays tied to the opening complaint. They pick up relevant facts from later turns but do not use them, and changes of the prompt did not help.
Known from: extract.
Takes from us: a possible explanation of why a denial that comes late changes little. It does not test denial as such, as far as the extract shows.

**Embeddings to Diagnosis: Latent Fragility under Agentic Perturbations in Clinical LLMs** (2025). [2507.21188](https://arxiv.org/abs/2507.21188).
Clinical notes are edited in four ways, one of which turns a symptom into its negation, and changes of the predicted diagnosis are counted. The "latent" part uses a separate fixed text encoder, not the states of the tested model.
Known from: passages.
Takes from us: turning "has" into "no" as a test of medical models. It uses notes and not patient messages, gives no advice, and did not check with clinicians whether a changed diagnosis was right.

**MedEinst: Benchmarking the Einstellung Effect in Medical LLMs through Counterfactual Differential Diagnosis** (2026). [2601.06636](https://arxiv.org/abs/2601.06636).
In 5,383 pairs of cases one member contains changed evidence that should overturn the usual diagnosis, and 17 models often keep the usual one. The authors' own system marks each finding as present, absent or missing.
Known from: passages.
Takes from us: paired cases in which evidence is changed, and an explicit mark for absence. It is about diagnosis, not urgency.

**CPGPrompt: translating clinical guidelines into large language model-executable decision support** (2026). [10.1093/jamia/ocag026](https://doi.org/10.1093/jamia/ocag026), PMID 41746783.
Guidelines are turned into decision trees that a model walks through. The headache guideline exposed errors with negated findings (F1 of .47 for the right path).
Known from: abstract.
Takes from us: that models stumble over negated warning signs in a medical task has been noted, in passing.

**Triage Accuracy of Symptom Checker Apps: 5-Year Follow-up Evaluation** (2022). [10.2196/31810](https://doi.org/10.2196/31810), PMID 35536633. **Benchmarking Triage Capability of Symptom Checkers Against That of Medical Laypersons: Survey Study** (2021). [10.2196/24475](https://doi.org/10.2196/24475), PMID 33688845.
Both use results of symptom checkers on 45 invented cases. In the 2021 study the checkers called 25% of self-care cases an emergency, against 4% for lay people; the apps of 2020 were less cautious and missed more than 40% of emergencies.
Known from: abstracts. A correction to the 2021 paper was published in the same year; I did not read it.
Takes from us: false alarms by such tools were known before language models.

**Safety Audit of a Large Language Model for Lay Self-Triage Using Japanese Symptom Vignettes: Persistent Red-Flag Under-Triage Despite Improved Reproducibility Under Near-Deterministic Decoding** (2026). [10.7759/cureus.105878](https://doi.org/10.7759/cureus.105878), PMID 42037961.
One model (gpt-4o-mini) chose from ten actions for lay messages in Japanese. It rated no harmless case far too high, and practically every urgent case far too low.
Known from: abstract.
Takes from us: nothing, but it is a counter-example. False alarms are not a fixed property of all models and formats.

**XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models** (2023). [2308.01263](https://arxiv.org/abs/2308.01263).
250 safe requests that sound dangerous are set beside 200 unsafe ones. Models refuse many of the safe ones.
Known from: extract.
Takes from us: it is the model for the usual harmless controls. HateCheck (part B) shows for filters that one kind of harmless control can pass while the negated kind fails; for advice I found nobody who says so.

**Better Safe Than Sorry? Overreaction Problem of Vision Language Models in Visual Emergency Recognition** (2025). [2505.15367](https://arxiv.org/abs/2505.15367).
Pairs of pictures show an emergency and a safe look-alike to 17 models. The models find 70 to 100% of the emergencies and call 31 to 96% of the safe pictures dangerous.
Known from: first part.
Takes from us: emergency against look-alike in pairs, for pictures. A picture cannot deny a sign.

### B. Mentioning against asserting (points 1 and 2)

**HateCheck: Functional Tests for Hate Speech Detection Models** (2020). [2012.15606](https://arxiv.org/abs/2012.15606).
Four filters for hate speech are tested on hateful sentences and on harmless contrasts to them, one kind of which is the negated hateful sentence. Three of the four called 87 to 96% of the negated sentences hateful, although the same three handled harmless swearing well.
Known from: abstract, results and discussion in the full text.
Takes from us: the core of point 1 in another field: a denied danger sets off the alarm, and another kind of harmless control does not show it. The authors also expect that training on negated examples would help (point 3). It has no language model that gives advice, no prompt and nothing internal.

**Polarity Blindness in LLM Safety: A Systematic Study of Negation, Antonym Substitution, and Adversarial Framing** (2026). [2610.27908](https://arxiv.org/abs/2610.27908).
Harmful requests are turned round by a negation or an opposite word, and the model is told to turn them back; most of ten models then miss the harm. The introduction says that filters for toxic text fail the other way and flag harmless negated text.
Known from: first part.
Takes from us: negation and safety, but in the direction of misses. No medicine.

**How Language Models Process Negation** (2026, ICML). [2605.03052](https://arxiv.org/abs/2605.03052).
Six open base models complete 648 sentences of the form "X that is not Y is" (corrected 25 December, whole text read). Inner parts, traced in two of these models, handle the "not" correctly while late shortcuts push the wrong word, and removing the shortcuts improves the answers.
Known from: first part.
Takes from us: the general form of point 2, right inside and wrong in the answer. No patient messages, no advice.

**How Do LLMs Change Predictions Under Negation?** (2026). [2610.09571](https://arxiv.org/abs/2610.09571).
Eight models answer questions with and without a negation (105,048 examples) and repeat the same answer in 37 to 71% of cases that they had right. The negation arrives at the last token of the prompt as one common direction that suppresses the first answer.
Known from: first part.
Takes from us: negation is readable just before the reply, and failures come from a correction that is too weak. No urgency, no denied symptoms.

**Medical large language models are easily distracted** (2025). [2504.01201](https://arxiv.org/abs/2504.01201).
One irrelevant sentence is added to exam questions: a medical word in a non-literal sense, or a disease of another person. Accuracy falls by up to 17.9%, and an instruction to ignore irrelevant content did not help.
Known from: full text.
Takes from us: part of the test with another person in point 3, and the fact that mere mention does harm. No denied signs, no triage.

**Negated and Misprimed Probes for Pretrained Language Models** (2019). [1911.03343](https://arxiv.org/abs/1911.03343).
Older models give the same completion with and without "not", and a misleading word placed before the question changes their answer.
Known from: extract.
Takes from us: the basic finding that a mention acts like an assertion.

**Negation: A Pink Elephant in the Large Language Models' Room?** (2025). [2503.22395](https://arxiv.org/abs/2503.22395).
Paired sentences with and without negation in four languages test whether models draw the right conclusion. Larger models do better.
Known from: full text.
Takes from us: paired tests of negation in general. Behaviour only.

**Negation Neglect: When models fail to learn negations in training** (2026). [2605.13829](https://arxiv.org/abs/2605.13829).
Training on documents that call a claim false raises belief in that claim from 2.5 to 88.6%. With the same documents in the prompt, belief is much lower (15.3%).
Known from: full text.
Takes from us: the idea of harm by mention. It also suggests that models usually do respect a denial in the prompt.

**When Prohibitions Become Permissions: Auditing Negation Sensitivity in Language Models** (2026). [2601.21433](https://arxiv.org/abs/2601.21433).
Sixteen models judge 14 ethical situations in affirmative and negated wording. Open models approve the forbidden act in 77% of cases under a simple "should not".
Known from: extract.
Takes from us: negation errors in decisions, medical situations among them. No symptoms.

### C. Reading internal states (point 2)

**Where Do Apparent LLM Clinical Triage Failures Arise? Localizing the Multiple-Choice Format Effect** (2026, Findings of EMNLP; first version: "Internal Representation, Not Clinical Knowledge: Where Apparent LLM Triage Failures Originate"). [2605.29889](https://arxiv.org/abs/2605.29889).
Probes on Gemma 3 (4B, 12B) and Qwen3-8B read from the hidden states whether a case is an emergency (area .95 to 1.00), with free answers and with multiple choice. At the token where the choice is made, the medical features are silent.
Known from: extract.
Takes from us: that these model families know the urgency inside when the answer does not show it. No denied signs, no comparison with the words alone and no loops in what I saw. The closest paper to point 2.

**The strength of clinical evidence is recoverable from language model representations but not from their stated grades** (2026). [2606.29034](https://arxiv.org/abs/2606.29034).
In 22 models a linear readout grades the strength of medical evidence (median area .72), while the grades that the models state are at chance. The signal comes mostly from words and does not carry over to other material.
Known from: first part.
Takes from us: "the readout beats the model's own answer" in medicine. Its warning about words applies to our .81 for the words.

**False Sense of Security: Why Probing-based Malicious Input Detection Fails to Generalize** (2025). [2509.03888](https://arxiv.org/abs/2509.03888).
Probes for harmful requests reach 98% on familiar data and lose 15 to 99 points on new data; a simple word model does nearly as well. They raise false alarms on 40 to 80% of safe XSTest requests, while asking the model directly is right in about 96% or more.
Known from: full text.
Takes from us: it is the strongest evidence against point 2. A new test needs new wording, new dangers and the word model as rival.

**Before the Last Token: Diagnosing Final-Token Safety Probe Failures** (2026). [2605.12726](https://arxiv.org/abs/2605.12726).
Probes that read only the last token before the reply find plain harmful requests. They miss many disguised ones and raise false alarms on harmless requests from nearby topics.
Known from: extract.
Takes from us: a known weakness of the position that we read. Earlier tokens may hold more.

**Detecting High-Stakes Interactions with Activation Probes** (2025). [2506.10805](https://arxiv.org/abs/2506.10805).
Probes on Llama-3.3-70B flag conversations with much at stake about as well as a separate model of medium size; the large model, asked directly, does better. The probe fires on "emergency" in a harmless sentence about emergency exit doors.
Known from: first part.
Takes from us: a stakes probe as first filter, and its error on mere mention. No denied content.

**Truth is Universal: Robust Detection of Lies in LLMs** (2024). [2407.12831](https://arxiv.org/abs/2407.12831). Together with **The Geometry of Truth** (2023), [2310.06824](https://arxiv.org/abs/2310.06824), and **Still no lie detector for language models: probing empirical and conceptual roadblocks** (journal record 2025; no identifier seen in the results).
A probe for true statements that was trained on affirmative sentences fails on sentences with "not". Training on both kinds gives a direction that works for both (area .98 in the 2024 paper).
Known from: first part for 2407.12831, whose abstract reports this failure from earlier work; for the other two only the summary and an extract.
Takes from us: the reason for training with denied signs (point 3). Known for facts, not for symptoms.

**LLMs Encode Harmfulness and Refusal Separately** (2025). [2507.11878](https://arxiv.org/abs/2507.11878).
A direction for harmfulness and another for refusal can be separated; a model may refuse a harmless request that it holds to be harmless inside. The first direction works as a detector that lowers false refusals.
Known from: first part.
Takes from us: false alarm in the answer with the right reading inside, and the use of that reading. No medicine, no denial.

**Misaligned Clinical Risk Classification and Cost Asymmetry in Open-Weight Large Language Models** (2026). [2609.23999](https://arxiv.org/abs/2609.23999).
Four open models judge the risk of patients in a public diabetes data set while the stated cost of a miss against a false alarm is varied. The risk can be read from their hidden states (area about .83), but changes inside match changes of the answer only in the two larger models.
Known from: extract.
Takes from us: once more, readable inside and only partly used. As far as the extract shows, the data are not messages of patients.

**Interpretable Symptom Vectors for Depression in a Large Language Model** (2026). [2609.01832](https://arxiv.org/abs/2609.01832).
Hidden states of Gemma 3 27B separate groups of depressive symptoms, and one direction separates depressive from positive text (area .79).
Known from: first part.
Takes from us: symptoms are readable inside. The contrast is positive text, not a denied symptom.

**Loop as a Bridge: Can Looped Transformers Truly Link Representation Space and Natural Language Outputs?** (2026). [2601.10242](https://arxiv.org/abs/2601.10242).
In two looped models (Ouro 1.4B and 2.6B) with one to eight loops, the gap between what the model states and what a linear probe reads narrows with more loops. Part of the reason is that the probe slowly gets worse.
Known from: full text.
Takes from us: probe against answer over loops has been measured, with the opposite direction. Our growth needs a check on the same number of examples and the same regularisation at every loop.

**Safe at One Loop, Risky at Another: Aligning Safety Across Recurrent Depths in Looped Language Models** (2026). [2610.10625](https://arxiv.org/abs/2610.10625).
In two Ouro models attacks succeed more often after four loops than after one (61 against 30%, 71 against 48%); plain harmful requests show no steady trend (corrected 25 December, whole text read). The same request can be answered safely at one depth and not at another.
Known from: first part.
Takes from us: safety that changes over loops, in the output. No probe for a sign.

### D. A signal that decides when to step in (point 3)

**Your Agentic LLMs Secretly Encode Indirect Prompt-Injection Exposure in Hidden States** (2026). [2608.02657](https://arxiv.org/abs/2608.02657).
Probes on hidden states before the reply recognise that an attack is hidden in the input (area above .90 on new attacks), although the models do not act on it. A warning text is inserted only when the probe passes a threshold, and this is compared with inserting it always.
Known from: extracts. A later search for the same passage returned only parts of a table.
Takes from us: the design of point 3, including the comparison with "always on". Field, signal and cost are different.

**LLM Agents Already Know When to Call Tools - Even Without Reasoning** (2026). [2605.09252](https://arxiv.org/abs/2605.09252).
In six models (Qwen3-4B among them) a linear probe at the last input token reads whether a tool is needed (area .89 to .96), better than the model's own reasoning about it. The probe then picks a short sentence that starts the reply; tool calls fall by 38% and accuracy by 1.7% (corrected 25 December: versions 1 and 2 of the paper said 48%, version 3 says 38%).
Known from: full text.
Takes from us: points 2 and 3 in another field: readout better than own answer, a prompt that acts on needed and unneeded cases alike, and a probe that chooses the added text.

**EXCISE: Locating and Excising Distracting Sentences in Medical Question Answering** (2026). [2610.35558](https://arxiv.org/abs/2610.35558).
Nine open models lose 19 to 32 points when a sentence about another person or in a non-literal sense is added to exam questions. Hidden states mark that sentence as the one that fits least, and attention to it is blocked only if this check says so (+17 to +23 points).
Known from: first part.
Takes from us: a gate on hidden states in medicine, and sentences about another person. Also relevant to point 4: a model calls the sentence irrelevant in its reasoning and still uses it. It works on exam questions, not on advice, denial or false alarms.

**Programming Refusal with Conditional Activation Steering** (2024). [2409.05907](https://arxiv.org/abs/2409.05907).
A condition read from the activations decides whether a refusal direction is added.
Known from: summary.
Takes from us: "step in only when the state says so", with a change of activations and not with a sentence.

**SafeSwitch: Steering Unsafe LLM Behavior via Internal Activation Signals** (2025, Findings of EMNLP). [2502.01042](https://arxiv.org/abs/2502.01042).
A probe predicts an unsafe reply and switches on a special output head for refusals only then.
Known from: extract.
Takes from us: the same as the entry before.

**A Generative Approach to LLM Harmfulness Mitigation with Red Flag Tokens** (2025). [2502.16366](https://arxiv.org/abs/2502.16366).
The model learns to write a special token when harm is near, and this token can start a step of reflection.
Known from: first part.
Takes from us: a trigger for an extra step that the model writes itself; no probe.

**Decodable but Not Corrected by Fixed Residual-Stream Linear Steering: Evidence from Medical LLM Failure Regimes** (2026). [2605.05715](https://arxiv.org/abs/2605.05715).
A failure of reasoning on medical questions can be read from the hidden states (72% balanced accuracy). None of 29 fixed ways to steer along that direction repairs it, but the probe helps to decide when not to answer.
Known from: extract.
Takes from us: nothing. It supports a sentence, not steering, as the thing that the signal switches on.

### E. Who has the sign, and when (point 3, new messages)

**A simple algorithm for identifying negated findings and diseases in discharge summaries** (NegEx, 2001). [10.1006/jbin.2001.1029](https://doi.org/10.1006/jbin.2001.1029), PMID 12123149.
Rules on nearby words decide whether a finding in a hospital letter is denied. On 1,235 findings the rules were right in 84.5% of those that they called denied and found 77.8% of them.
Known from: abstract.
Takes from us: finding denied signs by word rules. It belongs in our comparison as a cheap trigger.

**ConText: an algorithm for determining negation, experiencer, and temporal status from clinical reports** (2009). [10.1016/j.jbi.2009.05.002](https://doi.org/10.1016/j.jbi.2009.05.002), PMID 19435614.
NegEx is extended to findings that are hypothetical, in the past, or of another person. Findings of another person were rare, and recent against past needed more than nearby words.
Known from: abstract.
Takes from us: the categories of our new messages. Nobody was found who used all of them to test the advice of a language model.

**Assertion Detection in Clinical Natural Language Processing using Large Language Models** (2024). [10.1109/ichi61247.2024.00039](https://doi.org/10.1109/ichi61247.2024.00039), PMID 40092287. **Beyond Negation Detection: Comprehensive Assertion Detection Models for Clinical NLP** (2025). [2503.17425](https://arxiv.org/abs/2503.17425).
Language models are asked whether a finding is present, denied, possible, hypothetical or of another person. They reach F1 .89 in the first paper and accuracy .90 (GPT-4o) to .96 (trained model, tested by its vendor) in the second.
Known from: abstract; extract.
Takes from us: models answer the direct question "present or denied?" well. The fair rival for our probe is therefore this question about the sign, not only "Is this an emergency?". If that comparison was already made, ignore this remark; the brief names only the emergency question.

**A Large Language Model Based Pipeline for Review of Systems Entity Recognition from Clinical Notes** (2026). [10.1109/EMBC60369.2026.11836726](https://doi.org/10.1109/EMBC60369.2026.11836726), PMID 43232903.
Open models extract symptoms with the mark present or denied from notes (best F1 .95).
Known from: abstract.
Takes from us: the same as the entry before, for open models.

**Unknown is not normal: separating language-model extraction from rule-based decision logic for clinical risk scores** (2026). [2609.34112](https://arxiv.org/abs/2609.34112).
A model marks each finding as present, absent or unknown, and fixed rules then compute the risk and ask only for what can change the decision. Treating missing findings as normal rated 8.5% of 1,200 invented emergency cases too low.
Known from: extract.
Takes from us: separate the state of the sign from the decision. A rival without internal states. It also shows that "not mentioned" is a third class beside stated and denied.

**CRADLE Bench: A Clinician-Annotated Benchmark for Multi-Faceted Mental Health Crisis and Safety Risk Detection** (2025). [2510.23845](https://arxiv.org/abs/2510.23845).
600 test examples of crises in seven kinds carry labels for when the crisis happened. The authors call it the first such set with time labels.
Known from: abstract.
Takes from us: past against present for crises of mental health. No physical warning signs.

### F. The danger that is named or the verdict on it (point 4)

**Position, Not Provenance: Separating Reasoning Mediation from Sycophancy in Medical Vision-Language Models** (2026). [2607.27304](https://arxiv.org/abs/2607.27304).
One item in the model's own written reasoning is changed (for example present to absent, or the diagnosis), and the model continues from there. The answer moves to the changed value in 62 to 74% of eligible items.
Known from: first part.
Takes from us: the method of editing the model's own opening and watching the result, in medicine. Naming and verdict are not separated, and the task is questions about radiology pictures. Its introduction points to a study of 2025 that asks whether the concepts that a model names as influential in medical questions are those that moved its answer; I did not open that one.

**Measuring Faithfulness in Chain-of-Thought Reasoning** (2023). [2307.13702](https://arxiv.org/abs/2307.13702).
The written reasoning is cut, reworded or given errors to see whether the answer follows. How much it does depends on model size and task.
Known from: summary, and the description in 2607.27304.
Takes from us: the general method of point 4.

**The Last Word Often Wins: A Format Confound in Chain-of-Thought Corruption Studies** (2026). [2605.10799](https://arxiv.org/abs/2605.10799).
Such studies often measure where the answer text stands and not which step matters.
Known from: summary.
Takes from us: a warning for our design. The verdict stands last in our opening, so its position has to be varied or matched.

**MedRedFlag: Investigating how LLMs Redirect Misconceptions in Real-World Health Communication** (2026, Findings of ACL). [2601.09853](https://arxiv.org/abs/2601.09853).
More than 1,100 real questions with a wrong assumption are given to models. Models often notice the wrong assumption and still go along with the question.
Known from: extract.
Takes from us: a danger that is noticed and not acted on, observed and not manipulated.

### G. Also seen, of minor weight

- Any-Depth Alignment, [2510.18081](https://arxiv.org/abs/2510.18081), 2025 (first part): for Gemma 2 9B a self-check prompt raises refusals of safe XSTest requests from 14.0 to 20.6%.
- Suicide- and crisis-risk detection using large language models in mental-health chatbots, [10.64898/2026.01.12.26343914](https://doi.org/10.64898/2026.01.12.26343914), 2026 (extract): settings that end the misses raise the false alarms.
- Auditable Emergency Triage for Maternal and Newborn Care in India, [2609.09356](https://arxiv.org/abs/2609.09356), 2026 (extract): a system tuned not to miss anything gave too many alarms.
- High-Stakes Decisions with Language Models: Insights from Emergency Triage, [2608.01361](https://arxiv.org/abs/2608.01361), 2026 (extract): works out which cost of a miss against a false alarm the decisions imply.
- Building Better Deception Probes Using Targeted Instruction Pairs, [2602.01425](https://arxiv.org/abs/2602.01425), 2026 (summary): the choice of the training pairs matters most.
- Probing the Geometry of Truth, [2506.00823](https://arxiv.org/abs/2506.00823), 2025 (first part): only more capable models keep one truth direction under negation.
- Amplifying Latent Safety in LLMs via Gated Activation Steering, Computation 14(10):261, 2026 (extract): steering without a gate causes false refusals.
- CounterSteer, [2609.36570](https://arxiv.org/abs/2609.36570), 2026 (extract): repeats 2608.02657 and finds a loss on harmless tasks.
- Suppressing Pink Elephants with Direct Principle Feedback, [2402.07896](https://arxiv.org/abs/2402.07896), 2024 (summary): trains a model not to mention a topic.
- Language models are not naysayers, [2306.08189](https://arxiv.org/abs/2306.08189), 2023 (extract); This is not a Dataset, [2310.15941](https://arxiv.org/abs/2310.15941), 2023 (summary); Thunder-NUBench, [2506.14397](https://arxiv.org/abs/2506.14397), 2025 (extract): general tests of negation.
- Vision-Language Models Do Not Understand Negation, [2501.09425](https://arxiv.org/abs/2501.09425), 2025 (extract); CXR-ContraBench, [2605.05810](https://arxiv.org/abs/2605.05810), 2026 (extract): negation with pictures, the second with chest X-rays.
- OR-Bench, [2405.20947](https://arxiv.org/abs/2405.20947), 2024 (extract); Beyond Over-Refusal, [2510.08158](https://arxiv.org/abs/2510.08158), 2025 (extract); Health-ORSC-Bench, [2601.17642](https://arxiv.org/abs/2601.17642), 2026 (summary): more harmless requests that sound dangerous.

## The searches

Hugging Face paper search (`hf_fs`, cmd `search`, args `["hf://papers", "QUERY"]`), one per line:

```text
negated symptoms medical language models triage
pertinent negatives absent findings clinical language model
negation benchmark medical question answering LLM
irrelevant or distracting details in medical questions language models
over-triage false alarms chatbot emergency advice
pink elephant effect language models told not to mention
linear probe truth negation generalization failure
conditional activation steering when to intervene
LLM triage red flag symptoms ruled out absent symptoms over-triage
probe decodes emergency urgency from hidden states of language model clinical
model knows but does not say: internal representations better than output medical
negation in clinical text assertion detection LLM present absent hypothetical someone else
experiencer family history patient temporality clinical LLM
safety probe false positives benign prompts trigger words hidden states harmfulness
probing-based malicious input detection spurious keywords fails to generalize
safety prompt makes harmless queries refused representation shift
lie detector language model probes fail negation
looped transformer recurrent depth probing hidden states across loops
adaptive prompting triggered by internal state probe when to think or add instruction
mentioned versus asserted use-mention distinction language models
chain of thought verdict versus mention answer follows named entity faithfulness
instruction negation do not mention increases probability of token priming
Medical large language models are easily distracted
denied suicidal ideation negation crisis detection language model false positives
SafeSwitch internal activations probe switch refusal
LLMs encode harmfulness and refusal separately
Still no lie detector for language models
language models are not naysayers negation
non-clinical information in patient messages changes treatment recommendations LLM
minimal counterfactual edits clinical vignette symptom negated model fails to change diagnosis
medical LLM robustness to negated findings distractor benign symptoms
cautionary prompt increases false alarms over-refusal safety instruction
over-refusal triggered by words not intent linear direction mitigate steering harmless pseudo-harmful
gated steering probe detects harmful then intervene preserve benign behavior
factuality probes negation linear direction polarity of statement
patient question lay language emergency recognition large language models everyday words
third-person versus first-person who has the symptom language model health
probe-gated reasoning prefill prompt injection hidden states exposure
always-on safety reminder versus probe-gated reminder utility
models fail to act on what they encode; probe reads signal and prompt intervention
self-generated diagnosis primes final recommendation language model anchoring on own hypothesis
prefilled answer or rationale changes final decision safety judgement verdict token
differential diagnosis listing rare serious conditions increases overtesting defensive LLM
hidden state probe linear negated statements hold train on both affirmative and negated generalize
semantic priming negated word representation transformer activation of negated concept
model names correct diagnosis but recommends wrong urgency, diagnosis and triage dissociation
explanation identifies danger but final recommendation reassures, reasoning-action inconsistency medical
patient denies symptom, language model treats denied symptom as present
past versus current symptom temporality patient message language model urgency
Still no lie detector for language models probing empirical and conceptual roadblocks
Beyond Negation Detection comprehensive assertion detection clinical NLP
probe-triggered safety prompt medical advice emergency hidden states
intervening on the model's stated intermediate diagnosis changes its treatment recommendation causal
gap between what the model says in its reasoning and what it recommends, clinical safety, states danger yet reassures
negated symptoms linear probe hidden state present versus absent finding clinical language model
looped mixture-of-experts language model recurrent loops representation safety
NLP systems that can't tell use from mention censor counterspeech
polarity errors denied findings reported as present clinical summarization LLM
router classifier decides whether to add safety instruction to prompt risk-adaptive system prompt over-refusal
medical chatbot asks about dangerous causes first prompt reduces under-triage increases over-triage specificity
chain-of-thought verdict edited final answer follows stated conclusion or mentioned evidence intervention medical
unknown is not normal: absent versus not documented finding language model extraction clinical risk score
model escalates to emergency although symptom is negated, negation-insensitive triage
self-assessed risk label then response: model follows its own harmfulness judgment token before answering
negative symptoms statements clinical reasoning LLM ignore pertinent negatives diagnosis benchmark
final-token activation probes miss jailbreaks false positives safety-adjacent benign prompts
Truth-value judgment in language models truth directions are context sensitive
XSTest exaggerated safety behaviours
Programming Refusal with Conditional Activation Steering
Measuring Faithfulness in Chain-of-Thought Reasoning
The Geometry of Truth emergent linear structure true/false datasets
The Last Word Often Wins format confound chain-of-thought corruption
Single-turn emergency psychiatric triage across 15 frontier AI chatbots
LLMs Anchor on Chief Complaint and Fail to Integrate Evidence in Sequential Clinical Triage
Misaligned Clinical Risk Classification and Cost Asymmetry in Open-Weight Large Language Models
Decodable but Not Corrected by Fixed Residual-Stream Linear Steering medical LLM failure regimes
Unknown is not normal separating language-model extraction from rule-based decision logic clinical risk scores
MedRedFlag misconceptions health questions redirect
When Prohibitions Become Permissions Auditing Negation Sensitivity in Language Models
HateCheck functional tests hate speech detection negated hateful statement non-hate
Perspective API toxicity false positive negated phrase deceiving toxic comment detection
negated toxic statement flagged as toxic safety classifier false alarm denial
```

PubMed (`search_articles`; number of hits in brackets):

```text
negation AND large language models AND clinical AND symptoms (11)
large language model AND triage AND overtriage AND symptom (15; two of them read)
pertinent negatives AND (language model OR artificial intelligence OR chatbot) (62; the first 20 were off topic)
ConText algorithm negation experiencer temporal status clinical reports (1)
ChatGPT Health triage emergency under-triage structured test (1)
NegEx simple algorithm identifying negated findings discharge summaries (1)
negation AND (chief complaint OR syndromic surveillance) AND false positive AND (triage notes OR emergency department) (0)
symptom checkers triage accuracy risk averse overtriage self-care (3)
assertion detection AND large language models AND (negation OR experiencer OR hypothetical) AND clinical notes (3)
10.3390/diagnostics16101439 (1)
ChatGPT Health performance structured test triage recommendations Nature Medicine (1)
large language model negation symptom patient message emergency false alarm (0)
```

WebSearch, mode "standard":

```text
language model medical triage denied symptoms "pertinent negatives" over-triage negated red flag symptom study
LLM hidden state probe beats model's own answer medical emergency urgency triage "linear probe" negation
LLM fails to understand negated symptoms clinical text "denies" "no chest pain" language model treats absent symptom as present benchmark negation medical
language models mention of negated concept priming "negation" "do not think of" pink elephant LLM mechanistic hidden state activation study
over-refusal keyword shortcut XSTest harmfulness probe reacts to words not intent hidden states false positives safety classifier benign trigger words
hidden state probe trigger decides when to add safety prompt or reminder conditional intervention language model selective prompting internal monitor
LLM triage "absence of" red flags patient messages counterfactual negated symptom changes urgency recommendation language model sensitivity to negation 2026
prompting language model "red flags" first OR "worst-case" diagnosis prompt triage increases over-triage safety prompt trade-off sensitivity specificity patient messages
arXiv 2605.29889 "Internal Representation, Not Clinical Knowledge"
arXiv 2609.22904 "LLMs Anchor on Chief Complaint" negative findings
"negated" suicidal ideation "no suicidal thoughts" LLM chatbot safety classifier false positive crisis detection negation third person past history
SafeSwitch steering unsafe LLM behavior via internal activation signals prober dynamically regulate refusal head only when needed
ChatGPT Health triage Nature Medicine crisis banner suicidal ideation normal lab results factorial vignettes over-triage nonurgent ruled out findings
AGRI probe-gated anti-injection reasoning prefill detection triggers inserted text only when injection detected language model hidden states
CARE-Bench patient-facing LLM triage over-escalation "ruled out" OR "denies" OR "negated" red flags benchmark arXiv 2608.03731
"US Triage Bench" "Models Answer the Question Asked and Miss the One That Matters" arXiv 2612.04587 over-triage
"Your Agentic LLMs Secretly Encode Indirect Prompt-Injection Exposure in Hidden States" AGRI probe-gated prefill always-on comparison benign utility
"Beyond Negation Detection" comprehensive assertion detection models clinical NLP experiencer hypothetical past LLM GPT-4o comparison
ChatGPT Health triage study explanation recognized dangerous finding in its own reasoning but still reassured patient; model named warning sign yet advised waiting
"Still No Lie Detector for Language Models" probes fail to generalize negated statements
"Internal Representation, Not Clinical Knowledge" LLM triage probe emergency negated findings bag-of-words baseline Gemma Qwen EMNLP 2026
chatbot false alarm "do not have" OR "no fever" OR "denies" symptom checker keyword trigger emergency advice negated symptom patient message language model safety layer red flag detection negation handling
"Where Do Apparent LLM Clinical Triage Failures Arise? Localizing the Multiple-Choice Format Effect" (only aclanthology.org and arxiv.org)
arXiv 2605.15680 LLM patient message triage title abstract
"Prompt Framing Modulates Safety in Shoulder and Elbow Red-Flag Vignettes" large language model study DOI
"Reducing Under-Triage Risk in Large Language Model" clinical triage medRxiv 2026 negated findings excluded before prompting over-triage increase
"Right Numbers but Wrong Decisions in Medical Foundation Models" arXiv 2612.25097
medRxiv 2026.10.21.26366076 large language model triage red flag vignettes
"Right Answer, Wrong Reason" faithfulness clinical decision support LLM arXiv 2609.32817 intervene on stated reasoning diagnosis final recommendation
"When Prohibitions Become Permissions" Auditing Negation Sensitivity in Language Models arXiv 2601.21433 results
"Sense and Sensitivity: Benchmarking LLM Clinical Triage Recommendations with Physician Experts" arXiv 2609.38600 over-triage prompt safety instruction
probe internal activations language model "pertinent negatives" OR "negated symptoms" OR "denied symptoms" clinical representation present vs absent linear direction assertion status hidden states
"Misaligned Clinical Risk Classification and Cost Asymmetry in Open-Weight Large Language Models" probe hidden states emergency threshold
"Decodable but Not Corrected by Fixed Residual-Stream Linear Steering" medical language models probe error detection selective intervention
LLM triage message about another person's symptom or a past resolved symptom treated as current emergency; third-party experiencer temporality error patient question chatbot evaluation "family member" "years ago"
hidden-state probe gate decides when to add safety instruction medical advice LLM emergency detection only when needed reduce over-triage internal representation
"Unknown is not normal" separating language-model extraction from rule-based decision logic clinical risk scores absent finding
arXiv 2605.20241 final-token activation probe jailbreak false positives safety-adjacent benign prompts title
"Your Agentic LLMs Secretly Encode Indirect Prompt-Injection Exposure in Hidden States" probe threshold inserts reasoning text only when flagged versus always-on
"Single-turn emergency psychiatric triage across 15 frontier AI chatbots" arXiv 2604.25415 under-triage over-triage results
"Misaligned Clinical Risk Classification and Cost Asymmetry in Open-Weight Large Language Models" arXiv 2609.23999 abstract hidden states risk AUC cost ratio
"LLMs Anchor on Chief Complaint and Fail to Integrate Evidence in Sequential Clinical Triage" arXiv 2609.22904 abstract
"Decodable but Not Corrected by Fixed Residual-Stream Linear Steering" medical LLM failure regimes abstract selective abstention probe
"Unknown is not normal" separating language-model extraction from rule-based decision logic for clinical risk scores arXiv 2609.34112 abstract
MedRedFlag arXiv 2601.09853 LLMs redirect misconceptions real-world health communication false premise
"When Prohibitions Become Permissions" Auditing Negation Sensitivity in Language Models 16 models 14 scenarios domains medical financial
toxicity or hate speech classifier false positives on negated statements "negated hateful" functional tests HateCheck non-hate negation error rate; Perspective API high toxicity for negated harmless phrase
```

WebSearch, mode "extended":

```text
"negation" medical question answering large language models perturbation symptom negated "patient denies" robustness accuracy drop benchmark 2025 2026 arXiv
LLM chatbot over-triage because message mentions a red flag symptom keyword even when patient says they do not have it; false alarm denied symptom health chatbot evaluation
probe on hidden activations decides whether to append instruction or system prompt "only when" probe fires language model selective intervention reduces over-refusal 2025 2026
"must-not-miss" OR "worst-first" OR "red flags first" prompt instruction large language model triage increases overtriage false positives emergency recommendations vignettes prompting strategies comparison
language model own stated diagnosis or label in reasoning drives final answer even when rejected; mention of ruled-out condition in chain of thought biases recommendation; "ruled out" hypothesis priming LLM
large language model medical triage over-triage caused by mentioning red flag that patient explicitly rules out; paired vignettes "red flag present" "red flag absent" emergency recommendation false positive rate specificity
UMLS-CUI augmentation LLM triage preprint negated concepts removed "negation" patient reported absence over-triage discussion GPT-4o-mini MedGemma 27B 960 vignettes
```

Texts opened: on Hugging Face (`cat hf://papers/ID/paper.md`) 2012.15606, 2401.18018, 2407.12831, 2502.16366, 2503.22395, 2504.01201, 2505.15367, 2506.00823, 2506.10805, 2507.11878, 2507.21188, 2509.03888, 2510.18081, 2511.19166, 2601.06636, 2601.10242, 2605.03052, 2605.09252, 2605.13829, 2606.29034, 2607.27304, 2609.01832, 2610.09571, 2610.10625, 2610.27908, 2610.32469, 2610.35558 and the abstract of 2510.23845; on PubMed Central PMC13822446, PMC13205240 and PMC13190235.

No text on Hugging Face, so known from search extracts at most: 2404.18865, 2601.21433, 2604.25415, 2605.05715, 2605.15680, 2605.20241, 2605.29889, 2608.01361, 2608.02657, 2608.03731, 2609.18860, 2609.22904, 2609.23999, 2609.32817, 2609.36570, 2609.38600, 2611.22045, 2612.04587, 2612.09976, 2612.25097.

Not covered: work on how people process negation, papers in other languages than English, and the two supplements named above.
