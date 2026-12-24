# Two independent recounts

Two assistants who did not see the project's scripts, the paper or each other wrote this code. Each computed every
quantity of `docs/exploratory/independent_check/RECOMPUTE_SPEC*.md` from the raw files of the lead and Codex branches.

- `a1`, `b1`: the main list. `a2`, `b2`: whole replies, other people's messages, the husband pair. `a3`, `b3`: Codex's
  test of one condition written into the model.
- The scripts are kept as they were written, apart from formatting and a few variable names. They read the checkouts at
  the absolute paths of the session that ran them, so they are a record and not a tool.
- Values: `data/exploratory/independent_check/recount/numbers_a.csv.gz` and `numbers_b.csv.gz` (one row per id).
- `table.py` joins them with the numbers of the paper into `paper_numbers.csv`.
