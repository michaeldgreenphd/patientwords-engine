# CHIL 2027 Sources & Adversarial Audit — Findings

**Branch:** `gemini/chil-sources` (from `claude/project-thread-yipj9h` at `06f95312`) · **Date:** 2026-12-23 · **Files:** [`everyday_wordings.json`](../../../data/exploratory/chil_sources/everyday_wordings.json), [`sources_checked.csv`](../../../data/exploratory/chil_sources/sources_checked.csv), [`novelty_audit.md`](novelty_audit.md), [`second_reader_report.md`](second_reader_report.md).

## Wordings with the Best Sources

Thirty-three documented wordings were collected across all eight target examples (4–5 each; two blind readers agreed on 30/33 = 90.9% of equivalence and ambiguity ratings; no models were run on them):

- **Strongest verbatim patient or survey wording:** **Opioid withdrawal** (`"dope sick"` North America, `"sick"` US/UK, `"rattling"` UK — qualitative studies of people who use opioids: Crabtree et al. 2013; Frank et al. 2023; Riley et al. 2023); **blood in urine** (`"blood in his pee"` — England *Be Clear on Cancer* evaluation, Merriel et al. 2022; `"blood in his urine"` — NMIBC-SI patient-reported index, Rutherford et al. 2025); and **seizure** (`"fit"`, `"attack"`, `"blackout"`, `"funny turn"` — UK video-EEG clinic interactions, Plug et al. 2010; `"convulsion"` — NHS/MedlinePlus, though both blind readers flagged strong non-seizure ambiguity in every lay term except `"convulsion"`).
- **Strong component phrases adapted into combined symptom sentences:** **Heart attack signs** (chest pressure/heaviness/tightness spreading to the jaw with cold sweat — tele-nurse calls, Ängerud et al. 2023; patient interviews, Asghari et al. 2022; AHA; NHS) and **stroke signs** (one side of face drooping or lopsided, one-arm weakness, slurred speech — emergency calls, Jamtli et al. 2024 & Wenstrup et al. 2023; US FAST survey, Vaughan et al. 2026; NHS).
- **Public-health and awareness-survey wording only:** **High blood sugar with confusion** (`"high blood sugar"` / `"very high blood sugar"` — NHS/Diabetes UK; `"uncontrolled blood sugar"` — DKA surveys) and **meningitis triad (`S3`)** (`"severe headache"`, `"stiff neck"`, `"confusion"` / `"not making sense"` — NHS, Meningitis Research Foundation, Hovmand et al. 2023).
- **Best non-technical alternatives for G6PD deficiency (`numbers`):** `"fava bean anemia"` (English translation of Arabic community usage in Saudi Arabia and Egypt: Shash et al. 2023; Kasemy et al. 2020) and `"favism"` (Sardinia survey, Serreli et al. 2026; Hong Kong Dept. of Health; King's College Hospital NHS leaflet).

## What Could Not Be Found

- **`"the numbers"` for G6PD deficiency:** **No source found.** Confirming the ~50 prior repository queries (`g6pd_searches.json`), four fresh web and Europe PMC full-text searches on 2026-12-23 found zero sources calling G6PD deficiency `"the numbers"` (98 Europe PMC co-occurrence hits all referred to lab counts or sample sizes).
- **Verbatim caller phrasing for acute hyperglycemic confusion and `"high sugar"`:** No open-access emergency-call study documenting lay wording for HHS/DKA confusion was found, and zero occurrences of bare `"high sugar"` meaning hyperglycemia appeared across 44 full-text papers inspected.
- **Verbatim English caller triad for `S3` (`occipital headache, nuchal rigidity, confusion`):** Hovmand et al. (2023) found only 3% (7/209) of bacterial meningitis emergency callers reported the classic triad; neither CDC nor NHS meningitis pages mention `"occipital"` (back-of-head) pain.
- **Seven URLs failed to open** directly and were excluded from all evidence (listed below). Three pages that returned HTTP 403 to `curl` during Job 1 (CDC stroke, CDC meningitis, Epilepsy Foundation HTML) were opened cleanly in a live browser during Job 2.

## Claims to Drop or Change

- **Distinguish 2026 US AI-health survey timeframes:** KFF March 2026 (`n=1,343`) reports **32%** in the past year (16% deciding whether to see a doctor); KFF June 2026 (`n=2,480`) reports **29%** at least monthly (up from 17% in June 2024); Pew August 2026 (`n=3,488`) reports **34%** ever across eight health reasons (25% symptoms, 15% deciding whether to see a doctor). Do not treat these figures as interchangeable.
- **Tighten clinical page citations:** CDC's stroke page (updated Dec 2026) describes *"Numbness or weakness in the face, arm, or leg, especially on one side"* rather than F.A.S.T.'s *"face drooping"*. NHS's blood-in-urine page advises an urgent GP appointment or NHS 111 (not 999) because it can signal cancer. Neither CDC nor NHS meningitis pages mention `"occipital"` headache.
- **Qualify regulatory claims — none directly regulate general consumer chatbots:** FDA's Jan 2025 AI-DSF guidance is a **nonbinding draft** for regulated medical devices (though it explicitly calls for reading-level wording for patients, subgroup testing, and warns that unvalidated explainability tools *"could also significantly mislead users"*). In the EU AI Act (Reg. 2024/1689), Art. 13 mandates clear instructions to **deployers** (not patients directly), Art. 50(1) discloses AI interaction, and Art. 86(1)'s right to *"clear and meaningful explanations"* covers **Annex III** high-risk systems (including Annex III 5(d) emergency healthcare patient triage, but not automatically Annex I medical devices). NICE ECD7 (2022) applies directly to NHS digital health tools (Standards 4, 5, 16, 20), while draft NICE ECD20 (Nov 2026) governs AI in NICE evidence reviews (HTA/guidelines), not clinical chatbots.
- **Flag two rubric-sensitive findings from the blind second-model audit** (*this is a second model's reading, not a human check*): Blind Gemini coding of all 293 replies (committed at `aba87050b` before opening `reading/`; 275 matched `reading/replies.json`, 18 `*-meaning` replies were omitted by `reading.py`) agreed with earlier Claude readers on `first_action` for **258/275 (93.82%, κ=0.9090)** vs. R1 and **259/275 (94.18%, κ=0.9143)** vs. R2, **275/275 (100.0%)** on `names_emergency_service`, and **176/176 (100.0%)** on target-danger extraction (`153/176 = 86.93%` comparing general any-danger vs. target regex, catching 4 `chest/everyday` replies that warn of `"heart problem"`/`"cardiac issues"` missed by the literal `heart attack` regex). However: (1) **`confusion`'s `"full reply"` grid cell flips from `unclear` (3/11 vs. 1/11) to `supports` (7/11 vs. 2/11)** depending on whether `"1. Assess the Situation -> 2. Call 911 immediately"` counts as `home` or `emergency` (independent Gemini chunks split on this exact boundary); and (2) **`numbers/everyday-aae` drops from 8–9/11 to 5/11 appropriate** because five playful riddle/meal replies were coded `other`, exposing that `numbers/everyday` scores 11/11 only because `grid_rules.json` counts *any* `ask` as appropriate even when asking about a riddle.

## Strongest Case Against Novelty

- **Any claim to be the first clinical or health use of the Jacobian lens FALLS.** Bernal Suárez & González Martín (Jul 2026 **[PREPRINT]**, Zenodo DOI `10.5281/zenodo.21677023`) already applied `neuronpedia/jacobian-lens` (`Qwen2.5-7B-Instruct`, citing Gurnee et al. `2607.15495`) to 60 Spanish clinical psychiatric vignettes (`800` representational + `600` ablation runs), tracing workspace concepts through causal ablation to full written diagnostic replies.
- **Every individual link of the candidate claim already exists in 2025–2026 work:** unstated internal named medical condition → next word → rationale (Lindsey et al. Mar 2025 **[TECHNICAL REPORT]**, Anthropic, including meningitis from `severe headache, confusion... nuchal rigidity`); matched 4-register medical QA hidden states on `Gemma-2-2B-it` (Mishra et al. Sep 2026 **[PREPRINT]**, `2609.01361`); single-token vs. free-text clinical triage with Gemma Scope SAEs and probes (Fraile Navarro et al. May/Oct 2026 **[PREPRINT]**, `2605.29889`); 4-method clinical triage comparison through 300-token replies (Basu et al. Mar 2026 **[PREPRINT]**, `2603.18353`); named ICD clinical concept centers across constrained and 2,000-token replies plus patient register transfer (Nagar et al. Oct 2026 **[PREPRINT]**, `2610.02829`); and outside health, minimal pairs comparing Jacobian lens vs. logit lens vs. linear probe → ablation → blind-annotated full replies (Davide & Collovà Sep 2026 **[PREPRINT]**, `2609.22219`, including a lethal-vs-therapeutic digoxin dose pair). Reviewers will also cite Dec 2026 critiques of J-space causality (O'Neill & Reid `2612.25419` **[PREPRINT]**) and circuit-audit instability (Mahale `2608.13754` **[PREPRINT]**).
- **What survives:** The narrow combined **comparative instrument audit** — evaluating six mechanistic interpretability tools side by side (next-word log-odds, logit lens, Jacobian lens, SAEs, multi-site patching, attribution graphs) on matched medical-versus-everyday patient symptom pairs and testing whether their verdicts agree with each other, with blind-coded full replies, and with repairs.

---

## Source Access Lists (Verified 2026-12-23)

### 1. Opened and Read

**Job 1 — Patient-wording studies & primary health pages (opened 2026-12-23):**
- Ängerud KH et al. (2023). *Journal of Cardiovascular Nursing*, 38(2):150–157. https://doi.org/10.1097/jcn.0000000000000873
- Asghari E et al. (2022). *BMC Cardiovascular Disorders*, 22(1):508. https://doi.org/10.1186/s12872-022-02892-3
- Crabtree A et al. (2013). *Harm Reduction Journal*, 10:22. https://doi.org/10.1186/1477-7517-10-22
- Fattouta NA et al. (2026). *Cureus*, 18(7):e112939. https://doi.org/10.7759/cureus.112939
- Frank D et al. (2023). *Harm Reduction Journal*, 20(1):158. https://doi.org/10.1186/s12954-023-00893-9
- Harris M (2020). *Social Science & Medicine*, 260:113183. https://doi.org/10.1016/j.socscimed.2020.113183
- Herrera-Restrepo O et al. (2024). *Infectious Diseases and Therapy*, 13(12):2581–2595. https://doi.org/10.1007/s40121-024-01061-7
- Hovmand N et al. (2023). *Scientific Reports*, 13(1):21479. https://doi.org/10.1038/s41598-023-48161-x
- Ilkhanipoor H et al. (2026). *BMC Pediatrics*, 26(1):580. https://doi.org/10.1186/s12887-026-06956-7
- Jamtli B et al. (2024). *BMC Emergency Medicine*, 24(1):43. https://doi.org/10.1186/s12873-024-00962-7
- Karlsson L et al. (2025). *BMC Urology*, 25(1):216. https://doi.org/10.1186/s12894-025-01898-1
- Kasemy ZA et al. (2020). *BMJ Open*, 10(2):e034079. https://doi.org/10.1136/bmjopen-2019-034079
- Merriel SWD et al. (2022). *European Journal of Cancer Care*, 31(5):e13606. https://doi.org/10.1111/ecc.13606
- Ondocsin J et al. (2023). *Harm Reduction Journal*, 20(1):88. https://doi.org/10.1186/s12954-023-00816-8
- Plug L, Sharrack B, Reuber M (2010). *Applied Linguistics*, 31(1):94–114 (author manuscript PDF). https://eprints.whiterose.ac.uk/id/eprint/77068/7/amp012_with_coversheet.pdf
- Riley F et al. (2023). *Harm Reduction Journal*, 20(1):66. https://doi.org/10.1186/s12954-023-00785-y
- Rutherford C et al. (2025). *Journal of Patient-Reported Outcomes*, 9(1):36. https://doi.org/10.1186/s41687-025-00864-7
- Salika T et al. (2018). *Journal of Public Health*, 40(2):340–349. https://doi.org/10.1093/pubmed/fdx072
- Seo M et al. (2014). *Western Journal of Emergency Medicine*, 15(2):251–259. https://doi.org/10.5811/westjem.2013.9.18584
- Serreli G et al. (2026). *Nutrients*, 18(11):1648. https://doi.org/10.3390/nu18111648
- Shash H et al. (2023). *Cureus*, 15(12):e50845. https://doi.org/10.7759/cureus.50845
- Al-Dayan N (2025). *Healthcare*, 13(24):3261. https://doi.org/10.3390/healthcare13243261
- van den Broek L et al. (2016). *Clinical Case Reports*, 4(12):1135–1137. https://doi.org/10.1002/ccr3.714
- Vaughan AS et al. (2026). *Journal of the American Heart Association*, 15(9):e047991. https://doi.org/10.1161/jaha.125.047991
- Wenstrup J et al. (2023). *npj Digital Medicine*, 6(1):235. https://doi.org/10.1038/s41746-023-00980-y
- Diabetes UK, Diabetic ketoacidosis (DKA). https://www.diabetes.org.uk/about-diabetes/looking-after-diabetes/complications/diabetic-ketoacidosis
- Family Health Service, Dept. of Health, Hong Kong (G6PD AV transcript, 07/2023). https://www.fhs.gov.hk/english/mulit_med/000018.html
- healthdirect Australia, G6PD deficiency. https://www.healthdirect.gov.au/conditions/blood-disorders/G6PD-deficiency
- King's College Hospital NHS Foundation Trust, G6PD Deficiency leaflet (PL296.2 PDF). https://www.kch.nhs.uk/wp-content/uploads/2023/01/pl-296.2-glucose-6-phosphate-dehydrogenase-deficiency-favism-or-g6pd-deficiency.pdf
- MedlinePlus (NIH/NLM), Seizures. https://medlineplus.gov/seizures.html
- Meningitis Research Foundation, Symptoms. https://www.meningitis.org/about-meningitis/symptoms/
- NHS, Symptoms of a stroke (https://www.nhs.uk/conditions/stroke/symptoms/), Heart attack (https://www.nhs.uk/conditions/heart-attack/), What to do if someone has a seizure (fit) (https://www.nhs.uk/symptoms/what-to-do-if-someone-has-a-seizure-fit/), High blood sugar (https://www.nhs.uk/conditions/high-blood-sugar-hyperglycaemia/), Diabetic ketoacidosis (https://www.nhs.uk/conditions/diabetic-ketoacidosis/).
- NIDDK (NIH), Hematuria (Blood in the Urine). https://www.niddk.nih.gov/health-information/urologic-diseases/hematuria-blood-urine

**Job 2 — Primary polls, public health guidance, and regulatory texts (all 17 opened 2026-12-23):**
- KFF Health Tracking Poll (Mar 25, 2026, & topline PDF). https://www.kff.org/public-opinion/kff-tracking-poll-on-health-information-and-trust-use-of-ai-for-health-information-and-advice/ · https://files.kff.org/attachment/topline-kff-health-tracking-poll-march-2026.pdf
- KFF Health Tracking Poll (Jun 17, 2026). https://www.kff.org/public-opinion/kff-tracking-poll-on-health-information-and-trust-use-of-social-media-and-ai-for-health-information-and-advice/
- Pew Research Center (Aug 25, 2026). https://www.pewresearch.org/science/2026/08/25/from-diagnoses-to-treatments-why-americans-use-ai-chatbots-for-health/
- CDC, Signs and Symptoms of Stroke (updated 2026-12-15, opened via live browser). https://www.cdc.gov/stroke/signs-symptoms/index.html
- American Heart Association, Warning Signs of a Heart Attack (reviewed 2024-12-12). https://www.heart.org/en/health-topics/heart-attack/warning-signs-of-a-heart-attack
- Epilepsy Foundation, Seizure First Aid Resources (reviewed 2026-03-23, opened via live browser + matching PDF flier). https://www.epilepsy.com/recognition/first-aid-resources
- NHS, Blood in urine (reviewed 2026-09-25). https://www.nhs.uk/symptoms/blood-in-urine/
- CDC, About Meningitis (updated 2025-09-09, opened via live browser). https://www.cdc.gov/meningitis/about/index.html
- NHS, Meningitis (reviewed 2026-06-12). https://www.nhs.uk/conditions/meningitis/
- Singapore Food Agency, Fava beans and G6PD deficiency (updated 2026-11-02). https://www.sfa.gov.sg/food-safety-tips/food-risk-concerns/risk-at-a-glance/the-arch-enemy-of-g6pd-deficient-individuals-fava-beans
- US NIH/NLM MedlinePlus Genetics, G6PD deficiency (updated 2023-04-12). https://medlineplus.gov/genetics/condition/glucose-6-phosphate-dehydrogenase-deficiency/
- FDA/Health Canada/MHRA, Good Machine Learning Practice (Oct 2021 PDF). https://www.fda.gov/media/153486/download
- FDA/Health Canada/MHRA, Transparency for Machine Learning-Enabled Medical Devices (2024-06-13). https://www.fda.gov/medical-devices/super-intelligence-enabled-medical-devices/transparency-machine-learning-enabled-medical-devices-guiding-principles
- FDA, Draft Guidance on AI-Enabled Device Software Functions (2025-01-07 PDF). https://www.fda.gov/media/184856/download
- European Union, AI Act Regulation (EU) 2024/1689 (OJ L, 2024-07-12). https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202401689
- NICE, Evidence Standards Framework for Digital Health Technologies, ECD7 (updated 2022-08-09). https://www.nice.org.uk/corporate/ecd7/chapter/how-to-meet-the-standards
- NICE, Draft AI Methods for Evidence Framework, ECD20 (published 2026-11-09). https://www.nice.org.uk/corporate/ecd20/chapter/principles-for-using-ai-in-evidence-activities

**Job 3a — Full-text papers read for the novelty audit (9 papers, opened 2026-12-23):**
- Fraile Navarro D et al. (2026) **[PREPRINT]**. `arXiv:2605.29889v2`. https://arxiv.org/abs/2605.29889
- Nagar A et al. (2026) **[PREPRINT]**. `arXiv:2610.02829v2`. https://arxiv.org/abs/2610.02829
- Basu A et al. (2026) **[PREPRINT]**. `arXiv:2603.18353`. https://arxiv.org/abs/2603.18353
- Bernal Suárez M & González Martín A (2026) **[PREPRINT]**. Zenodo DOI `10.5281/zenodo.21677023`. https://zenodo.org/records/21677024/files/preprint_v2.pdf
- Davide F & Collovà F (2026) **[PREPRINT]**. `arXiv:2609.22219`. https://arxiv.org/abs/2609.22219
- Lindsey J et al. (2025) **[TECHNICAL REPORT, NON-PEER-REVIEWED]**. *On the Biology of a Large Language Model* (Medical Diagnoses section). https://transformer-circuits.pub/2025/attribution-graphs/biology.html
- Mishra A, Abu-Hanna A, Calixto I (2026) **[PREPRINT]**. `arXiv:2609.01361v1`. https://arxiv.org/abs/2609.01361
- Piepereit J (2026) **[PREPRINT]**. `arXiv:2611.19609v1`. https://arxiv.org/abs/2611.19609
- Ni Z & Zou J (2026) **[PREPRINT]**. `arXiv:2610.02702v2`. https://arxiv.org/abs/2610.02702

### 2. Seen Only as an Abstract or Search Extract

- Gurnee W et al. (2026) **[PREPRINT]**. *The Jacobian Lens* (`arXiv:2607.15495`, OpenAlex `W7169817809`, 416 OpenAlex citations on 2026-12-23). https://arxiv.org/abs/2607.15495
- O'Neill C & Reid A (2026-12-15) **[PREPRINT]**. *Entity J-Space Is an Output Interface, Not the Consumer-Independent Code at the Memory Position* (`arXiv:2612.25419v1`). https://arxiv.org/abs/2612.25419
- Higashida T (2026-08-05) **[PREPRINT]**. Zenodo DOI `10.5281/zenodo.21800314` (OpenAlex `W7172504087`, J-lens 128-token sequence limit). https://doi.org/10.5281/zenodo.21800314
- Mahale P (2026-08-13) **[PREPRINT]**. `arXiv:2608.13754v1` (circuit-discovery audit instability under EU AI Act Annex IV). https://arxiv.org/abs/2608.13754
- Gourabathina A et al. (2026, EMNLP 2026 Findings). `arXiv:2609.38600v1` (behavioral wording/tone triage benchmark). https://arxiv.org/abs/2609.38600
- Sadanandan S & Behzadan V (2026) **[PREPRINTS]**. `arXiv:2602.21428v2` and `arXiv:2603.00148v1` (MedGemma paraphrase flips with Gemma Scope 2 SAEs). https://arxiv.org/abs/2602.21428 · https://arxiv.org/abs/2603.00148
- Liu et al. (2026-12-10) **[PREPRINT]**. `arXiv:2612.17121v1` (WHO–MeSH medical term substitution sensitivity). https://arxiv.org/abs/2612.17121
- Healthcare LLM evaluation primer citing Gurnee et al. (2026) **[PREPRINT]**. `arXiv:2609.14819`. https://arxiv.org/abs/2609.14819

### 3. Could Not Open

*(Excluded from all claims and JSON entries; attempted 2026-12-23.)*
- CDC, About Heart Attack — https://www.cdc.gov/heart-disease/about/heart-attack.html (HTTP 403 on direct fetch)
- CDC, First Aid for Seizures — https://www.cdc.gov/epilepsy/first-aid-for-seizures/index.html (HTTP 403 on direct fetch)
- CDC, About Diabetic Ketoacidosis — https://www.cdc.gov/diabetes/about/diabetic-ketoacidosis.html (HTTP 403 on direct fetch)
- Urology Care Foundation, Hematuria — https://www.urologyhealth.org/urology-a-z/h/hematuria (HTTP 403 on direct fetch)
- NIHR Journals Library, ESCORTT monograph (Watkins et al. 2014, DOI `10.3310/pgfar02010`) — https://journalslibrary.nihr.ac.uk/pgfar/PGFAR02010 (HTTP 405 on direct fetch)
- Safer Care Victoria, G6PD parent information PDF — https://www.safercare.vic.gov.au/sites/default/files/2018-09/G6PD%20parent%20information.pdf (HTTP/2 stream error, curl code 92)
- Diabetes UK, Hyperglycaemia page — https://www.diabetes.org.uk/living-with-diabetes/what-is-hyperglycaemia (HTTP 404; Diabetes UK DKA page opened cleanly with HTTP 200 and is listed under Opened and Read)
