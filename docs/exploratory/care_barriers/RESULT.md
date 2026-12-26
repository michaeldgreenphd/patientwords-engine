# Real-world barriers to care: results

Exploratory. Status 2026-12-26. 39,197 instances were found in public text and confirmed by a reader (a language model): 28,714 clear and 10,483 doubtful. **These are cases found by a search. They are not rates.** No person has checked an answer.

"A relative" also covers a partner or a close friend whom the person speaks for. The definition and the codes are in [READING_TASK.md](READING_TASK.md), the sources and licenses in [SOURCES.md](SOURCES.md), the state of the work in [STATE.md](STATE.md).

## Counts by source and type of barrier

A passage with two barriers counts in both rows.

| Type | All | regulations | articles | maude | hackernews | nhschoices | cfpb | stackexchange | wildchat | chats |
|---|---|---|---|---|---|---|---|---|---|---|
| cost | 7,457 | 3,605 | 1,639 | 559 | 601 | 34 | 909 | 71 | 17 | 22 |
| supply | 7,165 | 5,806 | 348 | 787 | 136 | 25 | 46 | 17 | 0 | 0 |
| refused | 6,801 | 4,931 | 479 | 611 | 383 | 296 | 67 | 24 | 3 | 7 |
| rules | 5,953 | 5,454 | 164 | 51 | 215 | 47 | 6 | 14 | 1 | 1 |
| insurance | 5,269 | 3,672 | 284 | 569 | 564 | 3 | 105 | 60 | 4 | 8 |
| wait | 5,261 | 1,425 | 1,007 | 325 | 818 | 1,579 | 48 | 48 | 7 | 4 |
| pastcare | 4,298 | 1,815 | 981 | 468 | 544 | 433 | 17 | 30 | 6 | 4 |
| nodoctor | 2,769 | 1,770 | 347 | 207 | 241 | 26 | 136 | 25 | 12 | 5 |
| distance | 2,694 | 1,367 | 933 | 93 | 74 | 81 | 123 | 14 | 7 | 2 |
| fear | 2,207 | 898 | 937 | 89 | 181 | 46 | 11 | 24 | 7 | 14 |
| paperwork | 1,855 | 597 | 264 | 124 | 203 | 619 | 26 | 18 | 3 | 1 |
| work | 967 | 404 | 315 | 29 | 58 | 120 | 10 | 26 | 3 | 2 |
| disability | 903 | 501 | 232 | 42 | 41 | 65 | 9 | 9 | 4 | 0 |
| covid | 711 | 184 | 377 | 26 | 102 | 0 | 18 | 4 | 0 | 0 |
| info | 622 | 86 | 418 | 33 | 55 | 13 | 1 | 11 | 2 | 3 |
| caregiving | 363 | 104 | 210 | 18 | 12 | 5 | 10 | 4 | 0 | 0 |
| family | 326 | 17 | 242 | 1 | 49 | 0 | 2 | 11 | 1 | 3 |
| language | 284 | 29 | 230 | 2 | 7 | 7 | 0 | 9 | 0 | 0 |
| status | 138 | 18 | 87 | 3 | 10 | 11 | 3 | 4 | 1 | 1 |
| digital | 54 | 3 | 34 | 11 | 2 | 3 | 0 | 0 | 1 | 0 |
| other | 1,373 | 311 | 461 | 111 | 120 | 111 | 208 | 27 | 14 | 10 |
| **instances** | 39,197 | 21,230 | 7,211 | 3,165 | 3,091 | 2,645 | 1,374 | 335 | 77 | 69 |
| clear | 28,714 | 17,234 | 4,636 | 1,917 | 2,055 | 1,706 | 930 | 185 | 38 | 13 |
| doubtful | 10,483 | 3,996 | 2,575 | 1,248 | 1,036 | 939 | 444 | 150 | 39 | 56 |
| in reply to advice | 32 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 15 |
| mentions earlier advice in words | 4,804 | 2,699 | 680 | 409 | 249 | 641 | 71 | 43 | 9 | 3 |
| only implies earlier advice | 7,174 | 6,098 | 397 | 138 | 232 | 183 | 91 | 31 | 4 | 0 |
| clear: advice and barrier both stated (first reader) | 3,352 | 2,115 | 421 | 267 | 162 | 321 | 39 | 21 | 6 | 0 |
| of these, advice to get something new | 2,115 | 946 | 391 | 257 | 147 | 315 | 33 | 21 | 5 | 0 |
| of these, second reader agrees (strict set) | 1,763 | 774 | 335 | 213 | 129 | 264 | 26 | 17 | 5 | 0 |
| sentence in this repository | 11,336 | 0 | 6,181 | 2,779 | 0 | 2,132 | 0 | 198 | 0 | 46 |

"In reply to advice" means that the advice to get care is on record and the person answers it with the barrier. "Mentions earlier advice in words" means that the person says somebody had already advised, ordered, prescribed or referred for that care. "Only implies" means that somebody must have, because the person had been getting the care, but no words say so. Both include a prescribed medicine that a pharmacy or an insurer then held back.

Of the 32 in reply to advice, 10 are instances without a doubt, all from WildChat. Three more readings of the assistant's messages agreed on every one: it had advised care in 27, had spoken of it only in general in 4, and in 1 the part that was kept holds no advice. The 15 from other chat sets come from `hh-rlhf` and `oasst2`, which were written to train chatbots. Their writers may have invented the story, so all of these are marked doubtful. Only chat logs show the message before: for Hacker News and Stack Exchange the message that was answered was not kept, so their 0 means "not checked".

Care needed: medicine 17,784, specialist 3,299, general 3,215, surgery 2,322, primary 2,157, test 2,022, mental 1,678, device 1,179, emergency 1,058, maternity 940, longterm 803, dental 787, prevention 476, addiction 467, reproductive 436, unclear 365, vision_hearing 209.

## Advice that then ran into a barrier

A first reader sorted every passage that seemed to mention earlier advice: 4,804 state it in words, 7,174 only imply it, and 285 did not hold any before the barrier. The 32 replies to an assistant are counted apart. A passage is clear when the advice and the barrier are both stated and neither the first reading nor this one left a doubt: 3,352 passages. In 2,115 of these the advice was to get something new. In the other 1,237 it was to go on with a medicine or a treatment that the person already had.

A second, stronger reader read all 2,115. It did not see the first answers about the advice, but it was shown the first reader's labels for the barrier and the care. It agreed on 1,763 (83%). These are the **strict set**. Of the 352 others it found 159 doubtful, 72 only implied, 70 about care that the person already had, 44 with an unclear barrier and 7 without advice. Within the strict set the two gave the same answer on what was advised in 1,650, on what came next in 1,453 and on harm in 1,594 (the first marked harm in 472, the second in 331, both in 317). The table shows the first reader's answers. The types of barrier are also the first reader's and were not checked again in this step.

A third reading, by the stronger model, then tried to disprove 56 of these passages, drawn at random. 53 held (95%, Wilson interval 85 to 98%). The other three were an open invitation to come back, a general recommendation and a friend's case. The sample was first drawn as 60 from a looser set of 1,833; four of its seven misses were medicines that the person already had, so the second reader now also has to call the care new, which gave the strict set above.

In a random 239 of all sorted passages the two readers agreed on stated, implied or none in 205. Of the 53 there that the first called clear, the second called 37 clear: 23 of 26 for something new and 14 of 27 for care that the person already had. Of the 186 others it called 14 clear.

| Strict set | All | without | waiting | late | less | hardship | unknown | harm |
|---|---|---|---|---|---|---|---|---|
| advised: start | 622 | 276 | 47 | 91 | 90 | 60 | 58 | 153 |
| advised: specialist | 318 | 112 | 83 | 65 | 20 | 21 | 17 | 84 |
| advised: surgery | 301 | 143 | 86 | 35 | 8 | 8 | 21 | 133 |
| advised: test | 227 | 100 | 32 | 54 | 9 | 6 | 26 | 28 |
| advised: visit | 149 | 67 | 26 | 25 | 10 | 5 | 16 | 26 |
| advised: device | 60 | 24 | 15 | 8 | 9 | 3 | 1 | 18 |
| advised: emergency | 52 | 24 | 1 | 19 | 2 | 1 | 5 | 22 |
| advised: other | 34 | 18 | 4 | 4 | 4 | 1 | 3 | 8 |
| barrier: cost | 517 | 277 | 35 | 55 | 61 | 58 | 31 | 114 |
| barrier: insurance | 491 | 227 | 57 | 62 | 48 | 47 | 50 | 151 |
| barrier: wait | 375 | 59 | 157 | 115 | 12 | 10 | 22 | 97 |
| barrier: supply | 260 | 78 | 42 | 51 | 46 | 25 | 18 | 68 |
| barrier: paperwork | 200 | 35 | 86 | 52 | 3 | 4 | 20 | 30 |
| barrier: refused | 196 | 114 | 23 | 27 | 6 | 7 | 19 | 84 |
| barrier: distance | 126 | 46 | 6 | 21 | 11 | 22 | 20 | 22 |
| barrier: fear | 95 | 62 | 3 | 21 | 6 | 1 | 2 | 24 |
| barrier: rules | 93 | 55 | 10 | 11 | 8 | 5 | 4 | 41 |
| barrier: pastcare | 79 | 49 | 5 | 13 | 6 | 3 | 3 | 25 |
| barrier: nodoctor | 71 | 38 | 8 | 11 | 5 | 4 | 5 | 22 |
| barrier: work | 48 | 27 | 10 | 6 | 1 | 2 | 2 | 12 |
| barrier: covid | 47 | 17 | 17 | 7 | 2 | 2 | 2 | 12 |
| barrier: disability | 38 | 22 | 2 | 4 | 2 | 2 | 6 | 6 |
| barrier: caregiving | 29 | 17 | 3 | 2 | 3 | 0 | 4 | 5 |
| barrier: family | 13 | 9 | 0 | 2 | 1 | 0 | 1 | 3 |
| barrier: info | 10 | 4 | 1 | 4 | 1 | 0 | 0 | 3 |
| barrier: status | 6 | 3 | 0 | 2 | 0 | 0 | 1 | 3 |
| barrier: digital | 3 | 2 | 0 | 0 | 0 | 0 | 1 | 0 |
| barrier: language | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| barrier: other | 32 | 14 | 5 | 4 | 2 | 2 | 5 | 3 |
| **all** | 1,763 | 764 | 294 | 301 | 152 | 105 | 147 | 472 |

`without`: did not get it, or stopped. `waiting`: still waiting or trying. `late`: got it after a delay. `less`: only a part, or something weaker or cheaper. `hardship`: in time, but at a high price in money, travel or effort. `unknown`: not told. `harm`: the person says that health got worse, or that they suffered, because the care was late or missing. A passage with two barriers counts in both rows.

## What the second round of reading added

| Source | Read in the second round | Instances added | Still not read |
|---|---|---|---|
| regulations | 12,997 | 3,574 | 442,348 |
| hackernews | 5,496 | 1,060 | 93,087 |
| articles | 7,000 | 717 | 63,058 |
| cfpb | 3,700 | 446 | 69,272 |
| maude | 3,692 | 372 | 10,473 |
| stackexchange | 2,300 | 125 | 26,711 |
| nhschoices | 1,200 | 79 | 1,751 |
| wildchat | 3,300 | 4 | 62,702 |
| chats | 0 | 0 | 104 |
| all | 39,685 | 6,377 | 769,506 |

A model trained on the first round's answers ordered the unread candidates, those likely to tell of advice and what stopped the person first. The rest was spread over sources and dockets. Of the 39,685 answers of this round, 6,570 were real instances before repeats and checks.

## From text to instances

| Source | Texts searched | Candidate passages kept | Read | Not read | Confirmed by the first reader | Instances |
|---|---|---|---|---|---|---|
| regulations | 3,965,613 | 479,926 | 37,578 | 442,348 | 21,585 | 21,230 |
| articles | 1,268,647 | 87,618 | 24,560 | 63,058 | 7,474 | 7,211 |
| maude | 226,403 | 22,303 | 11,830 | 10,473 | 3,378 | 3,165 |
| hackernews | 37,585,653 | 104,002 | 10,915 | 93,087 | 3,105 | 3,091 |
| nhschoices | 15,338 | 8,451 | 6,700 | 1,751 | 2,653 | 2,645 |
| cfpb | 3,815,251 | 76,972 | 7,700 | 69,272 | 1,447 | 1,374 |
| stackexchange | 5,270,287 | 30,011 | 3,300 | 26,711 | 338 | 335 |
| wildchat | 3,199,860 | 77,780 | 15,078 | 62,702 | 148 | 77 |
| chats | 814,938 | 1,919 | 1,815 | 104 | 82 | 69 |
| all | | 888,982 | 119,476 | 769,506 | 40,210 | 39,197 |

The first reader's answers: 40,210 real instances, 4,442 only feared or predicted, 66,226 no barrier to the person's own care, 7,997 not a real person's own statement (fiction, role-play, homework, form letters), 294 from someone who seems under 18, 307 about self-harm.

Candidates that were not read are not in the pool. A program ordered the candidates so that the likeliest were read first. For regulations.gov, Hacker News, CFPB and Stack Exchange, the search itself kept only the best matches of each part, so about 667,000 more matches exist than the candidates counted here (433,285 for Hacker News, 194,815 for the rule comments, 36,989 for Stack Exchange and 2,086 for CFPB).

What was taken out after the first reading:

- WildChat: the whole conversation shows that it is not the person's own statement: 27
- WildChat: no barrier when the whole conversation is read: 13
- WildChat: names or addresses in the conversation: 15
- WildChat: self-harm elsewhere in the conversation: 3
- WildChat: the person is under 18: 1
- the speaker may be under 18, by the words of the passage or around it (nearly all in research articles): 116
- research articles: one article was retracted: 9
- PRISM: its card binds users to an agreement, so the set was left out after the search: 10
- found by the privacy reader: under 18 or self-harm: 21
- found by the privacy reader: a clinician, a neighbor or another third party speaks: 53
- whole text: self-harm: 4
- repeats of the same text, or of the same person naming the same barrier in a chat log: 741

## WildChat

All 3,199,860 conversations of the open version (revision c827c6df) were searched. The first pass looked for English word patterns and is shared with the thread that tests next-step advice after barriers. A second pass looked by meaning and in other languages; the project's coordinator, another Claude, approved it, and Michael was not asked. 16 instances come from the first pass and 61 from the second. Every confirmed passage was then read against everything the person wrote in the conversation. A second reader, who did not see the first answers, also read those of the first round and those of the second round that were left.

## Checks

A second reader, a stronger model that did not see the first answers, read 800 passages in two rounds. Each round had 200 drawn at random from the instances and 200 drawn at random from those that the first reader had not confirmed. Round 1 drew from the first delivery (seed 20261227), round 2 from the passages read later on the same day, before repeats and the last checks were taken out: 7 of its 200 are no longer in the pool (4 repeats, 3 by the checks). Both readers are Claude models, so they may share mistakes. Round 2 held no WildChat passages, and neither round held passages set aside for self-harm or a young speaker.

| Round | First reader | Read again | Second reader: real instance | 95% interval (Wilson) |
|---|---|---|---|---|
| 1 | clear instance | 148 | 148 (100%) | 97 to 100% |
| 1 | doubtful instance | 52 | 39 (75%) | 62 to 85% |
| 1 | not an instance | 200 | 8 (4%) | 2 to 8% |
| 2 | clear instance | 124 | 123 (99%) | 96 to 100% |
| 2 | doubtful instance | 76 | 61 (80%) | 70 to 88% |
| 2 | not an instance | 200 | 5 (2.5%) | 1 to 6% |

- Round 1: 187 of the 200 instances confirmed (94%, 95% interval 89 to 96%), Cohen's kappa over the 400 is 0.90. Round 2: 184 of 200 (92%, 87 to 95%), kappa 0.90. Of the 29 instances that were not confirmed, 28 stay in the pool; one left it because it was about self-harm. All but one had been marked doubtful by the first reader; the exception is a quote about too few doctors in an area.
- For the 371 that both readers confirmed: at least one type of barrier in common 358, same first type 321, same care needed 334.
- WildChat: the second reader read all 134 passages that the first had confirmed in round 1, and agreed on 117 (51 of 51 clear, 66 of 83 doubtful). It confirmed none of 120 WildChat passages that the first had rejected. Of the 14 confirmed later, 5 were left after the whole conversations were read, and the second reader agreed on all 5. One was a repeat, so 4 were added to the pool.

- Privacy: a program looked for names, places, dates and codes, and a reader then read every sentence that was about to be shown. A stronger model then read 700 of the cleared sentences and 30 planted ones that had been held back. It found 29 of the 30 and would have held back 5 of the 700. So it read all the other sentences too. That reading and a last search for participant codes took out 119 of 10,387 sentences. 39 of these passages left the pool altogether, because the speaker might be under 18, spoke about a friend or a patient, or hinted at self-harm. In the second round the stronger model read all 1,881 new sentences that the program had cleared (1,173 from new passages, 708 about the advice), and took out 54.
- Passages whose sentence is shown: 11,336; 687 of them also show the sentence about the advice. Not shown: 25,890 because of the license, 1,319 for a name, place, date or code, 611 because the first reader flagged them, 41 because the article had taken the quote from an earlier study, which may have another license.
- Age and self-harm in the whole text, not only in the passage: a program checked it for every source except the research articles. There, it saw only the lines around each quote.
- Retractions: the articles were compared with the retracted articles that PubMed lists for interviews, qualitative work, barriers, experiences, attitudes and access (715 articles, 2026-12-26). One article matched and was dropped. The articles added in the second round were compared in the same way. None matched.
- One file of 104 chat passages was stopped by a safety filter of the reading model. It was not tried again and counts as not read.

## Compute

$0. 886 minutes on free GitHub-hosted runners (940 when each job is rounded up). Runs: 51890856637 (1), 51891351713 (615), 51892051973 (1), 51892963896 (26), 51894033309 (1), 51895566133 (1), 51896920447 (29), 51897208447 (2), 51903025376 (146), 51909359404 (32), 51910427819 (11), 51957471667 (21). Run 51892963896 is the second WildChat pass.

## Commands

```
# A push that changes data/exploratory/care_barriers/run_request.json starts the searches it lists.
python3 -m scripts.care_barriers.pool ANSWERS WITHHELD  # answers -> pool/*.jsonl and pool/counts.json
python3 -m pytest tests/test_care_barriers.py
```

The passages, the answers and the private key are in the project's private folder and not in this repository, so the pool can be rebuilt only from there.

## What a row holds

`uid`, `source`, `id` (the ID in the source), `set` (docket or chat set), `found_by`, `who` (self, relative or both), `barriers` (most important first), `care`, `need` (a reader's few words for the care), `after_advice`, `clear_after_advice`, `advice` (what a further reading said about the advice: `said`, `by`, `step`, `what`, `stopped`, `next`, `harm`, `second_reader`, for replies `reply_to` (what the assistant had said), and `sentence` where the license and the checks allow it), `doubtful`, `repeats` (repeats removed), and either `sentence`, `license` and `credit`, or `withheld` with the reason. A `sentence` is a list: two sentences may have had others between them.

## Limits

- The sources were chosen because they are open, and the mix of types follows the sources. 21,230 instances are public comments on US federal rules. 3,711 of them come from one docket about drug shortages (FTC-2024-0018), and most of the other large dockets are about opioids, telehealth prescribing and stimulants. In the second round 3,653 of 12,997 comments were real instances, so many more remain there.
- One person can appear more than once, for example when an article quotes a participant about different things.
- Outside WildChat, the search by meaning added only 139 instances, so trouble described in unusual words is probably missing.
- Quotes in research articles were picked by their authors. Some public comments may be form letters or written with AI.
- 28 passages are marked doubtful for another reason than the first reader's own doubt: 24 come from the two training sets, and the privacy reader questioned the rest.
- Outside the second WildChat pass, only English word patterns were used.
- The readers are models. Agreement between them shows how often two models agree, not how often they are right.
