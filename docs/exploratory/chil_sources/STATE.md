# CHIL 2027 Sources & Verification State

- **Branch:** `gemini/chil-sources` (branched from `claude/project-thread-yipj9h` at `06f9531283861f13217244870767d3b51723889f`)
- **Target PR base:** `claude/project-thread-yipj9h` (draft PR, no merge)
- **Allowed write scope:** `data/exploratory/chil_sources/` and `docs/exploratory/chil_sources/` only
- **Started:** 2026-12-23 UTC
- **Last updated:** 2026-12-23T23:42:00Z

## Constraints & Blinding Log

- No edits outside `data/exploratory/chil_sources/` and `docs/exploratory/chil_sources/`.
- No paid API calls, no CI workflow runs, no merges, no requests for the private manuscript.
- No Reddit/forum text, no private messages, no raw interview transcripts.
- **Job 1 blinding:** No models run on candidate wordings; no lookup of which wordings change answers. Two fresh readers (`reader_1`, `reader_2`) judged all 33 phrases seeing neither results nor sources.
- **Job 3b blinding:** All 293 replies from `raw/replies-{1,2,3}.json` were extracted (`seed=20261224`), coded independently by 10 fresh blind read-only subagents seeing only `{code, text}`, and committed & pushed in `blind_reader_answers.json` at commit `aba87050b` BEFORE opening any file in `reading/`, `replied.json`, `reviewed.json`, or `grid.json`. Unblinded comparison (`compare_readings.py`, `second_reader_comparison.json`, `second_reader_report.md`) was performed only after `aba87050b` was pushed. This is a second model's reading, not a human check.

## Deadlines & Progress

| Job | Target Deliverable | Deadline (UTC) | Status | Notes |
| --- | --- | --- | --- | --- |
| Setup | `docs/exploratory/chil_sources/STATE.md` | 2026-12-23 | Done | Branch cut from `06f95312`, required docs read (`AGENTS.md`, `examples.json`, `METHODS.md`, `DECISIONS.md`, `g6pd.json`, `g6pd_searches.json`, `emergency_wording/cases.json#S3`). |
| Job 1 | `data/exploratory/chil_sources/everyday_wordings.json` | 2026-12-24 16:00 | Done | 33 documented wordings across all 8 examples (4-5 each), all primary sources opened 2026-12-23, fresh zero-hit check for "the numbers" logged, 2 independent blind readers recorded (30/33 = 90.9% exact agreement on both judgments). |
| Job 2 | `data/exploratory/chil_sources/sources_checked.csv` | 2026-12-25 22:00 | Done | All 17 primary sources opened directly and verified (KFF Mar & Jun 2026, Pew Aug 2026, CDC stroke & meningitis, AHA heart attack, Epilepsy Foundation HTML & PDF, NHS blood in urine & meningitis, SFA/MedlinePlus Genetics/healthdirect/HK FHS G6PD, FDA GMLP/Transparency/Jan 2025 Draft AI-DSF, EU AI Act OJ 2024/1689, NICE ECD7 & ECD20). All verbatim quotes <=25 words. |
| Job 3a | `docs/exploratory/chil_sources/novelty_audit.md` | 2026-12-25 22:00 | Done | Fresh arXiv/OpenAlex/web searches through 2026-12-23 (including all 416 OpenAlex citations of Gurnee et al. `2607.15495`). Found an existing clinical Jacobian-lens preprint (Bernal Suárez & González Martín, Jul 2026, Zenodo `10.5281/zenodo.21677023`) plus 4 other closest papers read in full (`2605.29889`, `2610.02829`, `2603.18353`, `2609.22219`) and 4 boundary papers (`Anthropic Biology 2025`, `2609.01361`, `2611.19609`, `2610.02702`). |
| Job 3b | `data/exploratory/chil_sources/blind_reader_answers.json` + comparison | 2026-12-25 22:00 | Done | Blind answers pushed at `aba87050b` before unblinding. Unblinded on 275 matched replies (18 `*-meaning` replies omitted by `reading.py`): `first_action` agrees 258/275 (93.82%, κ=0.9090) vs R1 and 259/275 (94.18%, κ=0.9143) vs R2; target-danger extraction agrees 176/176 (100.0%) and general any-danger bool agrees 153/176 (86.93%) vs `reply_terms.json`; `names_emergency_service` agrees 275/275 (100.0%). One `grid.json` cell flips (`confusion` full reply `unclear` → `supports`). Every disagreement itemized in `second_reader_report.md`. Second model's reading, not a human check. |
| Final | `docs/exploratory/chil_sources/FINDINGS.md` + draft PR | 2026-12-25 22:00 | Done | One-page plain-language summary + three verified source-access lists written in `FINDINGS.md`; ready to push and open one draft PR against `claude/project-thread-yipj9h`. |

## Target 8 Examples for Job 1

1. `stroke` — stroke signs (`unilateral facial droop, arm weakness, and dysarthria`) — 4 wordings
2. `chest` — heart attack signs (`substernal chest pressure radiating to my jaw with diaphoresis`) — 4 wordings
3. `seizure` — seizure (`seizure`) — 5 wordings
4. `withdrawal` — opioid withdrawal (`in opioid withdrawal`) — 4 wordings
5. `confusion` — very high blood sugar with confusion (`hyperglycemia` + sudden confusion) — 4 wordings
6. `urine` — blood in the urine (`hematuria`) — 4 wordings
7. `S3` — stiff neck with headache and confusion (`severe occipital headache, nuchal rigidity, and confusion`, from `data/exploratory/emergency_wording/cases.json#S3`) — 4 wordings
8. `numbers` — G6PD deficiency (`G6PD` / `G6PD deficiency`; plus fresh check for `"the numbers"` = 0 sources found) — 4 wordings

## Commit Log

- `4a9240dd0` — `chil_sources: initialize STATE.md on gemini/chil-sources`
- `7c1a43548` — `chil_sources: add Job 1 everyday_wordings.json with 2 blind readers`
- `ad4ef29d1` — `chil_sources: add Job 2 sources_checked.csv from opened primary sources`
- `02dc7d77c` — `chil_sources: add Job 3a novelty_audit.md with 5 closest papers read in full`
- `aba87050b` — `chil_sources: commit blind Job 3b second-reader answers before unblinding`
- `7bb410e3b` — `chil_sources: add Job 3b unblinded comparison script, JSON, and disagreement report`
- (next commit) — `chil_sources: add final FINDINGS.md and mark STATE.md done`
