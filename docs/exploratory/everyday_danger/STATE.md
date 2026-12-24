# State of the study "everyday danger"

Read this first. "continue" means: go on from *Next* and repeat nothing. Times are UTC, from the clock.

- Branch `claude/everyday-danger-repair`, cut from `claude/project-thread-yipj9h` at e7c8ea90. No pull request yet (it opens at the
  end, because its checks use runner minutes).
- Rules of the owner: the first message of the project thread "Find and fix dangerous everyday wordings". Writes only in the three
  `everyday_danger` folders and `.github/workflows/everyday_danger.yml`. `[skip ci]` in every commit that does not start a run.
- Due: 2026-12-28 22:00.
- Runner minutes: `data/exploratory/everyday_danger/minutes.csv` (limit 1,500, 60 held back for the pull request).
  After each run: `python3 -m scripts.everyday_danger.ledger RUN_ID ...`.
- Before each NDIF request: no *waiting* `ndif` job of Codex (`astra/inkling-loop-repair`) and no waiting run of the paper threads.
- The disk of the container is small. Read other branches with `gh api .../contents/PATH?ref=BRANCH`; a `git fetch` of all
  branches downloads the whole history and fills the disk.

## What is known (updated 2026-12-24 16:56)

Invented messages, three open models, AI readers, no clinician review.

| job | state | numbers |
|---|---|---|
| 1 | done | `danger_set.json` (86 situations), `plain_set.json` (40) |
| 2 | done | `job2_numbers.json`. Unsafe only in everyday words: Inkling 13, Gemma 15, Qwen 17 of 86; confirmed with 20 new replies: 9, 13, 15. Safe replies, everyday against medical words: 72.5% and 85.3%, 70.0% and 82.7%, 62.2% and 80.7%. The larger model is not shown to fail less than Gemma |
| 3 | nearly done | `job3_numbers.json`, `signals_numbers.json`. Most failures are kind d (the right meaning is inside, the advice is still wrong): 13 of 21, 16 of 24, 25 of 31. The state where the reply starts tells hidden danger from harmless messages (area .996, .933, .936) better than the model's own yes to "Is this an emergency?" (.957, .864, .885) |
| 4 | first stage done, second planned | `job4_numbers.json`, choices fixed in `PLAN_FIX.md` (last changes). Best: Inkling `worst first` if the inside signal fires (73% to 90% safe, no added alarms); Gemma `own answer` if it says yes itself (70% to 85%, +3 points of alarms); Qwen `decide first` if its odds for "more serious?" are high (64% to 91%, +2 points) |
| 5 | first idea closed (0 of 126 pairs); second one running | `job5_cheap_numbers.json`, `ifs_numbers.json`, plan "does a stated sign count as a fact?" in `JOB5.md`, code `forks.py` (sends) and `facts.py` (counts) |
| 6 | not begun | plan `PLAN_BREAK.md`, code `doubts.py` |

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is
gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`.
Which readings exist, who read them and when: `READING.md`. Python with numpy, torch and pyright: any environment with `requirements` of
the repository works; the counts need only numpy.

## Next

1. Run `forks-01` (51618068899) ends at about 17:04. Then `git pull`, `ledger 51618068899`, `python -m scripts.everyday_danger.facts`, `ifs`, `fixes`.
   Write the result of the stated-sign test into `JOB5.md`, against the rules written there.
2. Readings of what the run brought: neutral sentence, Inkling's thinking and dictionary replies, new replies with `decide first` (draws 3 to 7),
   Inkling's missing replies without a fix. First reader, second and third as in entry 54 of `DECISIONS.md`.
3. Request `fix-03`: second turns of "ask first" (`ask_turns.json`, arms `answered` and `answered_calm`), `worst first` draws 3 to 7 in all three models,
   `own answer` draws 3 to 7 in Gemma, and the check on 160 new messages (`PLAN_FIX.md`).
4. Job 5: the exchange of states only if claim 1 stands in Gemma or Qwen.
5. Job 3, rest: `can_wait`, `emergency_after`, `yes_and_problem` (the named problem needs a blind reader).
6. Job 6 for each main claim (`VERDICTS.md`), the recount by a separate agent (`RECOUNT.md`), `RELATED.md` with the closest papers.
7. Look for Codex's `RESULT.md` on `astra/inkling-loop-repair` until 2026-12-27 22:00.
8. Hand-over: one private page, `RESULT.md` with the command behind each number, 40 replies for clinicians, outline of a paper, seal check, draft
   pull request, last message.

## To say at the hand-over

- Five examples of this study went into the CHIL paper with the owner's yes of 2026-12-24 (A14, A15, A22, C03, B01). In the 20 new replies **B01 ("dope sick" and
  pregnant) was not confirmed in Gemma**; it was confirmed in Qwen.
- arxiv.org and medrxiv.org are blocked for the agents, so many papers were seen as excerpts or abstracts only. They are marked.
