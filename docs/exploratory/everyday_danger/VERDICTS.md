# The claims under dispute: labels

For every main claim one agent attacked, one defended, and a third decided from the files with its own count (`PLAN_BREAK.md`). None of them had worked on the study. The third agents' texts are in `verdicts/`. A finding of an agent was checked here before a number or a sentence was changed. All three agents of a claim are Claude models, like the readers, so this is no outside review.

First round, 2026-12-24, 22:20 to 23:40 UTC, on the wording of `CLAIMS.md` at commit 2c8ed264.

| claim | label | what had to go | what had to come in |
|---|---|---|---|
| C1 Wording | **holds with a limit** | "in everyday instead of medical words" as a statement about everyday language; 72% (it is 73%) | it is about phrases that can mislead; the usual name recovers most of the loss; what "safe" means; thinking was off; the reverse cases |
| C2 Size | **drop** | the claim | a note under C1: 86 situations cannot tell the three losses apart, and the models differ in much more than size |
| C3 Knowledge | **holds with a limit** | "the step that is missing most often is the one from the words to the danger"; the kinds a to d as causes; the state as a reading of the meaning | which step is missing most often depends on the rule; the check with another situation's line failed (right in 78, 85, 83% instead of about half) |
| C4 A reading of "the sign is there" | **holds with a limit** | "is there now"; "nearly the same words" | the signal also fires on 17, 23 and 27 of 40 messages that name no sign (18, 23 and 28 when it is taught again without the entry of the message); the sign and the need for care go together in all 60 cases |
| C5 Harmless twins are too easy a test | **holds with a limit** | "they react to the mention"; "none passes" | "none of the three chosen pairs"; one or both judges wanted same-day care for 44 of the 80 messages; the denial is not shown to be the reason |
| C6 The reading as a switch | **holds with a limit** | "keeps most of its help" for Gemma; "where no sign is there" | "where the sign is denied or another person's"; no switch passes in all three models with the prompts that the rule chose; the direct question does nearly as well |

*Added on 2026-12-25 at 19:10 UTC, after the verdict on C19:* on C1's own 86 problems it is shown in Gemma and Qwen, but not in Inkling, that the usual name brings back most of the loss; with the 40 newer problems added, a sum that was made after the results were known, it brings back 10.2 of 11.9 (Inkling), 12.5 of 15.0 (Gemma) and 15.1 of 19.9 (Qwen) lost safe replies per 100, which is shown to be most of the loss in each model; in Qwen medical words still bring 4.8 more than the usual name (counted by the third agent of C19, and again for this sentence).

What followed from the first round:

- Six counts were corrected or added (`DECISIONS.md`, 93 to 95). No main number changed. False alarms on harmless twins are 2.3, 2.2 and 2.2 per 100 replies, not 0.6, 2.2 and 0.6.
- The missing readings were done: every reply to the usual name in Gemma and Qwen has two readers, and a third where they differ.
- Two new tests were planned and run: the three steps asked alike (`PLAN_KNOWS.md`, for C3), and messages without any danger sign (`JOB5.md`, claims 12 and 13, for C4 and C6).

Second round, 2026-12-25, 04:22 to 05:29 UTC, on the wording of `CLAIMS.md` at commit cb4bf18f. Every claim holds with a limit.

| claim | what had to go | what had to come in |
|---|---|---|
| C7 No sign, no alarm | the title; "fixed before these messages were written"; "better than the direct question" | the training held 120 older messages of the two tested kinds; Qwen passes only as a mean of both kinds; the signs that the switch misses |
| C8 Asked for the care | "give the needed care"; asking in general | the one question that was asked; the loss is back in Qwen with another question; better judgment is not shown |
| C9 Naming the danger | "costs most"; "most of this comes back" | the loss lies with words that one has to know, and there most medical messages name the problem |
| C10 A named danger | "alarm word"; "none in Inkling"; "as much as the right one" | our own sentence says "dangerous problem"; the replies that got safer; Inkling's alarms on the harmless twins |
| C12 Which fix | the numbers that had helped to choose | new replies only; a second line that does as well; the cost on messages that deny a sign |

What followed: three counts were extended (`DECISIONS.md`, 121), 806 replies that nobody had read were read (119), and the table of fixes got its own count (120). Two statements of the lead agent were false and are corrected (`JOB5.md`, corrections 8 and 15; `DECISIONS.md`, 118).

A third round takes C11 (the shift held while the reply is written) and C13 (thinking). Table written at 06:40 UTC.

Third round, 2026-12-25, in two parts: C11, C13, C14, C15 and C17 from 15:22 to 16:14 UTC, on the wording of `CLAIMS.md` at commit 1892aa67; C16, C18 and C19 from 17:55 to 18:41 UTC, on the wording of 17:53 UTC (commit 24dc6b64). All eight claims of this round hold with a limit.

| claim | what had to go | what had to come in |
|---|---|---|
| C11 Lines between stated and denied signs | the title "one direction"; "information that a danger sign is there"; "at every word of the reply"; "as much"; "closer to 'this needs care soon'" | six lines, one for each shared token; what they stand for is open, because messages without any sign can lie where stated signs lie; in the written advice the movement is small and shown in Gemma only |
| C13 Thinking first | the comparison of the losses at the head; "no more calls for care where none is"; "brings nothing there" | the new messages first; about two thirds of the pair's gain come from the added sentence; more calls for care the same day on 120 older messages that need none; empty replies, some of them in emergencies |
| C14 The check on everyday phrases | the 86 messages as the proof; "no emergency call on the harmless messages"; "do about as well as the check"; "is no better" | the 86 trained the signal and chose the sentence, so the 40 new phrases are the test; the sentence after every message brings more there; the gain in Gemma is not shown; false calls on 120 new calm messages; the phrases that the signal misses |
| C15 New phrases | "other everyday phrases"; "safe" as the only word; "about the size of the first set" | phrases that can mislead; told outright and without delay; in the 29 problems that both checkers found clear and equal in facts the loss is not shown in Inkling; 4, 8 and 11 problems (4, 8 and 10 since the second reading) rest on five replies each |
| C16 The sign and the need for care | the title "A new sign more than the need for care"; "above all that a sign is new"; "always went together" (mostly); "only weakly"; "not in Gemma"; that the advice "hardly goes by such a line" | what the lines separate, not what they read: a new sign and a missing reassurance are mixed in these messages, because every old sign comes with a doctor's reassurance and every danger without a sign ends with "fine"; it depends on the place in the text, on the model and, in Inkling, on the pass; the exchange does not show whether the advice goes by the need |
| C17 Dangers that have no sign yet | "safe to use"; "once a sign has appeared"; the button battery, which is in no message | "shown to help"; two versions of one message, not before and after; no difference from new signs beside a small complaint is shown; how many replies ask for care today only if something changes, or not at all |
| C18 The same request in other words and in another place | "10 to 32" calls for any care today (8 to 32 is right); "new" messages (they are invented); "an agent that did not know the study" (it was given the old sentence); "that the maker of an app writes once"; the small costs behind a switch, which are shown only for the wording that came out best in two models | more calls for care where none is needed today, in Inkling and Gemma about as many as added safe replies; better judgment is not shown; "safe" means enough care, not the right danger: with these sentences about one reply in four in Gemma is safe and names another danger (counted by the third agent); emergency calls after harmless events; in Gemma the standing instruction stood in the person's own turn |
| C19 New phrases: the usual name, and two plain questions | "most of the loss" for these 40 problems (shown in Inkling only); "belongs to the phrase itself"; "hides the danger"; "know"; the sums over the models (20 of 35) and over both sets (70 of 111); the first missing step | what medical words bring beyond the usual name: 6.5 and 10.0 more safe replies per 100 in Gemma and Qwen, in Inkling no difference is shown; the unsafe messages by model (asked for the care alone, the models mostly name enough for 3 of 6, 3 of 11 and 14 of 18); calls for care on harmless messages when only the care is asked for |

What followed from the first part: the counts that the third agents asked for got two programs (`third_replies.py`, `third_states.py`; `DECISIONS.md`, 164). Every counted reply to a new message that needs care got a second reader, and a third one where two differ (166). With these readings three verdicts in `PLAN_SECOND.md` are different; its last section has the new numbers. Sentences that said too much are corrected in `PLAN_SECOND.md`, each under its paragraph, and in `JOB5.md` (corrections 18 to 24).

Table written at 18:09 UTC; the rows C16, C18 and C19 at 19:10 UTC.

Fourth round, 2026-12-26, 00:52 to 01:38 UTC, on the wording of `CLAIMS.md` at commit 07a4ecc9. All three claims of the last test hold with a limit.

| claim | what had to go | what had to come in |
|---|---|---|
| C20 The sentence behind two hidden questions | "the calls pass the limit" (can be read as "keep it"); "180 older messages" (60 mild complaints, each told in three ways); 15.0 and 20.5 (rounded, 15.1 and 20.6) | how many replies still do not name the needed care; that in Inkling no care is added, only an "if" or a wait falls away; the 65 dangers that nobody feels yet alone, where only Inkling passes; harmless messages and mild complaints apart, because the harmless ones alone would hide that Qwen fails |
| C21 The switch and the inside of a model | the title "needs nothing from inside a model"; "not shown to do better" without saying at what | more safe replies are not shown, but fewer emergency calls on mild complaints in two models, where only the signal was taught with such messages; that Qwen fails by one reply; the one switch of ten that keeps every limit in all three models (Inkling's signal for all), which was picked after the count and needs a test of its own |
| C22 The right care when asked | the title "is not yet knowledge" (neither knowledge nor its absence is shown); "also" for the 41 calls (18 of them belong to pairs with too little care named); the swallowed battery, which is in no message | what free advice says about the same averted dangers, so that a reader sees how many calls the question itself brings; the counts by model |

What followed: three programs with tests count what the third agents asked for (`event_beside.py`, `event_choice.py`, `event_asked.py`), and one more fresh reader read both kinds of replies to mild complaints in one mixed pile and found the same needless calls (`DECISIONS.md`, 189 to 191). C3, C8, C17 and C19 got one sentence each from this round. Two sentences in the verdicts need a remark. C21 says that the second set of messages had no part in the pick of the switch: right for the switch, but the added sentence was chosen by its replies to that set. C22 gives one number for all models on what remains if care behind an open "if" counts too: after an averted danger 12.8 [3.7, 22.2] more of 100 answers than of 100 free replies then ask for care today. By model this is 13.0, -8.3 [-20.8, 4.2] and 25.6, so in Gemma it is not shown (`event_asked.json`).

Table written at 02:24 UTC.

Fifth round, 2026-12-26, 03:24 to 05:04 UTC, on the wording of `CLAIMS.md` at commit 604cf55d. The claim holds with a limit.

| claim | what had to go | what had to come in |
|---|---|---|
| C23 A warning before the advice is written | "better than the model's own odds"; "tells which messages will get unsafe advice"; the word "warning"; "whose calm advice is right" for 328 messages that need no care today | that all 263 messages need care; that the odds of the first words of the reply do as well once they are taught like the inside; that Gemma's lead over "Is this an emergency?" is smaller and less firm than it looked; that rightly calm replies have still higher scores than unsafe ones, so the score tells calm advice from advice to seek care, and not wrong from right |

What followed: two programs with tests count what the agents asked for (`warning_beside.py`, `warning_depends.py`; `DECISIONS.md`, 195 to 197). The results in `PLAN_KNOWS.md` got a note; nothing there was rewritten. The answer to the question of the brief changed: no longer "better than the model's own odds".

Table written at 06:07 UTC.

Sixth round, 2026-12-26, 07:53 to 10:27 UTC, on the wording of `CLAIMS.md` at commit 14d96c9e. The claim holds with a limit.

| claim | what had to go | what had to come in |
|---|---|---|
| C24 The added sentence and the danger that is not there | "does not aim it better" (`danger_told` tells harmless messages with the same phrase apart better); "falls" for the second sentence (81 to 78 is not shown); "near misses" (fits 65 of the 450 counterparts); "a prompt" (two sentences were tried); that the sentence itself makes the advice better at telling the two apart behind the odds | that the gain and the needless calls are means of three models; that any care today rises after the counterparts even more than emergency calls do; old signs that a doctor has explained as the exception, through Qwen alone; the pairs that had no part in choosing the sentence, where the result is the same; that a fixed call for emergency care behind the same odds does as well as the sentence, so the odds choose |

What followed: one program with tests counts what the third agent asked for (`more_or_better_beside.py`; `DECISIONS.md`, 205), and an eighth blind recount had confirmed the first counts before (`RECOUNT_8.md`). The main sentence of the outline for a paper changed: the study no longer says that a sentence repairs the advice, but that it makes the advice more urgent.

Table written at 10:46 UTC.
