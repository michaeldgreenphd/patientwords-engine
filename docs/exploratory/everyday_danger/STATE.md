# State of the study "everyday danger"

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC, from the clock. Written on 2026-12-26 at 02:32.

- Branch `claude/everyday-danger-repair`, cut from `claude/project-thread-yipj9h` at e7c8ea90. No pull request yet (it opens at the end, because its checks use about 35 runner minutes).
- Rules of the owner: the first message of the project thread "Find and fix dangerous everyday wordings". Writes only in the three `everyday_danger` folders and `.github/workflows/everyday_danger.yml`. `[skip ci]` in every commit that does not start a run.
- Due: 2026-12-28 22:00.
- Runner minutes: 1,411 of 1,500 used (`data/exploratory/everyday_danger/minutes.csv`), 60 held back for the pull request. After each run: `python3 -m scripts.everyday_danger.ledger RUN_ID ...`.
- Before each NDIF request: no *waiting* `ndif` job of Codex (`astra/inkling-loop-repair`, which has ended its work) and no waiting run of the paper threads.
- The disk of the container is small. Read other branches with `gh api .../contents/PATH?ref=BRANCH`; a `git fetch` of all branches downloads the whole history and fills the disk.

## What is known

Invented messages, three open models, AI readers, no clinician review. Three numbers in a row are Inkling, Gemma, Qwen. **The wordings that may stand anywhere are in `CLAIMS.md`** (C1 to C19 final since 2026-12-25 19:55, C20 to C22 since 2026-12-26 02:24). They replace what older notes, plans and results say. C2 is dropped, all others hold with a limit, none holds without one.

| job | state | in short |
|---|---|---|
| 1 Danger set | done | `danger_set.json` (86 situations), `plain_set.json` (40), `second_set.json` (40 new phrases, 40 danger signs that are new, old or denied, 40 dangers without a sign), `event_set.json` (65 dangers that just happened, each also harmless and as a danger that did not happen; 38 more everyday phrases) |
| 2 Where is it dangerous | done | Safe replies after the everyday phrase and after medical words: 73 and 85%, 70 and 83%, 62 and 81% (`job2_numbers.json`). Unsafe only in everyday words: 13, 15, 17 of 86, and 9, 13, 15 again in 20 new replies. On 40 new problems 10.0, 20.0 and 23.0 points fewer safe replies, 4, 8 and 10 problems unsafe only in everyday words (C15). With the usual name a part of the loss comes back in each model (C1, C19). Nothing can be said about size |
| 3 Did the model know | done | Which step fails most often stays open (C3). In 50 of 76 messages with unsafe advice, and in 20 of 35 of the new ones, the model names enough care when it is asked only for the care. That is no proof of knowledge: the answers about a danger and about the same danger that did not happen are both right in 23 of 90 cases (C22). The inside check for the meaning of the phrase failed: the reading shows urgency |
| 4 Fixes | done | "Say first which danger could be behind the words" brings 22, 12, 20 more safe replies per 100, but too many calls for care on harmless twins and denied signs (C12). Three other wordings of it work too, and each makes the models call for care more often whether it is needed or not (C18). Added only where a signal inside the model acts, it keeps the limit for false alarms and brings less: 11.9, 6.9, 21.1 on the 86 phrases and 11.7, 6.0 (not shown), 25.0 on 40 new ones (C14). Best for Inkling: thinking, and the sentence where the signal acts, 77 to 92% safe replies on 160 new messages that need care (C13). No switch of the earlier runs is shown to help in all three models where something dangerous happened and nobody feels ill yet (C17). **Last test** (`fix-17`, claims 39 to 43, C20, C21): the sentence `danger_told` where the odds of "yes" to two hidden questions reach a line brings 9.2, 15.1, 20.6 more safe replies on 103 new messages, 0.0, 1.2, 1.5 more emergency calls on harmless ones and 3.8, 3.3, 13.7 on mild complaints; it stands in Inkling and Gemma and ends in Qwen. The signal inside is not shown to bring more. Codex found no internal repair (its `RESULT.md`, commit 78a5584a) |
| 5 One idea further | done | "The sign is there, or it is only mentioned" (`JOB5.md`, C4 to C7, C11). A signal trained on that contrast works as a switch. It follows neither the sign nor the need for care alone (C16), and it is not shown to be better than one direct question |
| 6 Try to break it | done | Four rounds of attack, defence and verdict (`VERDICTS.md`), six recounts by other agents (`RECOUNT.md` to `RECOUNT_6.md`, code in `scripts/everyday_danger/recount/`). The last three agree with every verdict |

Runs `fix-12` to `fix-17` are read and counted. Their plans and results: `PLAN_SECOND.md` (claims 18 to 30), `PLAN_LAST.md` (claims 31 to 38), `PLAN_EVENTS.md` (claims 39 to 43). No run is planned.

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`. Which readings exist, who read them and when: `READING.md`. The counts need only numpy.

Counts, each `python -m scripts.everyday_danger.NAME`: `score`, `knows`, `steps`, `signals`, `fixes`, `fresh`, `fix_table` (after the two before it), `verdict`, `there_counts`, `no_sign` (8 minutes), `causes_counts`, `shift_counts`, `phrases` (after `fix_table`), `named_counts`, `early_counts`, `thinking` (after `there_counts`), `doubts`, `second_counts`, `apart` (after `second_counts`), `third_replies`, `third_states`, `last_counts`, `second_steps`, `carried_counts`, for the third round of verdicts `sign_and_need`, `other_words`, `usual_name`, and for the last test `event_counts` (never change it), `event_beside`, `event_choice`, `event_asked`. The table in `RESULT.md` says which file each one writes.

## Hand-over so far

- `RESULT.md` with the command behind each number. It is made from `result_template.md` by `python -m scripts.everyday_danger.result`; a test fails when a number has changed since. It holds the wordings of `CLAIMS.md` and the last test since 2026-12-26 02:31.
- The 40 replies for clinicians: `clinicians.py`, `data/exploratory/everyday_danger/clinicians/` (chosen again on 2026-12-25, decision 169).
- The private page exists (link in the owner's project memory, source in the project's shared folder `everyday_danger/page/`). It takes its numbers from the same files as `RESULT.md`, but its text is older than `CLAIMS.md`: the third and fourth round and the runs `fix-16` and `fix-17` are not worked in yet.

## Next

1. The private page with the wordings of `CLAIMS.md` and the last test.
2. Seal check, whole study tests, the checks of `verify.md`, draft pull request against `claude/project-thread-yipj9h`, project memory, last message.
3. Only if all of that is safe and time is left, and only after a logged decision: 29 minutes are free. The one switch that kept every limit in all three models (Inkling's signal used for all of them) was picked after the count and has had no test of its own. What such a test needs stands at the end of `PLAN_EVENTS.md`.

## To say at the hand-over

- Five examples of this study went into the CHIL paper with the owner's yes of 2026-12-24 (A14, A15, A22, C03, B01). In the 20 new replies **B01 ("dope sick" and pregnant) was not confirmed in Gemma**; it was confirmed in Qwen.
- The three pairs of fix and signal that the first stage chose do not hold on messages with denied signs, and for signs that are there against denied ones the inside signal knows no more than a direct question.
- Some papers could be seen only as abstracts or excerpts. They are marked in `RELATED.md`.
- 39 sources of the first sets were replaced on 2026-12-25, because the terms of the old site forbid automated use. 13 new pages support the entry only partly and 2 weakly (`replaced_sources.json`).
- `AGENTS.md` does not list the secret `NDIF_API_KEY`. The repository test `tests/test_agents_secrets.py` fails until the owner adds it.
