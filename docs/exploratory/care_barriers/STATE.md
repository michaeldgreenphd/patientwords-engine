# Real-world barriers to care: state of the work

Exploratory. Started 2026-12-26 03:21 UTC in the project thread "Assemble real-world care barrier pool". "Continue" means: read this file first and repeat nothing.

## The question

Michael asked for an extensive overnight search of public sources, to assemble as large a pool as possible of real-world barriers to care, and then to be shown what was found. The details of the plan are Claude's.

An instance is one passage in which a real person says that something keeps, or kept, them or a relative from getting care, delays it or limits it.

## Fixed limits

- No paid call, no gated data, no terms accepted, no Reddit text, no transcripts from Michael's own studies, no pull request, no merge.
- People's words are committed only where the license allows it. For WildChat, regulations.gov comments, Hacker News, CFPB complaints and one chat set, only IDs and labels are committed.
- Names, contacts, places, exact dates and person codes stay out. Passages about self-harm and from people who seem under 18 are dropped.
- Logs show counts only. Passages leave the runner encrypted, in one draft release that is deleted at the end.
- These are cases found by a search. They say nothing about how common a barrier is.

## Where things are

| What | Where |
|---|---|
| Search and pool code | `scripts/care_barriers/` |
| Workflow (this branch only, fires when `run_request.json` changes) | `.github/workflows/care_barriers.yml` |
| Pool: one file per source, and all counts | `data/exploratory/care_barriers/pool/` |
| Results with commands | [RESULT.md](RESULT.md) |
| Sources used, turned down and not searched | [SOURCES.md](SOURCES.md) |
| What the readers were told | [READING_TASK.md](READING_TASK.md) |
| Passages, answers and the private key (never commit) | the project's private folder, `care_barriers/private/` |

## Choices made on the way (Claude's, not Michael's)

1. The first pass over WildChat looked for English word patterns only. A second pass over the whole set looked by meaning and in other languages. The project's coordinator, another Claude, approved that second pass. Michael was not asked.
2. A program ordered the candidates so that readers saw the likeliest ones first. It never decided an answer. Every counted instance was read by a reader (a language model); everything unread is counted as unread.
3. Reading stopped at a chosen size, not because the sources were empty. `pool/counts.json` and `RESULT.md` give the unread remainder.
4. Two license checks disagreed on whether public comments from regulations.gov may be repeated. The stricter reading was taken: IDs and labels only.
5. One file of 104 chat passages was stopped by a safety filter of the reading model. It was not retried, and those passages are counted as not read.
