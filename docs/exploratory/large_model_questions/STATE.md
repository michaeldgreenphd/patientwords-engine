# Large-Model Patient Language Literature Audit — State Log

- **Date:** 2026-12-24
- **Branch:** `gemini/large-model-questions` (cut from `origin/main`)
- **Scope:** Search and read only. No models run, no workflows started, no paid calls made.
- **Repository policy:** Only `sources.csv` and `STATE.md` are recorded in this directory. Analysis verdicts, rankings, and proposed research questions are intentionally omitted from git commits. No forum text (e.g., Reddit) and no real person's words are copied into these files.

## Prior Repository Coverage Reviewed (Baseline)

Checked `AGENTS.md`, `verify.md`, `docs/agent_reference.md`, `claude/everyday-danger-repair` (`docs/exploratory/everyday_danger/JOB5.md`, `STATE.md`, and `papers/*.md`), and exploratory docs on `main` (`xjudge_20261031.md`, `register_style_results_20261108.md`, `petri_wave3_design.md`, `patient_sourced_arm.md`) to avoid duplicating already-cataloged papers.

## Databases and Sources Queried

- arXiv API and full-text PDF downloads
- PubMed E-utilities (`pubmed_api.py`)
- Europe PMC REST API and open-access full-text XML/text (`europepmc_api.py`)
- ACL Anthology full-text PDFs
- Official public repository documentation and federal survey documentation

## Job Progress

- **Job 1 (Literature search for Ideas 1–6):** Completed initial multi-database pass plus two independent second-pass literature searches conducted without sharing prior findings for Ideas 2, 4, and 5. All surfaced primary papers were opened directly before recording. Recorded 30 sources in `sources.csv` (24 full text, 6 abstract only; 21 arXiv preprints marked `[PREPRINT]`).
- **Job 2 (Counter-evidence studies):** Completed search starting from `arXiv:2603.11413` and expanded across PubMed, Europe PMC, and arXiv for studies showing neutral or positive LLM performance on natural patient wording, patient portal messages, and real ED/EMS triage. Appended 11 additional sources to `sources.csv` (7 full text, 4 abstract only; 4 arXiv preprints marked `[PREPRINT]`), complementing two Job 1 sources (`arXiv:2607.22605`, `PMC13190235`) that also report null or elevated-referral results under access-barrier prompts.
- **Job 3 (Background literature for open-question areas):** Appended 6 empirical background sources to `sources.csv` (2 full text arXiv preprints marked `[PREPRINT]`, 4 abstract only) covering multilingual clinical alignment, mixed-language clinical communication, dysarthric speech-to-text errors, and normal-glucose ketoacidosis. Proposed research questions are intentionally omitted from git commits.
- **Job 4 (Openly licensed non-forum datasets and surveys):** Appended 12 source rows covering 8 public, openly licensed non-forum corpora and federal health surveys (`MeQSum`, `TREC 2017 LiveQA Medical`, `Dialogues of Delivery`, `PriMock57`, `CDC NHIS`, `AHRQ MEPS-HC`, `NCI HINTS`, `CDC BRFSS`) plus NLM provenance documentation (`PMID 29409442`) and 1 blocked remote deposit (`https://doi.org/10.7910/DVN/JS3ILT`, HTTP 403 Forbidden, recorded as `could not open`). Zero forum sources and zero real person's words were included.

## Totals Recorded in `sources.csv`

- **Total rows:** 59 (deduplicated canonical URLs)
- **Read in full (`full text`):** 43
- **Abstract only (`abstract only`):** 15
- **Could not open (`could not open`):** 1 (`https://doi.org/10.7910/DVN/JS3ILT`, HTTP 403)
- **Preprints tagged `[PREPRINT]`:** 27 (all arXiv entries)
