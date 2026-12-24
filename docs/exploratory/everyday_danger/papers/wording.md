<!-- Written by a literature agent (Sonnet 5.6) on 2026-12-24. Entries marked snippet were not opened: check them before citing. -->
# Wording, idioms, added facts and order: search of 2026-12-24

Seen: `text` = paper text opened; `abstract`; `snippet` = search-result excerpt only (check before quoting). Some arXiv text was read only in its opening part. PubMed entries are marked (PubMed).

| Authors, year | Title and link | Tested | Main number | Seen |
|---|---|---|---|---|
| Gourabathina et al. 2025 | [The Medium is the Message](https://doi.org/10.1145/3715275.3732121) | nine non-clinical edits to patient messages (typos, colorful or uncertain language, gender and others) | self-management shifts up about 7-9%, p<0.005 | snippet |
| Gourabathina et al. 2025 | [MedPerturb](https://arxiv.org/abs/2506.17163) | gender, style, format edits; LLMs and clinicians | 800 contexts, 4 LLMs, 3 expert reads | snippet |
| Gourabathina et al. (names from a secondary summary) 2026 | [Sense and Sensitivity](https://arxiv.org/abs/2609.38600) | triage under tone and other edits | GPT-4o 91.7% at baseline, falls 10.11 points under colorful tone; clinicians 90.5% at baseline | snippet |
| Singh, Deka, Chennareddy 2026 | [Same Illness, Different Voice](https://arxiv.org/abs/2607.27384) | 1,000 MedQA cases retold in patient voices, 12 open models 3B-24B; rewrite-then-answer | -9.6 points (CI -11.0, -8.2); rewrite halves the gap | text (opening) |
| Bean et al. 2025 | [Clinical knowledge in LLMs does not translate to human interactions](https://arxiv.org/abs/2504.18919) | 1,298 lay people describing 10 scenarios | conditions 94.9% model alone, under 34.5% with users | abstract |
| Basharat et al. 2025 (PubMed) | [ChatGPT and low back pain](https://doi.org/10.1016/j.inpm.2025.100636) | reading level of 25 patient questions | 4th-grade wording gave less complete answers; no number in abstract | abstract |
| Ramaswamy et al. 2026 (PubMed) | [ChatGPT Health triage test](https://doi.org/10.1038/s41591-026-04297-7) | 60 vignettes, 16 conditions; family minimizing symptoms | 52% of emergencies undertriaged; minimizing OR 11.7 (3.7-36.6) in edge cases | abstract |
| Fraile Navarro et al. 2026 | [Replication and critique of the above](https://arxiv.org/abs/2603.11413) | forced choice against free text | three models 0-24% forced, 100% free text | snippet |
| Vishwanath et al. 2025 | [Medical LLMs are easily distracted](https://arxiv.org/abs/2504.01201) | clinical words used non-clinically, unrelated conditions, added to exam questions | accuracy down by up to 17.9% | abstract |
| Srirag et al. 2026 | [LLMs anchor on chief complaint](https://arxiv.org/abs/2609.22904) | triage as a conversation is revealed, 6 models | agreement falls with more turns; best QWK 0.295 against clinicians 0.887-0.929 | snippet |
| Hager et al. 2024 (PubMed) | [Limitations of LLMs in clinical decision-making](https://doi.org/10.1038/s41591-024-03097-1) | order and quantity of information, real abdominal cases | order: ranges up to 18.0%; more information often lowered accuracy | text |
| authors not seen, 2026 | [DiagRare-Bench](https://arxiv.org/abs/2612.01020) | target and confounder evidence in both orders, 17 models | all 17 weigh target evidence more when second | snippet |
| Mamede et al. 2014 (PubMed) | [Salient distracting features](https://doi.org/10.1097/ACM.0000000000000077) | 72 residents; distractor early, late or absent | complex cases correct: 0.18 early, 0.36 late, 0.43 absent | abstract |
| Sirota et al. 2017 (PubMed) | [Alternative explanations and cancer diagnosis](https://doi.org/10.1037/hea0000461) | 300 family physicians; history offering another explanation | no alternative explanation: cancer diagnosis OR 1.70 (1.11-2.59) | abstract |
| Lim et al. 2025 | [User-driven factors in medical queries](https://arxiv.org/abs/2503.22746) | assertive or hedged false claims; omitted findings | assertive tone had the largest effect; no number seen | abstract |

## 1. Wording of the same facts

**Closest:** Gourabathina et al. 2025, with the 2026 triage follow-up. Non-clinical edits to patient messages shift advice towards less care, and tone edits move triage more in models than baseline accuracy suggests. **Not tested (as far as the excerpts show):** idioms that carry the key clinical fact itself, set against medical wording and the condition's name.

**Also close:** Same Illness, Different Voice. Open models lose accuracy on patient voices, a same-model rewrite recovers half, and a worked case reads a metaphor ("I do not see phantoms or spirits") as a symptom, flipping the diagnosis. It does not test triage or free-text advice with an urgent step, and the authors say generation settings differed between voices, so register is not isolated.

The rewrite result is the nearest prior work to the study's "say what the words mean first" repair.

## 2. Idioms and body expressions

**Not found:** no benchmark of whether LLMs misread idiomatic, figurative or regional expressions about the body or illness, and none on folk terms such as "milk leg". **Closest:** the metaphor example above, and MedDistractQA, where clinical words used in a non-clinical sense lower accuracy, which is the reverse direction (literal reading of a non-medical use). Neither measures comprehension of a symptom idiom.

Neighbouring work, seen only as snippets: general idiom processing ([Oh et al., tug-of-war between figurative and literal readings](https://arxiv.org/abs/2506.01723)), metaphor extraction from Dutch cancer patients' accounts with "idiom confusion" among the failures ([2511.06427](https://arxiv.org/abs/2511.06427)), and pre-LLM figurative-versus-literal symptom words in tweets ([Iyer et al. 2019](https://aclanthology.org/P19-1108/)). None tests advice.

## 3. A true warning sign lowering urgency, or a harmless phrase dismissing one

**Not found:** no paper showing that adding a true warning sign lowers the urgency of a model's advice.

**Closest for the harmless phrase:** Ramaswamy et al. 2026. A family member or friend minimizing symptoms shifted triage, mostly to less urgent care, in edge cases. It does not show this for plain, clear-cut warning signs, nor test a second symptom or the patient's own explanation.

**Closest for "more information, worse result":** Hager et al. 2024, where giving all diagnostic information often did worse than one exam, and Srirag et al., where later turns did not help triage. Neither isolates one added warning sign or measures a monotonicity violation.

**Human reasoning:** Sirota et al. (another explanation lowers cancer diagnosis) and Mamede et al. (an early distractor lowers accuracy). Neither involves a language model or patient-worded advice.

## 4. Order of the same facts

**Closest:** Hager et al. 2024. Permuting physical examination, laboratory and imaging blocks changed accuracy, and the best order differed by disease; history always came first. It does not permute symptoms within a patient's message, or measure triage.

**Also:** DiagRare-Bench (recency, snippet); [a sequential evidence study](https://arxiv.org/abs/2610.18605) where reranking the same facts changed early diagnoses (snippet). Mamede et al. show a position effect in physicians. **Not found:** any study of symptom order within a lay message and its effect on advised urgency.

## Searches run

**WebSearch (standard unless noted):** lay language changes LLM triage, same facts; adding symptom lowers triage urgency, metamorphic testing; symptom order changes LLM diagnosis; LLMs misunderstand health or body idioms; warning sign made chatbot less urgent; benign explanation, "probably just"; ChatGPT Health stress test; Medium is the Message (three queries); health mention classification with LLMs; dilution or explaining away in LLMs; Chief Complaint anchoring; Sense and Sensitivity; MedPerturb; low health literacy phrasing; metaphorical pain descriptions; shuffling clinical information; distress idioms; "milk leg" and Southern folk terms; "water broke", "pins and needles" (extended); red flag lowers urgency, not monotonic (extended); benign complaint masks red flag; physicians and benign explanations; Kostopoulou alternative explanation; DiagRare order effect.

**HF paper search:** wording, typos, tone; colloquial descriptions; paraphrase, health literacy, dialect; African American English health questions; figurative disease words; symptom idioms; order, primacy, recency; added finding lowers acuity; benign explanation and missed red flag; distractors; metamorphic testing; colloquial emergency detection.

**PubMed:** LLM triage wording; LLM symptom order; LLM idiom symptom (0 hits); symptom checker lower urgency (0 hits); family minimizing triage; salient distracting features; patient-suggested diagnosis (nothing relevant opened).

**Limits:** dspace.mit.edu did not resolve from this session, so the Medium is the Message numbers are snippet-level. "Not found" means not found by these searches, not proof of absence.
