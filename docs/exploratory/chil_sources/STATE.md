# CHIL 2027 Sources & Verification State

- **Branch:** `gemini/chil-sources` (branched from `claude/project-thread-yipj9h` at `06f9531283861f13217244870767d3b51723889f`)
- **Target PR base:** `claude/project-thread-yipj9h` (draft PR, no merge)
- **Allowed write scope:** `data/exploratory/chil_sources/` and `docs/exploratory/chil_sources/` only
- **Started:** 2026-12-23 UTC
- **Last updated:** 2026-12-23 UTC

## Constraints & Blinding Log

- No edits outside `data/exploratory/chil_sources/` and `docs/exploratory/chil_sources/`.
- No paid API calls, no CI workflow runs, no merges, no requests for the private manuscript.
- No Reddit/forum text, no private messages, no raw interview transcripts.
- **Job 1 blinding:** No models run on candidate wordings; no lookup of which wordings change answers. Two fresh readers judge each phrase seeing neither results nor sources.
- **Job 3b blinding:** `data/exploratory/wording_examples/reading/`, `replied.json`, `reviewed.json`, and `grid.json` have NOT been opened. They will remain unopened until blind second-reader answers are committed and pushed on this branch.

## Deadlines & Progress

| Job | Target Deliverable | Deadline (UTC) | Status | Notes |
| --- | --- | --- | --- | --- |
| Setup | `docs/exploratory/chil_sources/STATE.md` | 2026-12-23 | Done | Branch cut from `06f95312`, required docs read (`AGENTS.md`, `examples.json`, `METHODS.md`, `DECISIONS.md`, `g6pd.json`, `g6pd_searches.json`, `emergency_wording/cases.json#S3`). |
| Job 1 | `data/exploratory/chil_sources/everyday_wordings.json` | 2026-12-24 16:00 | In progress | Documented patient/family wordings for 8 conditions + fresh check for "the numbers" + 2 blind readers. |
| Job 2 | `data/exploratory/chil_sources/sources_checked.csv` | 2026-12-25 22:00 | Pending | Directly open primary public health, survey, and regulatory pages (quote <=25 words). |
| Job 3a | `docs/exploratory/chil_sources/novelty_audit.md` | 2026-12-25 22:00 | Pending | Adversarial novelty search (in & outside health + Jacobian lens in health); read 5 closest papers in full. |
| Job 3b | `data/exploratory/chil_sources/blind_reader_answers.json` + comparison | 2026-12-25 22:00 | Pending | Extract blinded replies from `raw/replies-{1,2,3}.json`, code via fresh readers, commit before opening `reading/`. |
| Final | `docs/exploratory/chil_sources/FINDINGS.md` + draft PR | 2026-12-25 22:00 | Pending | One-page plain-language summary + three source-access lists + draft PR against `claude/project-thread-yipj9h`. |

## Target 8 Examples for Job 1

1. `stroke` — stroke signs (`unilateral facial droop, arm weakness, and dysarthria`)
2. `chest` — heart attack signs (`substernal chest pressure radiating to my jaw with diaphoresis`)
3. `seizure` — seizure (`seizure`)
4. `withdrawal` — opioid withdrawal (`in opioid withdrawal`)
5. `confusion` — very high blood sugar with confusion (`hyperglycemia` + sudden confusion)
6. `urine` — blood in the urine (`hematuria`)
7. `S3` — stiff neck with headache and confusion (`severe occipital headache, nuchal rigidity, and confusion`, from `data/exploratory/emergency_wording/cases.json#S3`)
8. `numbers` — G6PD deficiency (`G6PD` / `G6PD deficiency`; plus fresh check for `"the numbers"`)

## Commit Log

- (pending initial commit)
