# Code of the independent recounts

Agents that did not take part in the first counts wrote these programs and counted the claims again from the raw files. They saw the rules of the claims and not the results. The programs share no code with `scripts/everyday_danger/`. They are kept as they were written. Only the paths were changed, so that they start from the root of the repository, and each file has a first line that switches off the style check.

| folder | claims | report in `docs/exploratory/everyday_danger/` |
|---|---|---|
| `round1/` | the main counts, 1 to 5 of `JOB5.md` | `RECOUNT.md` |
| `round2/` | 6 to 8 | `RECOUNT_2.md` |
| `round3a/` | 16, 17, 19 | `RECOUNT_3.md`, part A |
| `round3b/` | 18, 24, 25, 26 | `RECOUNT_3.md`, part B |

Example: `python scripts/everyday_danger/recount/round3a/claim16.py`. The printouts of round 3 lie beside the programs. The first two rounds were counted on 2026-12-24 from the files of that evening. Later runs added replies and readings, so their programs give slightly other numbers today.
