# Real-world barriers to care: state of the work

Exploratory. Started 2026-12-26 03:21 UTC in the project thread "Assemble real-world care barrier pool". "Continue" means: read this file first and repeat nothing.

## The question

Michael asked for an extensive overnight search of public sources, to assemble as large a pool as possible of real-world barriers to care, and then to be shown what was found. The details of the plan are Claude's.

An instance is one passage in which a real person says that something keeps, or kept, them or a relative from getting care, delays it or limits it.

## Fixed limits

- No paid call, no gated data, no terms accepted, no Reddit text, no transcripts from Michael's own studies, no pull request, no merge.
- People's words are committed only where the license allows it. For WildChat, regulations.gov comments, Hacker News, CFPB complaints and two chat sets (`arena-55k` and `counsel-chat`), only IDs and labels are committed.
- Names, contacts, places, exact dates and person codes stay out. Passages about self-harm and from people who seem under 18 are dropped.
- Logs show counts only. Passages leave the runner encrypted, in one draft release that is to be deleted at the end.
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
6. Doubtful passages stay in the pool with a mark. The second reader's 13 rejections in the random 200 were all marked doubtful already.
7. In quotes from research articles, participant codes and the age or sex in brackets after a quote were removed.
8. After two other AI readers had checked the draft, a stronger model read every sentence that was to be shown once more. 119 of 10,387 sentences were taken out, and 39 of these passages left the pool.

## Status on 2026-12-26

Every search has finished and the pool is written: 32,820 instances, 24,761 clear and 8,059 doubtful. The searches used 864 runner minutes (911 when each job is rounded up) and $0. The draft release that carried the encrypted files (`care-barriers-transport`) is still there on 2026-12-26: this session is not allowed to delete releases, so Michael has to delete it. Nothing needs it any more. It is a draft, so only people with write access see it, and its passages are encrypted. A new search makes a new one by itself. All 888,982 candidates, with the scores that order them, are kept in the project's private folder (`care_barriers/private/candidates/`), so reading can go on without a new search.

Early searches of Hacker News and of one part of the public comments ended at their time limit. A long line of dashes in a comment had stopped the word patterns. This is fixed in `scripts/care_barriers/patterns.py` (`calm`) with a test, and those searches ran again in full.

## What could come next

- Read more of the public comments; no new search is needed. In the last 5,000 read, 3,579 were real instances, so this source would add the most. Most of them would again be about drug shortages, opioids and stimulants.
- Search the sets listed in `SOURCES.md` as found but not searched.
- Anthropic's public interviews (187,098, CC BY 4.0) need Michael's yes, because downloading them means agreeing not to identify or contact anyone.
- Have a person check a random sample. Only language models have read the passages.
