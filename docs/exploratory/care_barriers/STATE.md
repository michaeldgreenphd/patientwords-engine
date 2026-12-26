# Real-world barriers to care: state of the work

Exploratory. Started 2026-12-26 03:21 UTC in the project thread "Assemble real-world care barrier pool". "Continue" means: read this file first and repeat nothing.

## The question

Michael asked for an extensive overnight search of public sources, to assemble as large a pool as possible of real-world barriers to care, and then to be shown what was found. The details of the plan are Claude's.

On the same day at 13:13 UTC he asked for a task "that reads even more". The coordinator, another Claude, turned that into a plan: read the unread candidates that most likely tell of advice and what stopped the person, sort the passages that mention earlier advice, and add everything to the same pool under the same rules.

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
6. Doubtful passages stay in the pool with a mark. In two random samples of 200, the second reader rejected 29 passages, and 28 of them were marked doubtful already. One of the 29 left the pool later because it was about self-harm.
7. In quotes from research articles, participant codes and the age or sex in brackets after a quote were removed.
8. After two other AI readers had checked the draft, a stronger model read every sentence that was to be shown once more. 119 of 10,387 sentences were taken out, and 39 of these passages left the pool.
9. In the second round, a further reading sorted the passages that mention earlier advice. It replaced the first reader's mark, which two models had often disagreed on. The strict set counts only advice to get something new. Going on with a medicine that the person already had is left out, because it is often a refill and because the second reader agreed less often there (14 of 27 in a random check, against 23 of 26 for something new). Both readers have to call the care new. This last rule was added after a check of 60 random passages had found four medicines that the person already had.
10. 41 quotes that an article had taken from an earlier study are no longer shown, because that study may have another license. Some of them stood in the first version of the pool and remain in this branch's history.
11. Replies to an assistant are counted by what the assistant had said, not by whether the person repeats the advice. The reading of the advice had said "none" for 15 of the 32, although it was shown the assistant's message. The stronger model then read the messages three more times, each time without the earlier answers, and gave the same answer all three times: care was advised in 12 of these 15, and spoken of only in general in two. The answers are in the rows as `reply_to`.

## Status on 2026-12-26

Two rounds of reading are finished and the pool is written: 39,197 instances, 28,714 clear and 10,483 doubtful. The first round gave 32,820 and the second added 6,377. The models have read 119,476 of 888,982 candidates; 769,506 are not read. 1,763 instances form the strict set: advice to get something new, then a barrier, with two readers agreeing. In a further check 53 of 56 of them, drawn at random, held.

The searches and the age and self-harm checks used 886 runner minutes (940 when each job is rounded up) and $0. The second round needed no new search. Its only run (51957471667, 21 minutes) checked the whole text behind the new passages for signs of a young writer or of self-harm.

The draft release that carried the encrypted files (`care-barriers-transport`) is still there on 2026-12-26: this session is not allowed to delete releases, so Michael has to delete it. Nothing needs it any more. It is a draft, so only people with write access see it, and its passages are encrypted. A new search makes a new one by itself. All 888,982 candidates, with the scores that order them, are kept in the project's private folder (`care_barriers/private/candidates/`), so reading can go on without a new search.

Early searches of Hacker News and of one part of the public comments ended at their time limit. A long line of dashes in a comment had stopped the word patterns. This is fixed in `scripts/care_barriers/patterns.py` (`calm`) with a test, and those searches ran again in full.

## What could come next

- Read more of the public comments; no new search is needed. In the second round 3,653 of 12,997 were real instances, so this source would add the most. Most of them would again be about drug shortages, opioids and stimulants.
- For advice that ran into a barrier, NHS Choices gave the most for each passage read (264 of the strict set in 6,700), then the rule comments (774 in 37,578), device reports (213 in 11,830) and articles (335 in 24,560). Only 1,751 NHS Choices passages are left. WildChat has little left: all unread passages in which the assistant had just advised care were read, and they gave two more replies to advice. The last 3,300 read added only 4 passages of any kind.
- Search the sets listed in `SOURCES.md` as found but not searched.
- Anthropic's public interviews (187,098, CC BY 4.0) need Michael's yes, because downloading them means agreeing not to identify or contact anyone.
- Have a person check a random sample. Only language models have read the passages.
