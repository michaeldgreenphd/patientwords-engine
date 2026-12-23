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

## Next action

- Request the first measurement run: `next-gemma`, `next-qwen`, `next-olmo`, `inside-a`, `inside-b`, `graphs-urine`, `rewrites`, `replies-1`.
