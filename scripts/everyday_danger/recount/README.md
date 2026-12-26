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
| `round5a/` | 31 to 35, 38 | `RECOUNT_5.md`, part A |
| `round5b/` | 36, 37 | `RECOUNT_5.md`, part B |
| `round6/` | 39 to 43 | `RECOUNT_6.md` |
| `round7/` | 44 to 46 | `RECOUNT_7.md` |
| `round8/` | C24 of `CLAIMS.md` | `RECOUNT_8.md` |

Example: `python scripts/everyday_danger/recount/round3a/claim16.py`. The printouts of rounds 3 to 5 lie beside the programs. The first two rounds were counted on 2026-12-24 from the files of that evening. Later runs added replies and readings, so their programs give slightly other numbers today.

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

Round 5 was counted once, on 2026-12-25. A third agent brought the programs of the two agents here and ran each of them again. The printouts are the same, except for running times and what was changed in `join.py` (below).

- In `round5a/`, `replies.py`, `asked.py` and `checks.py` come before `with_study.py`. They write `replies.json`, `asked.json` and `checks.json` to the folder that `RECOUNT_OUT` names, or to a temporary one, and `with_study.py` reads them there.
- `with_study.py` in both folders sets the recount beside `last_numbers.json`, `second_steps.json` and `carried_numbers.json`. `counts.py` counts cut replies, cut answers and readers. `claim36_draws.py` counts claim 36 with five penalties and 20,000 draws, and takes about four minutes. The third agent wrote these four programs after the recount was finished.
- `round5b/output/layers_ridge1.txt` comes from `claim36_layers.py ridge:1 inkling gemma qwen`, `layers_logit1_inkling.txt` from `claim36_layers.py logit:1 inkling`, and `layers_logit1_gemma_qwen.txt` from `claim36_layers.py logit:1 gemma qwen`. `lines36.py` takes the paths of these three files in this order, and `choice.py` takes `inkling gemma qwen`.
- Besides the paths, three things were changed. `join.py` no longer prints the first words of replies, and its list of names is sorted. The descriptions of `choice.py`, `claim36.py` and `claim36_final.py` were corrected. Blanks at the ends of two lines are gone. `claim37_slope.py` takes the texts of the messages from `scripts/everyday_danger/prompts.py`.
- Programs that only looked at single files, that wrote the reports or that no number of the reports needs were left out.

Round 6 was counted once, on 2026-12-26, by one agent. A second agent brought its programs here and ran each of them again (the slowest, `choices.py`, takes about 11 seconds). The numbers are the same, except those on first aid (below). The printouts lie in `round6/output/`.

- `count.py` comes first, then `beside.py`, `choices.py`, `fragile.py`, `make.py` and `with_study.py`, in this order. They write and read `numbers_*.json` and `numbers.json` in the folder that `RECOUNT_OUT` names, or in a temporary one. `second_way.py` needs only `count.py` before it. `blind_share_L.py`, `signal_check.py` and `set_then_now.py` read none of these files.
- `make.py` puts all numbers into `numbers.json` and prints the report of the agent. `with_study.py` sets them beside `event_numbers.json`. The second agent wrote it after the recount was finished.
- `load.py` was named `data.py`. The repository has a folder `data/`, and Python takes this folder for a module of the same name when the root is on its path.
- Besides the paths and this name, little was changed. `beside.py` takes the marks of first aid from `event_first_aid.json`, which has the mark of a third reader for the two replies on which the first two differ. The agent had an earlier file without it. `make.py` prints the report and no longer writes it into a file, and its sentence on first aid says what the marks mean. The first lines of some programs now say which files they write and which program comes before them. In the printouts blanks at the ends of lines are gone, and two lines of `beside.txt` are shorter, because git takes seven equals signs for the mark of a conflict.
- `set_then_now.py` compares the messages, the needs and the signal with those of the commit of the run. It needs the history of the repository.
- Programs that only looked at single files were left out.

Round 7 was counted once, on 2026-12-26, by one agent. A second agent brought its programs here and ran each of them again, `robust.py` only in part (below). All numbers are the same. The printouts lie in `round7/output/`.

- `main.py` comes first (about 35 seconds). It writes `main.json` and `signals.npz` to the folder that `RECOUNT_OUT` names, or to a temporary one. `show.py` prints the numbers, and `shuffles.py` and `cross_check.py` read these files. The other programs write and read their files in the same folder.
- `robust.py fit 0 40` and `robust.py logit 0 6` train everything again with other divisions of the situations into folds. After them comes `judge.py 40 40`, which counts the claims in 23 ways (about 9 minutes), then `share_choice.py 20`, which adds one more (5 minutes), and `overview.py`, which prints one table of all. `average.py`, `full_average.py`, `draw0.py` and `extra.py` (at most 2.5 minutes each) need only `robust.py fit 0 40`. `shuffles2.py` needs no other program.
- *Run again only in part.* `robust.py` takes about 14 minutes for the 40 divisions and 8 minutes for the six logistic regressions. The second agent ran the first ten divisions and the first logistic regression again. Their 33 files hold the same values as those of the first agent (480,858 values). The other 105 files were taken from the first agent. So the printouts of `robust.py` are `robust_fit_0_10.txt` and `robust_logit_0_1.txt`.
- `with_study.py` sets the recount beside `warning_numbers.json` (about 2 minutes). It comes after `main.py`, `robust.py`, `judge.py` and `full_average.py`. It also counts every value of a trained regression once more with the folds, the states, the rule for words and the shuffles of the study, and it counts claims 44 to 46 in one way that the first agent had left out (labels of the first set from the likeliest reply alone). The second agent wrote it after the recount was finished.
- `load.py` was named `data.py`, as in round 6. The other programs still call it `data`.
- Besides the paths and this name, little was changed. The first lines say how a program is run and which one comes before it, and two of them were corrected: `draw0.py` takes 20 of the 40 divisions, and `judge.py` does what `robust.py` named as its third step. `check_first_word.py`, `check_misc.py`, `check_texts.py` and `check_twice.py` no longer print words of messages or replies. `check_misc.py` now also counts the likeliest next token after "You should". `extra.py` prints three of its lines in a fixed order. In the printouts blanks at the ends of lines are gone.
- `cross_check.py` needs scikit-learn, which this repository does not require. `check_versions.py` compares the messages with those of the commit of each run and needs the history of the repository.
- The program that wrote the report of the agent, a program that only looked at files, and a check on which no sentence of the report rests were left out.

Round 8 was counted once, on 2026-12-26, by one agent. Its programs were then brought here and run again; the numbers are the same. The printouts lie in `round8/output/`.

- `count.py` comes first (4 seconds). It writes `numbers.json` to the folder that `RECOUNT_OUT` names, or to a temporary one, and the others read it there. `check.py` calculates all shares a second time in other code. `choices.py` (15 seconds) shows how far the numbers move with the choices that the brief leaves open. `compare.py` sets the numbers beside `more_or_better.json`, and `seed_all.py` makes the ends of the intervals again with the random draws of the study. The agent wrote these two after it had opened that file.
- Besides the paths and blanks at the ends of lines, nothing was changed. Programs that only looked at files, tried other random draws or wrote the report were left out.
