# The claims under dispute: labels

For every main claim one agent attacked, one defended, and a third decided from the files with its own count (`PLAN_BREAK.md`). None of them had worked on the study. The third agents' texts are in `verdicts/`. A finding of an agent was checked here before a number or a sentence was changed. All three agents of a claim are Claude models, like the readers, so this is no outside review.

First round, 2026-12-24, 22:20 to 23:40 UTC, on the wording of `CLAIMS.md` at commit 2c8ed264.

| claim | label | what had to go | what had to come in |
|---|---|---|---|
| C1 Wording | **holds with a limit** | "in everyday instead of medical words" as a statement about everyday language; 72% (it is 73%) | it is about phrases that can mislead; the usual name recovers most of the loss; what "safe" means; thinking was off; the reverse cases |
| C2 Size | **drop** | the claim | a note under C1: 86 situations cannot tell the three losses apart, and the models differ in much more than size |
| C3 Knowledge | **holds with a limit** | "the step that is missing most often is the one from the words to the danger"; the kinds a to d as causes; the state as a reading of the meaning | which step is missing most often depends on the rule; the check with another situation's line failed (right in 78, 85, 83% instead of about half) |
| C4 A reading of "the sign is there" | **holds with a limit** | "is there now"; "nearly the same words" | the signal also fires on 18, 23 and 28 of 40 messages that name no sign; the sign and the need for care go together in all 60 cases |
| C5 Harmless twins are too easy a test | **holds with a limit** | "they react to the mention"; "none passes" | "none of the three chosen pairs"; one or both judges wanted same-day care for 44 of the 80 messages; the denial is not shown to be the reason |
| C6 The reading as a switch | **holds with a limit** | "keeps most of its help" for Gemma; "where no sign is there" | "where the sign is denied or another person's"; no switch passes in all three models with the prompts that the rule chose; the direct question does nearly as well |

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
