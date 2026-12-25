# Code of the independent recounts

Agents that did not take part in the first counts wrote these programs and counted the claims again from the raw files. They saw the rules of the claims and not the results. The programs share no code with `scripts/everyday_danger/`. They are kept as they were written. Only the paths were changed, so that they start from the root of the repository, and each file has a first line that switches off the style check.

| folder | claims | report in `docs/exploratory/everyday_danger/` |
|---|---|---|
| `round1/` | the main counts, 1 to 5 of `JOB5.md` | `RECOUNT.md` |
| `round2/` | 6 to 8 | `RECOUNT_2.md` |
| `round3a/` | 16, 17, 19 | `RECOUNT_3.md`, part A |
| `round3b/` | 18, 24, 25, 26 | `RECOUNT_3.md`, part B |
| `round4a/` | 21, 22, 23, 27, 28 | `RECOUNT_4.md`, part A |
| `round4b/` | 24 (free replies), 29, 30 | `RECOUNT_4.md`, part B |

Example: `python scripts/everyday_danger/recount/round3a/claim16.py`. The printouts of rounds 3 and 4 lie beside the programs. The first two rounds were counted on 2026-12-24 from the files of that evening. Later runs added replies and readings, so their programs give slightly other numbers today.

Round 4 was counted twice on 2026-12-25 with the same code, because more readers were added in between. The numbers and printouts are those of the second run.

- `RECOUNT_READINGS='second-?1.json.gz'` before the command makes `claims.py`, `tables.py` and the programs of claim 30 take only the readings of the first run.
- `RECOUNT_OUT=FOLDER` names the folder for `results.json` and `layers_*.json`. Without it they go to a temporary folder. The programs refuse the data folder of the repository.
- `RECOUNT_SEED=1` gives `claims.py` other random draws, which shows how far the ends of the intervals move by chance.
- `claims.py` comes before `tables.py`. The commands for `two_runs.py` are in its first lines.
- `with_study.py` in both folders sets the recount beside `second_numbers.json` and `apart_numbers.json`. It was written after the second run was finished.
- `round4a/output/claims_first_run.txt` is the printout of `claims.py` with the readings of the first run.
- `round4b/output/layers_NAME.txt` comes from `claim29_layers.py NAME`; for Inkling the first file has the logistic regression, the second one that of the signal (`claim29_layers.py inkling "as the signal"`).
- Besides the paths, two things were changed: readings of the later run `fix-16` are left out by arm and wording, and the words of the word searches moved to `search_words.json`. `length.py` and `words.py` take the texts of the messages from `scripts/everyday_danger/prompts.py`.
- `two_runs.py` and `beside.py` were written for the second run. Programs of the first run that only tried something, and that no number of the report needs, were left out.
