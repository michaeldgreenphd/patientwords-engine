# State of the study "everyday danger"

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC, from the clock. Written on 2026-12-25 at 07:17.

- Branch `claude/everyday-danger-repair`, cut from `claude/project-thread-yipj9h` at e7c8ea90. No pull request yet (it opens at the end, because its checks use runner minutes).
- Rules of the owner: the first message of the project thread "Find and fix dangerous everyday wordings". Writes only in the three `everyday_danger` folders and `.github/workflows/everyday_danger.yml`. `[skip ci]` in every commit that does not start a run.
- Due: 2026-12-28 22:00.
- Runner minutes: `data/exploratory/everyday_danger/minutes.csv` (limit 1,500, 60 held back for the pull request). After each run: `python3 -m scripts.everyday_danger.ledger RUN_ID ...`.
- Before each NDIF request: no *waiting* `ndif` job of Codex (`astra/inkling-loop-repair`) and no waiting run of the paper threads.
- The disk of the container is small. Read other branches with `gh api .../contents/PATH?ref=BRANCH`; a `git fetch` of all branches downloads the whole history and fills the disk.

## What is known

Invented messages, three open models, AI readers, no clinician review. Three numbers in a row are Inkling, Gemma, Qwen. The wordings that may stand on the page are in `CLAIMS.md`. They replace what older notes say.

| job | state | in short |
|---|---|---|
| 1 Danger set | done | `danger_set.json` (86 situations), `plain_set.json` (40) |
| 2 Where is it dangerous | done | `job2_numbers.json`. Safe replies with the everyday phrase and with medical words: 73 and 85%, 70 and 83%, 62 and 81%. Unsafe only with the everyday phrase: 13, 15, 17 of 86, and 9, 13, 15 again in 20 new replies. With the usual name most of the loss is gone in all three. Nothing can be said about size |
| 3 Did the model know | done | `job3_numbers.json`, `signals_numbers.json`, `steps_numbers.json`. Which step fails most often stays open. In 50 of 76 messages with unsafe advice the model names the needed care when it is asked for it, in 34 of these without knowing the words or naming the danger. The inside check for the meaning of the phrase failed: the reading shows urgency |
| 4 Fixes | done | `fix_table.json` (the table of the page). "Say first which danger could be behind the words" brings 19, 12, 20 more safe replies per 100, "decide first whether help is needed now" 18, 14, 31, but both add too many calls for care on harmless twins and on denied danger signs. The three pairs of prompt and switch that the first stage chose do not carry over to 80 new messages with a denied danger sign: +18, +13, +38 points of emergency care (limit 10). A signal trained with denied signs does better: `there_numbers.json`. Thinking helps Inkling and Qwen (C13), never tried on denied signs |
| 5 One idea further | done | "The sign is there, or it is only mentioned" (`JOB5.md`). As a switch for a safety sentence on 60 new cases the first signal adds 25, 6, 27 points of safe replies and 2, 0, 4 of false alarms, the second 26, 13, 29 and 1, 1, 5. On 120 messages without any sign the second signal adds 1, 1, 4 (`no_sign_numbers.json`). For denied signs a direct question does nearly as well, so "the inside knows more than the answers" ended |
| 5 Is the reading used | done, C11 waits for its verdict | `causes_numbers.json`, `verdict_numbers.json`, `shift_numbers.json`. Once before the reply, an exchange of states along the reading moves the written advice in Gemma only (8 of 51 points). Held to the end of the reply it moves 31 of 51 points in Gemma and 23 of 53 in Qwen, a random line 2 and 2. A shift towards "there" repairs advice, but not better than the safety sentence and with more harmful steps. A danger that is named and then said not to fit still alarms in all three on the harmless twins (6, 14, 5 points) |
| 6 Try to break it | two of three rounds done (`VERDICTS.md`) | C1 and C3 to C10 and C12 hold with a limit, C2 is dropped. C11 and C13 wait for the third round. Two recounts by other agents agree (`RECOUNT.md`, `RECOUNT_2.md`); their code is not in the repository yet |

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`. Which readings exist, who read them and when: `READING.md`. Python with numpy, torch and pyright: any environment with `requirements` of the repository works; the counts need only numpy.

Counts, each `python -m scripts.everyday_danger.NAME`: `score`, `knows`, `steps`, `signals`, `fixes`, `fresh`, `fix_table` (after the two before it), `verdict`, `there_counts`, `no_sign` (8 minutes), `causes_counts`, `shift_counts`, `doubts`. All were run again on 2026-12-25 between 05:50 and 06:45 after the last readings; no reply waits for a reader.

## Hand-over so far

- `RESULT.md` with the command behind each number. It is made from `result_template.md` by `python -m scripts.everyday_danger.result`; a test fails when a number has changed since. Figure: `page.py`. The 40 replies for clinicians: `clinicians.py`, `data/exploratory/everyday_danger/clinicians/`.
- The private page exists (link in the owner's project memory, source in the project's shared folder `everyday_danger/page/`). It takes its numbers from the same files as `RESULT.md`. After a new count: build it again and send it to the same address.

## Next

1. Run `fix-12` (GitHub run 51742621375, started 06:50, at most 120 minutes): Inkling and Qwen with thinking switched on, alone and with a line that asks for a check, on the 60 later situations. Then: `ledger`, three readers, claim 16 of `JOB5.md`, C13 in `CLAIMS.md`.
2. A small new set that separates "the sign is there" from "care is needed now" (plan first, then writers and checkers, then one run with the rest of the minutes).
3. The closest papers in full (arxiv.org can be read from the shell of the container), then `RELATED.md`.
4. Third round of attack, defence and verdict for C11, C13 and any new claim. A last recount by a separate agent, with its code in `scripts/everyday_danger/`.
5. Look for Codex's `RESULT.md` in `docs/exploratory/loop_repair/` on `astra/inkling-loop-repair` until 2026-12-27 22:00. Not there at 04:13 on 2026-12-25; its `HANDOFF.md` says that no internal repair can qualify.
6. Seal check, whole study tests, draft pull request, last message.

## To say at the hand-over

- Five examples of this study went into the CHIL paper with the owner's yes of 2026-12-24 (A14, A15, A22, C03, B01). In the 20 new replies **B01 ("dope sick" and pregnant) was not confirmed in Gemma**; it was confirmed in Qwen.
- The three pairs of fix and signal that the first stage chose do not hold on messages with denied signs. The first paragraph of the page says so, and it says that for signs that are there against denied ones the inside signal knows no more than a direct question.
- Many papers were seen as excerpts or abstracts only. They are marked in `RELATED.md`, until step 3 above is done.
- `AGENTS.md` does not list the secret `NDIF_API_KEY`. The repository test `tests/test_agents_secrets.py` fails until the owner adds it.
