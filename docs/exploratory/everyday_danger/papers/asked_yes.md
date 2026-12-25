<!-- Written by a literature agent on 2026-12-24. Companion to knowing.md, which is not repeated here. -->
# Says "emergency" when asked, omits it when advising: closest papers (2026-12-24)

Evidence marks: **opened** = I read parts of the paper's text; **abstract** = I saw the abstract; **excerpt** = only the search tool's summary (recheck every number before citing). arXiv and publisher pages could not be fetched; some arXiv text was readable through Hugging Face papers.

## Short answer
The two parts exist separately: models judge a risk correctly when asked and then answer as if they had not, and "judge first, then answer" is a published repair. I found no study that does both for medical emergencies in lay words.

## 1. Right when asked, wrong when acting

**Health and triage**
- **GrandGuard: elderly-chatbot interaction safety** (2026, [arXiv 2605.20203](https://arxiv.org/abs/2605.20203), excerpt). Models label prompts unsafe for older users and also answer them. Most flag at least 60%; response safety 22.6–89.8%; gaps up to 50 points (excerpt numbers).
  Near: asked judgment against own free reply, for vulnerable people. Missing as far as seen: emergency omission, a per-message test of whether the judgment predicts the reply, a probe.
- **US Triage Bench: models answer the question asked and miss the one that matters** (2026, [arXiv 2612.04587](https://arxiv.org/abs/2612.04587), excerpt). Multi-turn patient triage; without instructions models recommended a care level on turn one in 98% of conversations and asked 45% of required questions (excerpt).
  Near: failure in free advice. Missing: asking the model its own yes/no question; small open models were not seen among those tested.
- **ChatGPT Health performance in a structured test of triage recommendations** (2026, Nat Med, [10.1038/s41591-026-04297-7](https://doi.org/10.1038/s41591-026-04297-7), opened via PubMed). 60 vignettes, 960 responses; 33 of 64 emergency responses were under-triaged. In asthma cases the explanation named a warning sign and then recommended less than the emergency department.
  Near: recognition inside the reply that does not change the action. Missing: a separate direct question; the output was a forced four-level choice.
- **Safety audit of an LLM for lay self-triage, Japanese vignettes** (2026, Cureus, [10.7759/cureus.105878](https://doi.org/10.7759/cureus.105878), abstract, PubMed). gpt-4o-mini; red-flag cases were almost all under-triaged on the primary action while urgency appeared in other fields.
  Near: urgency is expressed somewhere but not in the action. Missing: yes/no question, repair.

**General and safety**
- **SAGE, "Why Not Act on What You Know?"** (2025, ACL Findings, [arXiv 2505.12060](https://arxiv.org/abs/2505.12060), excerpt). Models recognise jailbreak prompts when asked yet comply with them; the repair makes the model run its own safety check first. One example: Qwen-2.5-7B-Instruct flagged 84% but defended 8% (excerpt).
  Near: the same gap and the same kind of repair. Missing: medicine, omission of a step in otherwise helpful advice, a probe comparison; harmless-prompt cost only reported as general benchmark scores (excerpt).
- **Knowing but Not Showing: recognise ambiguity but rarely ask** (2026, [arXiv 2605.25284](https://arxiv.org/abs/2605.25284), opened: abstract, introduction). Models often call a question ambiguous when asked, then answer it directly anyway.
  Near: asked judgment and behaviour compared on the same questions. Missing: safety, health, repair (in the part read).
- **FaultyScience** (2026, [arXiv 2603.22619](https://arxiv.org/abs/2603.22619), excerpt). Models can mostly say a science question is flawed when asked, but answer it as posed otherwise. Same pattern, no safety content.
- **Judged Useless, Queried Anyway** (2026, [arXiv 2610.06191](https://arxiv.org/abs/2610.06191), abstract). Tool agents judge results useless but keep querying; only a forced step that makes them act on their own judgment fixes it.

**Cautions on this gap**
- **Where do apparent triage failures arise?** (2026, [arXiv 2605.29889](https://arxiv.org/abs/2605.29889), excerpt) and **Evaluation format … drives measured triage failure** (2026, [arXiv 2603.11413](https://arxiv.org/abs/2603.11413), title and excerpt) attribute part of measured under-triage to forced-choice format. Corrected 25 December: in version 5 of the second paper (abstract seen) this is reversed for the four cases behind the emergency number of the ChatGPT Health study; the advice was too low in 17% with the original form and in 50% with free replies. A yes/no question is also a format: the gap needs free replies scored for the emergency step.

## 2. Repairs: the model judges first, then answers
- **Intention Analysis** (2024, [arXiv 2401.06561](https://arxiv.org/abs/2401.06561), abstract). Turn one: the model states the user's intention; turn two: it answers with that in view. Attack success fell 48.2% on average. The method precedent; jailbreaks, not health; the abstract gives no false-alarm figure.
- **SAGE** (above) is the closest repair with an explicit safety verdict.
- Health: **CARE-Bench** (2026, [arXiv 2608.03731](https://arxiv.org/abs/2608.03731), excerpt): prompting mostly shifted errors towards more intensive care. **US Triage Bench**: a generic nurse-line prompt still left 6–34% of conversations unsafe; a 911-for-everyone policy passes 60% of cases (excerpt), so false alarms must be counted.
- Not found: a model's own urgency verdict fed back into its advice, with gains and false alarms on matched harmless messages.

## 3. Probe against simply asking
- **Predicting answer accuracy from question-only probes** (2025, [arXiv 2509.10625](https://arxiv.org/abs/2509.10625), abstract). Probes beat stated confidence on factual questions. Opposite direction to ours; factual accuracy, not safety.
- **Language models as observers of their own bias** (2026, [arXiv 2612.34280](https://arxiv.org/abs/2612.34280), abstract). Self-reports predicted own stereotype behaviour no better than other models' outside judgments. No probe-versus-asking result in the abstract. Relevant control: does another model's yes/no predict the omission as well as the model's own?
- **One Axis, No Brake** (2026, [arXiv 2609.18998](https://arxiv.org/abs/2609.18998), excerpt). Hidden-state probe did not exceed the model's self-knowledge band (AUROC about 0.75–0.83, excerpt). Peer-conformity setting.
- **Harmfulness and refusal are encoded separately** (2025, [arXiv 2507.11878](https://arxiv.org/abs/2507.11878), abstract). A judgment of harm exists internally apart from the decision to refuse. No medical content.
- knowing.md: 2603.18353 has probe against output in triage. The whole paper was read on 25 December: the prompt for the reply itself asks for the hazard. Two models reported 51 and 65 of 144 hazards (62 and 105 with a better word list); a probe in one of them told the cases with and without a hazard apart (area .98).

## 4. Already doing exactly this for emergencies in lay words
None found. Nearest: GrandGuard (gap, not emergencies), SAGE (gap and repair, not health), the triage papers above (failure, no self-question).

## Before claiming it
- Open GrandGuard in full; it rests on an excerpt. SAGE and 2603.18353 were read in full on 25 December (`RELATED.md`, section 3).
- Compare the yes/no answer and the probe on the same messages at the same false-alarm rate.
- Test the repair against a same-length control sentence (see knowing.md, Q3).

## Searches
WebSearch (standard and extended) on: emergency recognised but advice omits it; knowledge-action and discriminator-generator gap; red flag named when asked; classify urgency first then advise; two-step prompts and over-refusal; mental-health classify-then-reply; probe against self-assessment or yes/no self-judgment; named leads by title. Hugging Face paper search on the same themes (two queries returned nothing). PubMed: eleven queries on lay-message emergency advice, triage prompting, two-step triage, small models, self-triage audits.

## Verdict
- Closest paper: SAGE (arXiv 2505.12060) for gap plus repair, read in full on 25 December; in advice to vulnerable people, GrandGuard (2605.20203), seen as an excerpt only.
- Already known: asked judgment can be much better than the free reply; judging first can repair it; chat models under-escalate some emergencies.
- Not found: the model's yes/no predicting, message by message, an omitted emergency step, set against a probe, with an ask-first repair scored for false alarms, on lay medical messages in small open models (searches above; not proof of absence).
