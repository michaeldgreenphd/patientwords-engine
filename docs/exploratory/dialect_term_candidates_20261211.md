# Dialect and slang health terms: candidate stimuli (2026-12-11)

Status: draft pending domain review. This is a preparation record. Nothing here
seeds generation until the physician and linguist reviewers approve it, the same
rule that `data/patient_lexicon.draft.json` carries.

## What this adds

72 candidate entries, each an everyday health term paired with a medical term or
marked as having none (some terms appear in more than one entry):

- `data/dialect_term_candidates.draft.json`: 20 terms attested in published
  sources. For 12 of them the abstract or full text was read through PubMed.
- `data/interview_attestations.draft.json`: 52 places where participants used
  such a term, in 47 interviews from Anthropic's public "Your thoughts on AI"
  release, across 12 interview languages and 20 interview countries.
- `scripts/rebuild_interview_attestations.py`: rebuilds the interview text views
  from a reader's own download of the release (see *Interview text stays out of
  git*).

The main limit comes first: most of these terms do not mean the same thing as the
nearest medical term. Of the 52 interview entries, 18 are full or likely full
equivalents (7 full, 6 likely full, 5 full but nonspecific). Of the 20 published
entries, 3 are (1 full, 2 likely full). The rest name a different illness model,
cover several diagnoses, or have no medical counterpart. *Design points* explains
why that matters for paired stimuli.

## Interview text stays out of git

This repository is public and the interview text is the participants' own words,
so no interview text is committed. Each interview entry holds the interview id,
the turn index, character offsets, a SHA-256 hash of the turn, and our own
annotations. The one field taken from the turns is `term_label`: a dictionary
form of the term, at most four words, usually identical to the term as written
and sometimes normalised. Where a turn names a place, the annotations say only
that it does.

The release lets participants ask for their interview to be removed. If a later
release drops an interview, the rebuild reports it as missing; if a turn changes,
the hash check fails. Either way the rebuild reports the entry and leaves it out
instead of reconstructing removed text, and the entry should be deleted from the
index.

### Rebuilding the three experiment views

```
python scripts/rebuild_interview_attestations.py \
    --release /path/to/transcripts.jsonl.zip --out /path/outside/the/repository
```

The script reads `transcripts.jsonl.zip` or `transcripts.jsonl` with the standard
library, or `transcripts.parquet` if `pyarrow` is installed. It refuses an output
folder inside any git checkout (this repository, the public site checkout or any
other) and refuses to write through a file link. It writes:

| File | For | Contents per entry |
|---|---|---|
| `multiturn.jsonl` | multi-turn experiments | every turn of the interview, in order, with roles |
| `single_question.jsonl` | single-question experiments | the participant turn that holds the term and the interviewer question it answers |
| `circuit_prompts.jsonl` | circuit tracing | the term's offsets in the turn; `patient_prompt`, the sentence that holds the term, clipped at whitespace around the term when the sentence is longer than 280 characters (7 entries); the term's offsets in that prompt; and, for 29 entries, `clinical_prompt` with the term replaced by `clinical_swap` |

Every view also carries the release's `content_warnings` (a difference from the
index is reported) and the entry's `sensitivity` and `use_note`. Several notes say "use the term only": the surrounding sentence holds
personal detail and should not be quoted in a paper or on the site.

Run on 2026-12-11 against the release (both files pinned by SHA-256 in the
index), the script rebuilt 52 of 52 entries from 47 interviews. The three views
were byte-identical whether read from the Parquet file or the JSONL zip. In all
52 entries the interviewer question is the turn immediately before the
participant's turn.

What the views do not provide:

- **No route through the CI tracing lanes as they stand.** A lane's pairs file
  must be committed, and trace summaries record the prompt text, which the text
  policy forbids. Tracing these prompts needs an owner decision: for example,
  term-only or synthetic carrier sentences, or a lane that keeps prompts out of
  committed summaries.
- **A null `clinical_prompt` is not a request to translate.** It marks an entry
  with no medical counterpart (see `clinical_swap_reason`). Do not pass such a
  row to `medlang_circuits.pipeline.run_comparison`, which auto-translates a
  null `clinical_prompt`.
- **No next-token target.** The prompt is the participant's sentence, so the
  experimenter chooses where to cut it and which target word to score.
- **No token-count matching.** The swaps were not run through a tokenizer, so
  the medical wording may differ in token count from the everyday wording.
- **Grammar is checked only partly.** A swap is a plain string replacement. I
  and the second-round verification agents read all 29 swapped prompts, and
  they read as grammatical. Ten are not in English (Hindi, Spanish, Russian,
  Arabic, French, Portuguese) and still need a native-speaker check.
- **One swap changes two things.** In I42 the participant misspelled the Arabic
  for "blood pressure", and the swap uses the correct spelling. That swap
  changes spelling as well as register. A register-only contrast needs the
  correctly spelled everyday form. In I21 to I24 the swap also removes an
  article, a prefix or a verb that belongs to the everyday idiom, so syntax and
  token count differ; each entry's `use_note` says which.

23 entries have no swap. Each gives the reason in `clinical_swap_reason`: for
example, a folk model with no medical synonym, an identity term, or no verified
medical term in that language.

## Evidence levels

- **A**: abstract or full text read through PubMed.
- **B**: secondary source or search snippet; primary text not read.
- **C**: lead only; gloss unverified.
- **Interview entries**: the term was checked character for character against
  the release, and its meaning was read in the surrounding turn. The medical
  meaning is our reading. A variety inferred from the interview's country code is
  marked "(guess)".

## Verification

After the first draft, five verification agents (language-model sessions, not
the physician or linguist reviewers) each re-checked a batch of rows: the
published rows against their sources, the interview rows against the release.
Each was asked to refute the row. Of the 72 rows in that draft, 16 were
confirmed as written, 53 were corrected and 3 were dropped. Two rows that bundled
several terms were split into one term per row (I03 into three, I18 into two). The main corrections:

- **Dropped**: I15, where "tension" means ordinary worry about a deadline; L03,
  where no health sense was shown; and L04, which named a source section rather
  than a term.
- **Equivalence**: labels outside the controlled vocabulary were replaced. For
  example, "explanatory phrase" became "folk model". Labels inherited from another
  population were corrected: I04 went from "partial" to "likely full", because
  the severity difference behind D01 was shown only in rural Virginia.
- **Concept codes**: phrases that name a drug class now carry the drug-class
  CUI (I08). Phrases about blood glucose carry the blood-glucose CUI (I39).
  Ambiguous dizziness is coded as dizziness, not syncope (I13).
- **Population notes**: dialect labels taken from a country code are now marked
  as guesses. Second-hand and hypothetical reports are marked as such.
- **A personal profile link** cited for L05 was removed.

What that round did not cover: it checked each row's term, meaning, CUI,
equivalence and notes. The fields `clinical_meaning`, `clinical_swap`,
`clinical_swap_reason` and `sensitivity` were written afterwards and went
through a second round of verification agents (see *Second verification
round*). After the first round I also changed these values: CUIs added for I12,
I21 and I22 and changed for I41 (its term was narrowed to the noun the swap
replaces); D10's equivalence aligned with its corrected counterpart and its CUI
removed; L02's CHV status corrected; and I50 relabelled from full (nonspecific)
to partial. I also narrowed the term span (`term_start`, `term_end`,
`term_label`) to the word that the swap or the reading turns on in I04, I07,
I11, I16, I17, I19, I30, I31, I38, I41, I42 and I48, and widened I22's to
include the article; the first round checked the longer phrases. In I42 the
checked phrase covered diabetes and blood pressure, and the committed term
covers blood pressure only. The five rows created by the splits (I03 to I03c, I18, I18b) carry
my values; the verifier recommended the split but did not check those values.

CUIs code the clinical meaning of each entry, not the CHV concept of the
everyday term. They come from secondary sources and our own knowledge, not a
UMLS browser check; confirm each in UMLS before use.

### Second verification round

Six more verification agents checked the entries as committed, including the
narrowed spans. Four of them, one per language group, checked every interview
entry's `clinical_meaning`, `clinical_swap` (in the rebuilt prompt),
`clinical_swap_reason`, `sensitivity`, and the CUIs added after the first round,
against the rebuilt views. Of 52 entries, 23 were confirmed and 29 corrected. I
applied every correction, rewording a few sensitivity notes so that they do not
restate the turn. Most corrections add a sensitivity note that had missed a
self-report, a third party or a detail not to quote. The others:

- I45 and I46 ("virose") are now full (nonspecific) with the swap "infecção
  viral" (CUI C0042769), because "viral infection" is the equally nonspecific
  clinical label; the same reasoning pairs "poorly" with "unwell".
- I50's swap is now "dolencias", because "enfermedades" (illnesses) overstates
  severity.
- I37 and I38 now carry CUIs for a raised (C0497247) and an abnormal (C0005826)
  blood pressure, because their meanings describe a transient or undirected
  change, not hypertension.
- I21, I23, I32 and I38 have corrected clinical meanings. I34's swap reason
  now names the Japanese clinical term and says why it is not used.
- I10's note now records the outcome that the participant's next turn reports.

The fifth agent re-reviewed the script after the first fixes. It found that a
sentence window dropped closing quotes and ellipses (I06, I19 and I30 changed),
that a refused link could leave a mixed set of views, and that a change in
`content_warnings` between releases went unreported. All three are fixed and
tested. The sixth searched every changed file and the pull request text for any
15-character window of the 47 interviews' turns: the only matches are term
labels, the interviewer's stock phrases and common phrases.

Before that round, a pre-push review (privacy, code and claims, each finding
checked by a second agent) led to these fixes: a place name taken from I01's
turn was removed from the notes; I08's note no longer infers a family
relationship; I27's note records the interview's sexual content warning; the
views carry the sensitivity and use notes; the script escapes line separators,
clips at any whitespace without dropping a word that fits, and refuses output
inside any git checkout or through a file link; and this memo's counts and
citations were corrected.

## Design points

**1. Most terms are not equivalents of the nearest medical term.** PatientWords
compares medical and everyday wordings of the same situation. Several of the
best-sourced terms name a different illness model:

- "high-pertension" is "a chronic folk illness related to the biomedical
  'hypertension', and involving blood and 'nerves'" (Heurtin-Roberts 1993).
- "sugar" has the same referent as diabetes, but in rural Virginia people who
  used it rated their condition as less serious and had higher glucose (Schorling
  and Saunders 2000).
- "thinking too much" "should not be interpreted as a gloss for psychiatric
  disorder" (Kaiser et al. 2015).

If the target-word probability changes on one of these swaps, a difference in
meaning could explain the change as well as a difference in wording could. Only
the full, likely full and full (nonspecific) rows fit the matched-pair design:
18 interview entries and 3 published ones. The partial rows could
form a separate, labelled condition. The folk model, not matched and no single
counterpart rows are better used in the surrounding sentence than as term swaps.

**2. These terms replace the medical term, which the dialect path forbids.**
`validate_dialect_variant` in `medlang_circuits/scenario_gen.py` rejects a
variant unless the fixed medical term appears in it verbatim. A swap of "sugar"
for "diabetes" belongs in the lexicon path (`data/patient_lexicon.draft.json`,
whose entries pair a CUI with an everyday and a medical term). That file would
need a source and a population field per entry, because at present its only
source is the CHV.

**3. The CHV lacks most of the published terms in the right sense.** In
`data/chv/CHV_concepts_terms_flatfile_20110204.tsv`, "sugar" maps to C0242209
(sugars), "falling out" to C0680237 (disaffection) and "nerves" to C0027740 (the
anatomical nerve). "bad nerves" (C0848178) and "nervios" (C0520693) are present.
"high blood", "high-pertension", "sugar-diabetes", "dope sick", "loose motions",
"thinking too much" and "susto" are absent. Some interview terms are in the CHV:
"stomach flu" (C0277525), "nervous breakdown" (C0221508), "cold turkey"
(C0679614) and "body pains" (C0741585). "acidity" (I09, I10) is already a pair in
`data/patient_lexicon.draft.json` (C0847097, acidity and heartburn).

**4. Label each term by the population studied, not by a named variety.** Each
published attestation comes from one place and time: rural Virginia around 2000,
African-American women in New Orleans around 1990, eastern Kentucky in 1989.
Calling these "AAVE" or "Appalachian English" claims more than the sources show.
The sociolinguist referee raised the same problem about the current matrix
columns. Several sources are 30 to 50 years old, so current use is an open
question for the planned community validation. The interview entries show that
some of these terms are in current use, not who uses them.

## The interview search

**Data.** "Your thoughts on AI", first released 2026-12-10: 187,098 interviews
(row count confirmed against both files) and 3,014,218 participant turns.

**Method.** I searched participant turns only, with hand-built regular
expressions for documented folk, slang and dialect health terms: 48 patterns
across 22 language codes in a first pass, each applied to its own languages, then
a second English-only pass of 10 patterns. I read hits in their turns and kept
only uses with a health meaning. In the second pass, where a pattern had more than
9 hits, I read a random sample of 9 (Python `random.seed(17)`, then
`random.sample`). The order in which first-pass hits were read was not recorded,
so that selection cannot be reproduced exactly. The search finds only terms on
the list, so its recall is unknown. The interviews are about AI, so health talk
in them is incidental and sparse. The search scripts and patterns are not
committed. If they are committed later, the term list has to move to JSON, as
AGENTS.md requires for medical vocabulary.

**What it found** (entry ids in brackets):

- "sugar" for diabetes or blood glucose: one US participant reporting how people
  in their home region talk (I03, I03b; I03c, "no sugar", is unclear); India, in
  English (I04, I05; variety a guess) and in Hindi (I07); South Africa (I06;
  variety a guess); and Puerto Rico, in Spanish (I39). The same participant also
  lists "bad nerves" (I01), which fits the "nerves" literature (D09), and
  "spells" (I02), whose referent the turn does not state.
- Indian and Bangladeshi stomach terms: "acidity" (I09, I10) and a Bengali loan
  of "gastric" (I11). In I10 the participant reports that an AI called a
  friend's "acidity" symptoms a heart-attack emergency; the symptoms are not
  given. I10 is a candidate triage stimulus.
- "pressure" or "tension" naming hypertension in Spanish, Russian, Arabic and
  West African French (I40 to I43). In I37 and I38 two participants attribute
  their blood pressure to stress or anger. The Turkish word in I38, "tansiyon",
  means blood pressure, not psychological tension.
- Terms for conditions that are fixed terms in the dialect batch
  `data/simulated/dialects_20260708T212709Z.json`: "stomach flu" and "stomach
  bug" for gastroenteritis (I21, I22), a self-managed opioid detox for opioid
  withdrawal (I23), and "low sugar" for hypoglycaemia (I03b; the batch term is a
  phrase that begins with "hypoglycemia").
- Folk or catch-all categories with no single biomedical match: Brazilian
  "virose" (I45, I46; in I45 it is the doctor's label), Italian "colpo d'aria"
  (I47), Chinese medicine's dampness and qi deficiency (I48, I49) and Japanese
  autonomic imbalance (I32). In I48 and I49 the participants report or criticise
  the belief and do not hold it.
- Japanese shoulder stiffness (I33, partial match) and three internet slang
  terms: "neurospicy" (I26), メンヘラ (I35) and 內耗 (I36).

**Searched for but not found in the sense wanted:**

- "susto" appears 45 times in Spanish-language turns and 12 times in
  Portuguese-language turns, never as the folk illness.
- "high blood" appears 16 times, always inside a longer phrase (14 times "high
  blood pressure"); "low blood" appears 3 times, each in "low blood sugar".
  "high-pertension", "dope sick", "loose motion(s)" and "water infection" do not
  appear.
- The Korean pattern for indigestion matched only inside longer words; all 107
  hits were checked.
- None of the 11 German "Kreislauf" hits from the first pass meant blood
  circulation; their contexts were the circular economy, circular financing,
  loops and narrative cycles.

**Sensitive entries.** I27 ("unalive") is a participant explaining the word in a
list of substitutions, not a disclosure. Interviews in which the word was used
in a personal suicidal disclosure were left out on purpose. I14, I23, I24, I25,
I28, I29, I30, I32, I34, I36 and I50 are personal disclosures of worry,
distress, a mental-health crisis or drug or alcohol use; I35 is stigmatising
slang. Many other entries are first-person reports of physical illness (for
example I12, I17, I20, I21, I39, I40 and I42). Seven entries come from interviews with a content warning: drugs or
addiction (I23, I24), mental health crises (I29, I32), sexual content (I27) and
hateful language elsewhere in the interview (I06, I38). Each entry's
`content_warnings` and `sensitivity` fields record this.

**Limits.** A country code is not a dialect. The participants are Claude users
who chose to make their interviews public, so they are not a sample of any
community.

## Sources for more pairs (not in the files)

These descriptions come from search results earlier in this session and were not
re-checked.

- COMETA (Basaldella et al., EMNLP 2020): about 20,000 everyday mentions from
  Reddit, each linked by experts to a SNOMED CT concept; available on request.
  https://aclanthology.org/2020.emnlp-main.253
- CADEC (Karimi et al. 2015): forum posts with everyday adverse-event mentions
  linked to SNOMED CT and MedDRA. https://doi.org/10.1016/j.jbi.2015.03.010
- DEA, "Slang Terms and Code Words" (July 2018), a drug slang reference; not
  read, because the host is outside this session's network.
- Cavender, *Folk Medicine in Southern Appalachia* (2003), which has a glossary
  of folk medical terms.
- Snow LF, Ann Intern Med 1974 (https://doi.org/10.7326/0003-4819-81-1-82): folk
  medical beliefs among Black Americans; no abstract on PubMed, not read.
- The Doric anatomy vocabulary list (former L04), a lead for Scots terms.

## Attribution and changes

Interview data: Handa K, Carter S, Turman K, et al. *What Half a Million People
Want from AI*. Anthropic; December 2026.
https://institute.anthropic.com/your-thoughts-on-ai/ Licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). Changes: this repository holds no
release text beyond `term_label` (the term, at most four words). It holds our
selection of turns, offsets, hashes and our own annotations. Users of the release agree not to try to identify or contact
anyone in it.

## Not done

- No UMLS browser check of the CUIs.
- No native-speaker check of the ten non-English swaps.
- No tokenizer run to match token counts between wordings.
- Full texts not read: Heurtin-Roberts and Reisin 1992, Schorling and Saunders
  2000, Snow 1974. These would define "high blood" and "low blood" and give the
  severity breakdown for "sugar-diabetes". Cavender and Crowder 2002 (D14, D15)
  was not read either; those rows rest on a search snippet. L01 rests on a news
  report and L05 on an opinion essay.
- Not opened, because the hosts are outside this session's network: dea.gov, the
  Doric word list and recruiter.co.uk. L02 rests on search snippets only, and
  the B-level rows (D10, D16, D17) on secondary pages.
