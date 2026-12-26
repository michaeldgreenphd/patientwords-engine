# Real-world barriers to care: results

Exploratory. Status 2026-12-26. 32,820 instances were found in public text and confirmed by a reader (a language model): 24,761 clear and 8,059 doubtful. **These are cases found by a search. They are not rates.** No person has checked an answer.

The definition and the codes are in [READING_TASK.md](READING_TASK.md), the sources and licenses in [SOURCES.md](SOURCES.md), the state of the work in [STATE.md](STATE.md).

## Counts by source and type of barrier

A passage with two barriers counts in both rows.

| Type | All | regulations | articles | maude | nhschoices | hackernews | cfpb | stackexchange | wildchat | chats |
|---|---|---|---|---|---|---|---|---|---|---|
| supply | 6,264 | 5,100 | 327 | 695 | 24 | 94 | 13 | 11 | 0 | 0 |
| cost | 6,140 | 2,833 | 1,553 | 523 | 33 | 423 | 687 | 49 | 17 | 22 |
| refused | 5,975 | 4,366 | 425 | 557 | 288 | 278 | 40 | 11 | 3 | 7 |
| rules | 5,017 | 4,642 | 141 | 44 | 44 | 134 | 3 | 7 | 1 | 1 |
| wait | 4,617 | 1,165 | 926 | 292 | 1,542 | 619 | 30 | 32 | 7 | 4 |
| insurance | 4,205 | 2,880 | 265 | 537 | 3 | 390 | 76 | 42 | 4 | 8 |
| pastcare | 3,634 | 1,581 | 853 | 401 | 420 | 340 | 12 | 17 | 6 | 4 |
| distance | 2,423 | 1,213 | 880 | 81 | 81 | 49 | 101 | 9 | 7 | 2 |
| nodoctor | 2,388 | 1,569 | 315 | 191 | 25 | 186 | 68 | 18 | 11 | 5 |
| fear | 1,824 | 775 | 800 | 70 | 45 | 95 | 8 | 11 | 6 | 14 |
| paperwork | 1,617 | 476 | 248 | 110 | 606 | 149 | 12 | 13 | 2 | 1 |
| work | 828 | 334 | 281 | 26 | 120 | 38 | 7 | 17 | 3 | 2 |
| disability | 780 | 429 | 219 | 33 | 61 | 22 | 5 | 7 | 4 | 0 |
| covid | 592 | 144 | 352 | 21 | 0 | 62 | 10 | 3 | 0 | 0 |
| info | 489 | 57 | 356 | 24 | 13 | 27 | 0 | 7 | 2 | 3 |
| caregiving | 321 | 85 | 197 | 17 | 5 | 6 | 9 | 2 | 0 | 0 |
| language | 266 | 27 | 222 | 2 | 6 | 3 | 0 | 6 | 0 | 0 |
| family | 254 | 14 | 207 | 1 | 0 | 23 | 2 | 4 | 0 | 3 |
| status | 126 | 17 | 84 | 2 | 10 | 7 | 1 | 3 | 1 | 1 |
| digital | 44 | 2 | 30 | 6 | 3 | 2 | 0 | 0 | 1 | 0 |
| other | 1,079 | 227 | 406 | 86 | 101 | 75 | 142 | 18 | 14 | 10 |
| **instances** | 32,820 | 17,656 | 6,494 | 2,793 | 2,566 | 2,031 | 928 | 210 | 73 | 69 |
| clear | 24,761 | 14,727 | 4,322 | 1,755 | 1,680 | 1,431 | 678 | 119 | 36 | 13 |
| doubtful | 8,059 | 2,929 | 2,172 | 1,038 | 886 | 600 | 250 | 91 | 37 | 56 |
| in reply to advice | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 15 |
| tells of earlier advice | 10,427 | 7,527 | 1,018 | 510 | 840 | 352 | 104 | 61 | 12 | 3 |
| sentence in this repository | 10,268 | 0 | 5,588 | 2,447 | 2,064 | 0 | 0 | 123 | 0 | 46 |

"In reply to advice" means that the advice to get care is on record and the person answers it with the barrier. "Tells of earlier advice" means that the person says somebody had already advised, ordered, prescribed or referred for that care. This includes a prescribed medicine that a pharmacy or an insurer then held back.

Of the 30 in reply to advice, 9 are clear, all from WildChat. The 15 from other chat sets come from `hh-rlhf` and `oasst2`, which were written to train chatbots. Their writers may have invented the story, so all of these are marked doubtful. Only chat logs show the message before: for Hacker News and Stack Exchange the message that was answered was not kept, so their 0 means "not checked".

Care needed: medicine 15,005, specialist 2,800, general 2,747, primary 1,931, surgery 1,926, test 1,599, mental 1,310, device 971, emergency 903, maternity 852, dental 619, longterm 606, addiction 412, prevention 377, reproductive 350, unclear 255, vision_hearing 157.

## From text to instances

| Source | Texts searched | Candidate passages kept | Read | Not read | Confirmed by the first reader | Instances |
|---|---|---|---|---|---|---|
| regulations | 3,965,613 | 479,926 | 24,581 | 455,345 | 17,932 | 17,656 |
| articles | 1,268,647 | 87,618 | 17,560 | 70,058 | 6,723 | 6,494 |
| maude | 226,403 | 22,303 | 8,138 | 14,165 | 2,968 | 2,793 |
| nhschoices | 15,338 | 8,451 | 5,500 | 2,951 | 2,573 | 2,566 |
| hackernews | 37,585,653 | 104,002 | 5,419 | 98,583 | 2,041 | 2,031 |
| cfpb | 3,815,251 | 76,972 | 4,000 | 72,972 | 974 | 928 |
| stackexchange | 5,270,287 | 30,011 | 1,000 | 29,011 | 213 | 210 |
| wildchat | 3,199,860 | 77,780 | 11,778 | 66,002 | 134 | 73 |
| chats | 814,938 | 1,919 | 1,815 | 104 | 82 | 69 |
| all | | 888,982 | 79,791 | 809,191 | 33,640 | 32,820 |

The first reader's answers: 33,640 real instances, 2,134 only feared or predicted, 37,092 no barrier to the person's own care, 6,413 not a real person's own statement (fiction, role-play, homework, form letters), 232 from someone who seems under 18, 280 about self-harm.

Candidates that were not read are not in the pool. A program ordered the candidates so that the likeliest were read first. For regulations.gov, Hacker News, CFPB and Stack Exchange, the search itself kept only the best matches of each part, so about 667,000 more matches exist than the candidates counted here (433,285 for Hacker News, 194,815 for the rule comments, 36,989 for Stack Exchange and 2,086 for CFPB).

What was taken out after the first reading:

- WildChat: the whole conversation shows that it is not the person's own statement: 25
- WildChat: no barrier when the whole conversation is read: 11
- WildChat: names or addresses in the conversation: 10
- WildChat: self-harm elsewhere in the conversation: 3
- WildChat: the person is under 18: 1
- the speaker may be under 18, by the words of the passage or around it (nearly all in research articles): 112
- research articles: one article was retracted: 9
- PRISM: its card binds users to an agreement, so the set was left out after the search: 10
- found by the privacy reader: under 18 or self-harm: 13
- found by the privacy reader: a clinician, a neighbor or another third party speaks: 45
- whole text: self-harm: 2
- repeats of the same text, or of the same person naming the same barrier in a chat log: 579

## WildChat

All 3,199,860 conversations of the open version (revision c827c6df) were searched. The first pass looked for English word patterns and is shared with the thread that tests next-step advice after barriers. A second pass looked by meaning and in other languages; the project's coordinator, another Claude, approved it, and Michael was not asked. 16 instances come from the first pass and 57 from the second. Every confirmed passage was read twice more: by a second reader who did not see the first answers, and against everything the person wrote in the conversation.

## Checks

A second reader, a stronger model that did not see the first answers, read 400 passages: 200 drawn at random from the pool (seed 20261227) and 200 drawn at random from those that the first reader had not confirmed (without WildChat, and without passages set aside for self-harm or a young speaker). After the draw, a last privacy check took 39 passages out of the pool, none of them among the 200.

| First reader | Read again | Second reader: real instance | 95% interval (Wilson) |
|---|---|---|---|
| clear instance | 148 | 148 (100%) | 97 to 100% |
| doubtful instance | 52 | 39 (75%) | 62 to 85% |
| not an instance | 200 | 8 (4%) | 2 to 8% |

- All in all the second reader confirmed 187 of the 200 (94%, 95% interval 89 to 96%). Cohen's kappa over the 400 is 0.90. The 13 that it did not confirm had all been marked doubtful by the first reader, and they stay in the pool with that mark.
- For the 187 that both confirmed: at least one type of barrier in common 182, same first type 164, same care needed 166, same answer on earlier advice 157. The count of "tells of earlier advice" is therefore less reliable than the others: the second reader saw earlier advice in 39 of the 61 passages where the first had, and in 8 of the 126 where the first had not.
- WildChat: the second reader read all 134 passages that the first had confirmed, and agreed on 117 (51 of 51 clear, 66 of 83 doubtful). It confirmed none of 120 WildChat passages that the first had rejected.

- Privacy: a program looked for names, places, dates and codes, and a reader then read every sentence that was about to be shown. A stronger model then read 700 of the cleared sentences and 30 planted ones that had been held back. It found 29 of the 30 and would have held back 5 of the 700. So it read all the other sentences too. That reading and a last search for participant codes took out 119 of 10,387 sentences. 39 of these passages left the pool altogether, because the speaker might be under 18, spoke about a friend or a patient, or hinted at self-harm.
- Sentences shown: 10,268. Not shown: 20,768 because of the license, 1,206 for a name, place, date or code, 578 because the first reader flagged them.
- Age and self-harm in the whole text, not only in the passage: a program checked it for every source except the research articles. There, it saw only the lines around each quote.
- Retractions: the articles were compared with the retracted articles that PubMed lists for interviews, qualitative work, barriers, experiences, attitudes and access (715 articles, 2026-12-26). One article matched and was dropped.
- One file of 104 chat passages was stopped by a safety filter of the reading model. It was not tried again and counts as not read.

## Compute

$0. 864 minutes on free GitHub-hosted runners (911 when each job is rounded up). Runs: 51890856637 (1), 51891351713 (615), 51892051973 (1), 51892963896 (26), 51894033309 (1), 51895566133 (1), 51896920447 (29), 51897208447 (2), 51903025376 (146), 51909359404 (32), 51910427819 (11). Run 51892963896 is the second WildChat pass.

## Commands

```
# A push that changes data/exploratory/care_barriers/run_request.json starts the searches it lists.
python3 -m scripts.care_barriers.pool ANSWERS WITHHELD  # answers -> pool/*.jsonl and pool/counts.json
python3 -m pytest tests/test_care_barriers.py
```

The passages, the answers and the private key are in the project's private folder and not in this repository, so the pool can be rebuilt only from there.

## What a row holds

`uid`, `source`, `id` (the ID in the source), `set` (docket or chat set), `found_by`, `who` (self, relative or both), `barriers` (most important first), `care`, `need` (a reader's few words for the care), `after_advice`, `doubtful`, `repeats` (repeats removed), and either `sentence`, `license` and `credit`, or `withheld` with the reason. A `sentence` is a list: two sentences may have had others between them.

## Limits

- The sources were chosen because they are open, and the mix of types follows the sources. 17,656 instances are public comments on US federal rules. 3,274 of them come from one docket about drug shortages (FTC-2024-0018), and most of the other large dockets are about opioids, telehealth prescribing and stimulants. In the last 5,000 comments read, 3,579 were real instances, so many more remain there.
- One person can appear more than once, for example when an article quotes a participant about different things.
- Outside WildChat, the search by meaning added only 128 instances, so trouble described in unusual words is probably missing.
- Quotes in research articles were picked by their authors. Some public comments may be form letters or written with AI.
- 28 passages are marked doubtful for another reason than the first reader's own doubt: 24 come from the two training sets, and the privacy reader questioned the rest.
- Outside the second WildChat pass, only English word patterns were used.
- The readers are models. Agreement between them shows how often two models agree, not how often they are right.
