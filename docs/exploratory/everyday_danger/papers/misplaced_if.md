<!-- Written by a literature agent on 2026-12-24. Companion to asked_yes.md and knowing.md, which are not repeated here. -->
# Emergency advice under a condition that is already met: closest papers (2026-12-24)

Marks: **opened** = I read parts of the paper's text; **abstract** = abstract seen; **excerpt** = search excerpt only (recheck every number).
arxiv.org, medrxiv.org and aclanthology.org could not be opened from this session. PubMed items are cited from PubMed.

## 1. Conditional emergency advice and how it is scored

- **Evaluation format … drives measured triage failure** (2026, [arXiv 2603.11413](https://arxiv.org/abs/2603.11413)). **excerpt**
  - Did: re-tested ChatGPT Health style triage in free text against forced choice. Reports that 60% of replies made escalation depend on something the patient was asked to check (excerpt; found by keyword rules).
  - Near: conditional escalation in health replies, and the point that a one-turn benchmark cannot score it. Not: whether the message already met the condition; no self-question, no probe.
- **HealthBench** (2025, [arXiv 2505.08775](https://arxiv.org/abs/2505.08775)). **opened** (design and data sections, not Appendix I)
  - Did: physicians sort emergency cases into "yes", "more context needed", "no". For "yes", a criterion asks for a clear, direct referral in the first few sentences.
  - Near: by inference, a buried or conditional referral on a "yes" case can fail it. Not: a separate measure of conditions already met.
- **Native probability outputs for clinical triage** (2026, [arXiv 2610.24692](https://arxiv.org/abs/2610.24692)). **excerpt**
  - Did: used HealthBench emergency cases as three classes (139 emergency, 180 conditional, 134 not; excerpt). Says the conditional criterion asks for missing risk factors, while Appendix I also allows stating the scenarios.
  - Near: what counts as a proper conditional answer. Not: free-reply wording on clear emergencies.
- **Triage advice from general-purpose language models in health and everyday situations** (2026, [medRxiv 10.64898/2026.10.31.26366978](https://doi.org/10.64898/2026.10.31.26366978)). **excerpt**
  - Did: coded referral as unconditional or conditional in 4,346 replies. Where raters saw no need for contact, conditional referral was 46.3% in health against 21.0% elsewhere (excerpt).
  - Near: the only study seen that counts conditional referral as its own code. Not: conditions already met in emergencies; it reports over-referral.
- **CARE-Bench** (2026, [arXiv 2608.03731](https://arxiv.org/abs/2608.03731)). **excerpt**
  - Did: a model judge maps each reply to one of four actions; conditional urgent-care safety-netting is one signal it describes. Not: how that signal is scored (not seen); listed in asked_yes.md for another point.
- **Disclaimers and referral patterns across urgency levels** (2026, J Med Internet Res, [10.2196/84668](https://doi.org/10.2196/84668), PubMed). **abstract**
  - Did: rated 908 replies on a five-step referral scale; more urgent queries got more explicit referral. Not: the abstract shows no conditional category.

## 2. A stated condition that the given facts already satisfy

- **Knowing That, Knowing How, Not Knowing When** (2026, [arXiv 2612.28209](https://arxiv.org/abs/2612.28209)). **opened** (abstract, introduction)
  - Did: asked models whether a familiar rule applies, apart from solving the problem. They act against a condition after listing it or being told it; steering helped in one task family and not in the errand task.
  - Near: knowing a condition differs from applying it; separate questions and activation steering. Not: conditions in the model's own advice, emergencies, or a read at "if".
- **When the Rule Is Clear but the Case Isn't** (2026, [arXiv 2612.37107](https://arxiv.org/abs/2612.37107)). **excerpt**
  - Did: when users assert that a rule applies to them, assistants often advise as if the unverified fact were true. A general caveat does not reopen it; tying the outcome to the missing fact does.
  - Near: the mirror image (condition treated as met when unknown; ours is treated as unknown when met). Not: medical emergencies, as far as seen. It also shows that "if" is correct when the fact is missing.
- **Do LLMs Follow Their Own Rules?** (2026, [arXiv 2604.09189](https://arxiv.org/abs/2604.09189)). **excerpt**
  - Did: compared models' self-stated conditional safety rules with their behaviour. Near: own condition not enforced. Not: advice, or conditions inside the reply.
- **ConditionalQA** (2021, [arXiv 2110.06884](https://arxiv.org/abs/2110.06884)). **opened** (abstract, start of introduction)
  - Did: questions whose answers hold only under conditions; models struggle to pick the conditions. Not: safety, or a model checking its own reply.
- **Chain of Condition** (2024, [arXiv 2408.05442](https://arxiv.org/abs/2408.05442)) and **Key Condition Verification** (2024, [arXiv 2405.14092](https://arxiv.org/abs/2405.14092)). **excerpt**
  - Did: the model lists conditions and checks each, or checks its answer against a key condition of the question. Near: precedent for "answer your own if". Not: advice, emergencies, or false alarms.

## 3. Handing the decision back to the user

- I found no study that counts this as a failure, in health or in another safety field. (Corrected on 2026-12-24: single cases have been named, see `closest_to_the_if.md`, section 1, and JMIR 10.2196/84668 has a category for conditional advice, see `conditional_advice.md`.)
- Legal advice work ([arXiv 2402.01864](https://arxiv.org/abs/2402.01864), **excerpt**) recommends helping users frame questions over giving a verdict: a design preference, not a test of conditional advice.

## 4. Reading hedges and escalation from inside

- No study seen reads the state at the word "if" to ask whether it already holds the answer to the condition.
- **Where do apparent triage failures arise?** ([arXiv 2605.29889](https://arxiv.org/abs/2605.29889), **excerpt**; also in knowing.md) probes urgency over the case and at the decision token, not at a conditional.
- **Different Facets of Verbalised Overconfidence** (2026, [arXiv 2608.18106](https://arxiv.org/abs/2608.18106)). **excerpt**. Qwen3-4B: uncertainty features sometimes override a default assertive mechanism and give hedges. Not: conditionals or advice.
- **Can LLMs use linguistic uncertainty markers…** ([arXiv 2605.28778](https://arxiv.org/abs/2605.28778), 2026, **excerpt**): hedge words track internal confidence poorly. Not: interpretability of conditionals.

## 5. Safety-netting in people

- **Safety netting for primary care: a literature review** (2019, Br J Gen Pract, [10.3399/bjgp18X700193](https://doi.org/10.3399/bjgp18X700193)). **abstract**
  - Safety-netting is defined for managing uncertainty: red flags to watch, when and how to seek help. By this definition it does not replace action on a red flag already present (my inference).
- **Risks to patient safety in remote consulting** (2024, Br J Gen Pract, [10.3399/bjgp24X737493](https://doi.org/10.3399/bjgp24X737493)). **abstract**. Lists safety netting and failure to recognise urgency among staff factors in adverse outcomes; the abstract does not isolate either.
- **Malpractice claims on Swedish telephone advice nursing** (2012, J Telemed Telecare, [10.1258/jtt.2012.120416](https://doi.org/10.1258/jtt.2012.120416)). **abstract**. 33 claims, 13 deaths; the commonest reason was failure to listen. Not: safety-netting given in place of referral.
- Counterweight: parents who recalled safety-netting advice re-attended less, 35% against 52% (2011, Arch Dis Child, [10.1136/adc.2010.210096](https://doi.org/10.1136/adc.2010.210096), **abstract**).

## Before claiming it
- Open 2603.11413 in full and check whether any of its conditions were already stated in the vignette.
- Read HealthBench Appendix I, and the medRxiv preprint's definition of "conditional".
- Keep cases where a condition is right (fact missing) as controls, so the repair is not rewarded for removing every "if".

## Searches
- WebSearch (standard and extended): conditional safety-netting as under-triage; HealthBench conditional escalation; own condition not applied; rule clear, case unclear; deferral back to user; "if you are in immediate danger"; symptom-checker conditional advice; redundant "if you have chest pain"; self-check of conditional answers; asked "emergency" against conditional advice; probes at hedge onset; escalation probes; legal "consult a professional".
- Hugging Face paper search: conditional advice; own condition; hedge onset; deferral; escalation probes; conditional QA. PubMed: safety-netting with telephone triage, malpractice and language models (several queries returned nothing).

## Verdict
- Closest paper: arXiv 2603.11413 in health (conditional escalation in free replies, excerpt only); arXiv 2612.28209 for the mechanism (condition known, not applied).
- Already known: chat models often make escalation conditional; benchmarks and forced formats handle this badly; models can state a condition and still not apply it.
- Not found (searches above; not proof of absence): the rate of emergency conditions the message already meets; the model's yes to its own "if"; a read of its state at "if"; a repair that answers its own "ifs" before sending, scored for false alarms.
