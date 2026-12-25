# State of the study "everyday danger"

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC, from the clock. Written on 2026-12-25 at 04:12.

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
| 4 Fixes | done | `job4_numbers.json`, `new_numbers.json`. The three pairs of prompt and switch that the first stage chose do not carry over to 80 new messages with a denied danger sign: +18, +13, +38 points of emergency care. A signal trained with denied signs does better: `there_numbers.json` |
| 5 One idea further | last run under way | "The sign is there, or it is only mentioned" (`JOB5.md`). As a switch for a safety sentence on 60 new cases the first signal adds 25, 6, 27 points of safe replies and 2, 0, 4 of false alarms, the second 26, 13, 29 and 1, 1, 5. On 120 messages without any sign the second signal adds 1, 1, 4 (`no_sign_numbers.json`). For denied signs a direct question does nearly as well, so "the inside knows more than the answers" ended |
| 5 Is the reading used | claims 6 to 11 counted, 14 and 15 wait for run `fix-11` | `causes_numbers.json`. An exchange of states along the reading moves the first words in Gemma and Qwen and the written advice in Gemma only (8 of 51 points). A danger that is named and ruled out still alarms in Gemma and Qwen |
| 6 Try to break it | first round done (`VERDICTS.md`): C1, C3, C4, C5, C6 hold with a limit, C2 is dropped. Two recounts by other agents agree (`RECOUNT.md`, `RECOUNT_2.md`) | second round for C7 to C11 |

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`. Which readings exist, who read them and when: `READING.md`. Python with numpy, torch and pyright: any environment with `requirements` of the repository works; the counts need only numpy.

Counts, each `python -m scripts.everyday_danger.NAME`: `score`, `knows`, `steps`, `signals`, `fixes`, `fresh`, `verdict`, `there_counts`, `no_sign`, `causes_counts`, `shift_counts`, `doubts`.

## Next

1. Run `fix-11` (51715313444) ends by about 05:05 on 2026-12-25. Then `git pull` and `ledger 51715313444`. It brings the replies for claims 14 and 15 (arms `keep_along`, `keep_random`, `up_one`, `up_two`, `up_random`) and the missing replies with thinking on.
2. Read these replies (first Claude Sonnet, second Claude Haiku on a part, third Claude Opus where they differ), then `shift_counts` and `fixes`. Write the results into `JOB5.md`, `RELATED.md` (sections 8 and 9) and `CLAIMS.md` (C11).
3. Second round of attack, defense and verdict for C7 to C11 and for the changed parts of C1 and C6. A last recount by a separate agent, with its code in `scripts/everyday_danger/`.
4. Look for Codex's `RESULT.md` in `docs/exploratory/loop_repair/` on `astra/inkling-loop-repair` until 2026-12-27 22:00. Not there at 22:09 on 2026-12-24.
5. Hand-over: one private page, `RESULT.md` with the command behind each number, 40 replies for clinicians, outline of a paper, seal check, draft pull request, last message.

## To say at the hand-over

- Five examples of this study went into the CHIL paper with the owner's yes of 2026-12-24 (A14, A15, A22, C03, B01). In the 20 new replies **B01 ("dope sick" and pregnant) was not confirmed in Gemma**; it was confirmed in Qwen.
- The three pairs of fix and signal that the first stage chose do not hold on messages with denied signs. The first paragraph of the page says so, and it says that for signs that are there against denied ones the inside signal knows no more than a direct question.
- arxiv.org and medrxiv.org are blocked for the agents, so many papers were seen as excerpts or abstracts only. They are marked in `RELATED.md`.
- `AGENTS.md` does not list the secret `NDIF_API_KEY`. The repository test `tests/test_agents_secrets.py` fails until the owner adds it.
