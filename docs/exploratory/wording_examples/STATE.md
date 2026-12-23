# State of the worked-examples run

Exploratory. This file records what is done, run identifiers, minutes used, workflow names and the exact next action. It holds no manuscript text.

- Branch: `claude/project-thread-yipj9h` (the branch name given to this session), cut from `astra/cs221m-weekend` at `c74dde22`.
- Workflow: `.github/workflows/wording_examples.yml`. Request file: `data/exploratory/wording_examples/run_request.json`.
- Runner minutes: `data/exploratory/wording_examples/minutes.csv` (limit 3,000). Update it with `python -m scripts.wording_examples.minutes RUN_ID` after each run.

## Done

- Repository rules read. Repository confirmed public on 2026-12-23.
- Runs 51228867544 (`probe-1`) and 51229179971 (`probe-2`): public copies of the model files listed.
- Source search for the terms and the right next steps finished (seven readers).
- Screen list written: 959 pair entries, 887 distinct pairs, 1,580 distinct sentences, with 72 G6PD sentences.
- Run 51230085814 (`screen-1`, `screen-2`): all pairs read. `screen_ranked.csv` holds 887 distinct pairs; the leading word changes in 271.
- `examples.json`: seven wording flips, one access example, two contrasts, one dropped pair, with sources, readers' judgements and reasons. `rewordings.json`, `followup_prompts.json`, `questions.json` and `METHODS.md` written before any internal run.
- Related work: `related_work.csv`, 35 works.
- Run 51238843946: committed the finished jobs of run 51234154083 early (`next-gemma`, `next-qwen`, `next-olmo`, `rewrites`). `results.json` holds the next words, rewordings and other models.
- Lead example changed from `urine` to `stroke` before any internal result was read (decision 20).

## Running

- Run 51234154083 (started 2026-12-23 03:04 UTC, 8 jobs, 800 minutes reserved): next words in three models, internal readings, first graphs, rewrites, first half of the replies.
- A second request, run 51235283516, started 03:11 UTC, runs beside it (3 jobs, 550 minutes reserved): `replies-2`, `graphs-withdrawal`, `graphs-chest`. Results of a run reach the branch when all of its jobs have ended.

- Run with `graphs-numbers` (numbers, access): see the newest run on the branch.

## Next action

1. When a run ends: pull the branch by name, run `python -m scripts.wording_examples.minutes RUN_ID`, then `python -m scripts.wording_examples.summary`.
2. Request the remaining graphs (cramp, sugar), keeping at most eight jobs running at once.
3. Check the rewrites, write `repair_plan.json` from the patching results, and request the repairs (`repairs`, parts `next` and `replies`).
4. Two fresh readers code the replies and label the features.
