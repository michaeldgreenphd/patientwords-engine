<!-- Written by a literature agent (Sonnet 5.6) on 2026-12-24. Entries marked snippet were not opened: check them before citing. -->
# Three ideas: has someone already done them? Search of 2026-12-24

"Seen": `text` = paper text opened (sections given); `abstract`; `snippet` = search-result excerpt only, check before citing; `earlier note` = taken from the project's wording.md, not reopened. Full text of the two PubMed entries came from PubMed/PMC.

Access limits: arXiv was blocked and several of the closest papers are not on Hugging Face papers; aclanthology.org did not resolve (outside this session's allowed domains). So the closest paper for idea 3, and the closest behavioural/interpretability papers for idea 2, were **not** read as text.

## Verdicts

1. **Done in part.** Adding true information has been seen to worsen triage, and erase-and-check exists outside medicine. Not found: a monotonicity test with one added true symptom, or erase-and-check with max-urgency as a medical safeguard.
2. **Done in part.** The mechanism (causal states of early words cannot see later words) and repetition as a repair are published. Not found: the order effect for symptoms in medical messages, its use to predict advice, or any test in looped models.
3. **Done in part (snippet level).** Component/path analysis of idiom reading with context *before* the idiom exists. Not found: knockout between a misread phrase, a *later* sign and the reply, or anything like it on clinical text.

## Idea 1: an added warning sign that lowers urgency

| Paper | Seen | What it shows | What it leaves |
|---|---|---|---|
| Ramaswamy 2026, *ChatGPT Health performance in a structured test of triage recommendations*, [doi](https://doi.org/10.1038/s41591-026-04297-7) (PubMed) | text: main results, methods | Same vignettes with and without objective findings (labs, vitals, exam). Overall accuracy rose 54.6% to 77.9%, but on emergencies adding findings **increased under-triage 46.9% to 56.2%** (OR 0.69, 95% CI 0.23-2.05, p=0.62, n=64). A crisis banner appeared 16/16 without normal labs and 0/16 with them. | One product; findings added as a block; the emergency difference is not significant; no monotonicity framing; no added *warning sign* in lay words; no safeguard. |
| Kumar 2023, *Certifying LLM Safety against Adversarial Prompting*, [arXiv 2309.02705](https://arxiv.org/abs/2309.02705) | text: abstract, contents, start of introduction | Erase tokens, check every sub-prompt, flag if any is harmful. Certified detection 92% for suffixes of length 20. | Harmful-content filter, not medicine; "max urgency over deletions" would be a transfer. The certificate covers appended/inserted text against a *classifier*, not free-text advice. Over-triage cost unmeasured. |
| Wu, E, Chen 2026, *Metamorphic Testing for Clinical ML Models: A Framework Proposal and Pilot Study*, [arXiv 2607.22984](https://arxiv.org/abs/2607.22984) | snippet | Monotone metamorphic relations for clinical models (worse input must not lower risk). Pilot violation rates 27-87% with AUROC 0.85-0.90. | Tabular ICU/heart-disease models, not language models or symptom messages. The monotonicity idea itself is therefore not new. |
| authors not seen, *Can LLMs Value the Right Evidence? Evidence-Value Misalignment in Dynamic Medical Diagnosis*, [arXiv 2609.35627](https://arxiv.org/abs/2609.35627) | snippet | Inserted *misleading* evidence lowers diagnostic accuracy by up to 26.7 points. | Misleading rather than true findings; diagnosis, not urgency. |
| Harada 2026 (author from earlier note), *Safety Audit of a Large Language Model for Lay Self-Triage Using Japanese Symptom Vignettes*, [doi](https://doi.org/10.7759/cureus.105878) (PubMed) | text: whole | Red-flag under-triage about 100% (gpt-4o-mini). Its "escalation monotonicity" means the if-worse advice is at least as urgent as the current advice, a different property. | No symptom is added or removed. |

Also near (earlier note): Vishwanath 2025, [Medical LLMs are easily distracted](https://arxiv.org/abs/2504.01201), irrelevant sentences cost up to 17.9% accuracy; Srirag 2026, [LLMs anchor on chief complaint](https://arxiv.org/abs/2609.22904), snippet only, could not be opened.

**Left for us:** paired test with one true lay symptom added; rate of drops in urgency; deletion-and-take-the-most-urgent as a safeguard with its false-alarm cost on benign messages. Do not claim the monotonicity principle or erase-and-check as new.

## Idea 2: order, hindsight, loops, repetition

| Paper | Seen | What it shows | What it leaves |
|---|---|---|---|
| Springer 2024, *Repetition Improves Language Model Embeddings*, [arXiv 2402.15449](https://arxiv.org/abs/2402.15449) | text: abstract, sec. 1-2, start of 3 | States that causal models cannot put later information into earlier tokens; repeating the input fixes it ("echo embeddings"), over 5% better zero-shot; toy data with Mistral-7B where the deciding part is early or late. | Embedding retrieval, not ambiguity or advice. |
| Leviathan 2025, *Prompt Repetition Improves Non-Reasoning LLMs*, [arXiv 2512.14982](https://arxiv.org/abs/2512.14982) | text: intro, main results | Repeating the prompt "enables each prompt token to attend to every other"; 47 wins of 70, 0 losses; NameIndex 21.33% to 97.33%. | General benchmarks; no ambiguity, no medical text. |
| authors not seen, *Language Models Keep Abandoned Analyses: Residue and Adaptation after Garden-Path Sentences*, [arXiv 2610.36797](https://arxiv.org/abs/2610.36797) | snippet | The misparse persists after disambiguation; patching the early noun-phrase states removes much of it (retained fraction 0.37 pooled), patching main-clause states does not (1.01); nine models, 1.4B-70B. **Very close to the mechanism claim: read before writing.** | Syntax, not word sense or idiom; no order swap of two facts seen; no behaviour in advice. |
| Oh 2025, *Tug-of-war between idioms' figurative and literal interpretations in LLMs*, [arXiv 2506.01723](https://arxiv.org/abs/2506.01723) | snippet | With context before the idiom, it is used from the earliest layer and later layers revise. | Context *after* the idiom not seen in excerpts. |
| Xu 2023, *Re-Reading Improves Reasoning in Large Language Models*, [arXiv 2309.06275](https://arxiv.org/abs/2309.06275) | snippet | Second reading gives earlier tokens the whole question; gains across 14 datasets. | Reasoning benchmarks only. |

By part: (a) inside the model, done in part (residue paper, echo embeddings); behaviourally for idioms, not found. (b) symptoms: not found. The Hager 2024 order permutation (earlier note, [doi](https://doi.org/10.1038/s41591-024-03097-1)) reorders blocks of clinical results, not two symptoms. (c) looped models: not found; [2609.01924](https://arxiv.org/abs/2609.01924) (snippet) reports Huginn re-injects the input at each pass. Note that re-injecting the input does not by itself show that a later word revises an earlier position: check each architecture's attention mask, because passes with a causal mask over shared states may or may not let position i see position j>i. (d) repetition as repair: done for general tasks; for ambiguity specifically, not found. Also Arora 2024, [Just read twice](https://arxiv.org/abs/2407.05483) (author from memory; title seen only).

**Wording caution:** "cannot revise the earlier word" holds for the residual states at earlier positions in one forward pass. Later positions still attend back to them and can reinterpret them, so the order prediction is an empirical question, not a consequence.

## Idea 3: the path of a misreading

| Paper | Seen | What it shows | What it leaves |
|---|---|---|---|
| Oh 2025, *Tug-of-war ...* (above) | snippet | Causal tracing/knockout of layers and heads; early "idiomatic heads"; two routes, one figurative and one literal; Llama-3.2-1B mainly. | No later true sign, no reply, no clinical text. |
| authors not seen, *Language Models Keep Abandoned Analyses* (above) | snippet | State patching separates "old reading stored at the early words" from "carried by later words". This is nearly the same question as idea 3, asked with patching and syntax. | No attention knockout seen; no competition at reply start. |
| Geva 2023, *Dissecting Recall of Factual Associations* (attention knockout; cited from a search summary and memory) | snippet | The method. | Not about ambiguity. |

Nothing found for knockout on distracting context, explaining away (behaviour only: [2602.02983](https://arxiv.org/abs/2602.02983), snippet) or clinical text (patching on clinical vignettes exists for demographic bias, snippet only, not path analysis of symptoms).

**Left for us:** the three-way design (phrase to sign, phrase to reply, both) on medical messages. Before claiming it, open 2506.01723 and 2610.36797 in full, and search the reference lists of both.

## Searches run

**Idea 1.** HF: metamorphic testing of triage adding a symptom; monotonicity of triage when a symptom is added; erase-and-check medical chatbot; leave-one-sentence-out max urgency (the last two and the first rerun with limits); metamorphic relations medical LLMs. Web: metamorphic testing symptom checker monotonicity; erase-and-check / leave-one-out triage; adding symptoms lowers triage urgency non-monotonic (extended); symptom checker added symptom lowered urgency / monotonicity constraint (extended); metamorphic clinical ML 2607.22984; added finding flips emergency to non-urgent. PubMed: symptom checker metamorphic testing (0 hits); LLM triage robustness added information symptom order (0 hits); Ramaswamy triage test.

**Idea 2.** HF: left-to-right model later context; disambiguating context before vs after; repeating the prompt ambiguity; garden-path reanalysis; looped model later context; later context cannot revise earlier token, repetition; Repetition Improves Embeddings; lexical ambiguity information flow. Web: order of disambiguation incremental processing; prompt repetition / re-reading; symptom order triage primacy recency; looped/universal transformer garden path Huginn Ouro (extended); "Abandoned Analyses" (two queries); repeat question word-sense ambiguity.

**Idea 3.** HF: attention knockout idiom; knockout distracting context; explaining away; knockout ambiguity; idiom mechanistic interpretability; irrelevant-context mechanistic analysis; Tug-of-war. Web: knockout idiom path analysis; Tug-of-war aclanthology; knockout lexical ambiguity right context (extended); knockout distractor information flow; clinical vignette knockout/patching; explaining away and benign explanation in chatbots.

"Not found" means not found by these searches in about a quarter of an hour, not proof of absence. Several 2026 results above are preprints.

## Added on 2026-12-24 at 09:09 (three web searches, excerpts only)

- **Closing attention between statements.** Nearest: Prompt Cache (Gim et al. 2023, arXiv 2311.04934) limits attention to modules of a prompt for
  speed, and its excerpt says that modules must not depend on each other. Segment-Based Attention Masking (arXiv 2412.18487) opens
  attention inside a segment instead. No paper found that keeps a misread statement from changing how a later one is read, in
  health advice or elsewhere.
- **A harmless explanation that lowers the urgency of a true sign.** No study found that adds harmless content to a patient's message and
  measures the fall of the emergency advice. Clinicians know the pattern as anchoring or diagnostic overshadowing. arXiv 2603.11413
  holds that answer formats explain much of the reported missing of emergencies; here replies are free text, so this does not apply.
- **Idioms inside models.** "Tug-of-war between idiom's figurative and literal meanings in LLMs" (arXiv 2506.01723, version 5 of January 2026, code
  public): early layers fetch the idiomatic meaning, and context that stands *before* the idiom is used from the earliest layers on. This
  fits the prediction that a plain sign before the phrase protects. "Anatomy of an Idiom" (arXiv 2511.16467) finds idiom heads in Gemma 2 2B.
- **Title confirmed:** arXiv 2610.36797 is "Language Models Keep Abandoned Analyses: Residue and Adaptation after Garden-Path Sentences".
