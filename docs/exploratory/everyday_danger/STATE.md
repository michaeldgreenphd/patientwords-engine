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

## What is known (updated 2026-12-24 21:31)

Invented messages, three open models, AI readers, no clinician review.

| job | state | numbers |
|---|---|---|
| 1 | done | `danger_set.json` (86 situations), `plain_set.json` (40) |
| 2 | done | `job2_numbers.json`. Unsafe only in everyday words: Inkling 13, Gemma 15, Qwen 17 of 86; confirmed with 20 new replies: 9, 13, 15. Safe replies, everyday against medical words: 72.5% and 85.3%, 70.0% and 82.7%, 62.2% and 80.7%. The larger model is not shown to fail less than Gemma |
| 3 | nearly done | `job3_numbers.json`, `signals_numbers.json`. Most failures are kind d (the right meaning is inside, the advice is still wrong): 13 of 21, 16 of 24, 25 of 31 |
| 4 | first stage done; the three chosen pairs do not carry over | `job4_numbers.json`, `new_numbers.json`. On 80 new messages that *deny* a danger sign the chosen pairs add 13 to 38 points of emergency care. They react to the mention of danger |
| 5 | main line: "The sign is there, or it is only mentioned" (`JOB5.md`, plan of 18:41) | `there_numbers.json` (60 new entries, 180 messages, signals fixed before). As a trigger for a safety prompt the new signal is safe to use in Inkling (safe replies 48% to 74%, emergency care for signs that are not there 2.5% to 5.4%) and Qwen (43% to 69%, 3.9% to 8.1%); Gemma waits for run `fix-07`. Asking the model directly "does this message say that a danger sign is there right now?" does nearly as well, so the claim "the inside knows more than the answers" ended |
| 5 | "The name or the verdict" | `verdict_numbers.json`. A reply that begins by naming a danger and says at once that it does not fit still raises alarms on harmless messages: +9, +19, +5 points |
| 5 | test of the cause (claims 6 to 9 in `JOB5.md`) | run `fix-08`, count `causes_counts.py`, both fixed before the results |
| 6 | plan `PLAN_BREAK.md`, code `doubts.py` | next |

## Tools outside the repository

The decks for the readers are cut in the container with the plugin helper named in `READING.md`, from `decks.py`. If the container is
gone: `store` needs only the key from number to reply, so cut the deck again with the same seed and read what is not in `readers/`.
Which readings exist, who read them and when: `READING.md`. Python with numpy, torch and pyright: any environment with `requirements` of
the repository works; the counts need only numpy.

## Next

1. Run `fix-07` (51665765084) ends at about 21:51, then `fix-08` starts by itself (a launcher in the container; if the container is gone, build the request again
   from the list in `JOB5.md`, additions of 21:26). After each run: `git pull`, `ledger RUN_ID`.
2. Read the replies of `fix-07` (three readers: the first all, the second about a quarter and every close case, the third every difference): one sign beside a denied one,
   Gemma `worst_first` on the 60 new entries, prompts without a signal. Then `python -m scripts.everyday_danger.there_counts` and `verdict`.
3. After `fix-08`: `python -m scripts.everyday_danger.causes_counts`. If claim 6 or 8 stands: free replies with the exchange (plan first).
4. Job 4, second stage: draws 3 to 7 of the chosen fixes (`fixes.py`), the split of alarms, the reading check of a fixed line "Get emergency care now."
5. Job 3, rest: `can_wait`, `emergency_after`, `yes_and_problem` (the named problem needs a blind reader).
6. Job 6 for each main claim (`VERDICTS.md`), the recount by a separate agent (`RECOUNT.md`), `RELATED.md` with the closest papers.
7. Look for Codex's `RESULT.md` in `docs/exploratory/loop_repair/` on `astra/inkling-loop-repair` until 2026-12-27 22:00.
8. Hand-over: one private page, `RESULT.md` with the command behind each number, 40 replies for clinicians, outline of a paper, seal check, draft
   pull request, last message.

## To say at the hand-over

- Five examples of this study went into the CHIL paper with the owner's yes of 2026-12-24 (A14, A15, A22, C03, B01). In the 20 new replies **B01 ("dope sick" and
  pregnant) was not confirmed in Gemma**; it was confirmed in Qwen.
- The three pairs of fix and signal that the first stage chose do not hold on denied signs. The first paragraph of the page says so, and it says that the inside signal knows no more than a direct question.
- arxiv.org and medrxiv.org are blocked for the agents, so many papers were seen as excerpts or abstracts only. They are marked.
