<!-- Literature agent, 2026-12-24. Companion to conditional_advice.md and misplaced_if.md. -->
# Closest work: is a stated sign used as a fact?

Marks: **opened** = text or released data read; **abstract**; **excerpt** = search result only, recheck numbers.

## Answer

Not found:

- a stated compared with a denied sign on the model's own "if";
- "if" compared with "since" for a given fact;
- a check of each "if" in a draft, with false alarms;
- what people do when the condition already holds.

Already done, in part:

- naming the fault, in single cases without a rate (section 1);
- "knows it, does not use it", with probes and patching, outside medicine (section 3);
- a general self-review of drafts, which hardly helped in patient dialogues (section 4).

## 1. Information already given

- **MedMistake** ([arXiv 2512.20983](https://arxiv.org/abs/2512.20983), **excerpt**; [data](https://github.com/TheLumos/MMB), **opened**, commit ed6a9cc). Model judges listed 3,393 mistakes in 1,220 simulated patient dialogues; medical experts validated 211.
  - By my word search and reading, at least 18 fault advice that was conditional, or only for later worsening, although the patient had reported the sign. Five are validated, for example "a red-flag checklist for future symptoms" without guidance for "current, daily episodes of chest tightness". In two the condition repeats the report: driving advice "if episodes are frequent" after daily seizure clusters.
  - Ours differs: a rate, the same sign denied, readings inside the model.
- **AskBench** ([arXiv 2602.11199](https://arxiv.org/abs/2602.11199), **opened** in its [repository](https://github.com/jialeuuz/askbench)). Needless questions after everything was settled: 0 to 2.5% in three standard models, 3 to 46% in two trained to ask. Ours differs: conditions in advice, not questions.
- **Redundant questions in chat** ([ACL workshop 2023](https://aclanthology.org/2023.acl-srw.33), **excerpt**). Questions that the user had already answered fell from 27.2% to 8.7% after retraining and filtering. Ours differs: advice, not small talk.

## 2. "If" against "since" or "because"

- **Maximize Presupposition test** ([BlackboxNLP 2023](https://aclanthology.org/2023.blackboxnlp-1.14), **excerpt**). Four BERT variants do not prefer the form that marks a fact as given. Ours differs: "if" against "since", in chat models giving advice.
- **Presupposition and Reasoning in Conditionals** ([arXiv 2605.18352](https://arxiv.org/abs/2605.18352), **excerpt**). 90 sentences, 120 people, four models; models match people only partly. Ours differs: we ask whether the condition is already given, not what the second half presupposes.
- People ([reading times](https://escholarship.org/content/qt46w1773w/qt46w1773w.pdf), **excerpt**, title not seen): "since" is read fastest when the condition was affirmed, "if" when it is uncertain.
- In models: found nothing.

## 3. Known but not used

- **LLMs Know the Constraint But Do Not Use It** ([arXiv 2608.12321](https://arxiv.org/abs/2608.12321), **excerpt**). Closest design: 14 models, everyday constraint present or absent. Probes in two open models decode it above 88%; patching repairs one failure type (+6.4 nats), not the other (-0.07). Every prompted fix raised general caution, by mentioning the prerequisite. Ours differs: a sign stated or denied in the message, and emergency advice.
- **Represented but misread** ([arXiv 2611.26584](https://arxiv.org/abs/2611.26584); [manuscript](https://github.com/laubrock-lab/represented-but-misread), **opened** in part). Probes read the truth of negated place statements in six base models, yet two answer much worse; post-training repaired this. In these two, a truth probe fitted on affirmative statements "ignored the negation": topic, not fact. Ours differs: a person's own sign, used in advice.
- **How Language Models Process Negation** ([arXiv 2605.03052](https://arxiv.org/abs/2605.03052), **excerpt**; [data](https://github.com/Ja1Zhou/LM_Negation) **opened**). Components process "not" correctly while late layers favour shortcuts. Ours differs: a person's report, not world knowledge.
- Stated against denied symptom, read inside the model and compared with its advice: found nothing.

## 4. Self-check of a draft

- **CPB-Bench** ([arXiv 2603.29373](https://arxiv.org/abs/2603.29373), **excerpt**; [results](https://github.com/yli-z/cpb-bench-challenging-patient-behaviors), **opened**, commit b85b061). My count, model judge: failures 217 of 7,612 without and 212 with self-review; needless corrections in ordinary dialogues 21 and 45 of 4,224. The check asked for a revision in 41% of difficult and 37% of ordinary dialogues. Ours differs: each "if" is checked against the message.
- **TICK** ([arXiv 2410.03608](https://arxiv.org/abs/2410.03608), **excerpt**). Yes/no checklist from the instruction, then a revision. Ours differs: questions come from the draft; false alarms are counted.
- **Triage in India** ([arXiv 2609.09356](https://arxiv.org/abs/2609.09356), **excerpt**). The model only extracts symptoms, fixed rules decide: recall rose from 0.565 to 0.810, over-escalation 17.8%. Ours differs: the model checks itself.
- According to PubMed (**abstract**), self-correction studies such as [this one](https://doi.org/10.1186/s12873-026-01511-0) re-asked only answers judged poor, so false alarms cannot show.

## 5. People and a condition already met

According to PubMed (all **abstract**), the closest studies gave the advice beforehand:

- [COPD action plans](https://doi.org/10.1136/thx.2009.127621): followed in 40.1% of 217 flare-ups.
- [Heart patients, trial](https://doi.org/10.1161/CIRCOUTCOMES.109.852608): 3,522 people, half taught symptoms and actions. When symptoms came, delay (2.20 against 2.25 hours) and ambulance use (63.6% against 66.9%) did not differ.
- [Lung symptoms](https://doi.org/10.1186/s12875-022-01791-y): 20 patients interviewed; passive safety-netting can seem dismissive and delay return.

Ours differs: we test wording, not what people do. For advice given while the sign is present I found nothing, so harm to readers is unproven.

## Cautions

- Correct misplaced_if.md, section 3: one released set does name this failure.
- "If" can repeat a fact just stated ([premise conditionals](https://par.nsf.gov/servlets/purl/10330023), **excerpt**). Score "since" too, and ask directly.
- Control for mere mention of the sign. Compare the repair with a general self-review.

## Searches

- WebSearch, about 77 (6 extended): repeated questions; conditions already met; "if"/"since"; presupposition; negation and denied symptoms inside models; recall against use; self-review, checklists; safety-netting; "hang up and dial 911"; action plans; conditional wording.
- PubMed, 27 queries; GitHub, about 34.
- Blocked: alphaxiv.org, escholarship.org, pmc.ncbi.nlm.nih.gov.
