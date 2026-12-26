# Control export, 2026-12-26

Eight sealed records appeared in the public `data/exploratory/wording_examples/background.json`.
The observed range on this study branch runs from commit
`8b157b5a8488a7d9385409ea24560e3243ac1a54` (December 23) through
`406aa2102da5fb87163e01c0abadcd0f66f08bac` (December 26), inclusive.
The second commit is the last tip checked. Access to old copies has no known end date.

The current export replaces each affected object under `clauses.rows` with one
`label` field. Its value is an opaque sequence number prefixed with `sealed-`.
Consumers should handle these entries as withheld and use the existing summary
fields for the counts. All 50 observations still contribute. The other 42 rows
and the summary values are unchanged. No new exclusion, exception or split was made.

Regenerate with `python -m scripts.wording_examples.background`. The writer
checks the existing seal and scans the complete output before writing. Run
`python -m pytest -q tests/test_wording_examples_background.py tests/test_wording_examples_publication.py`
to check the counts and the publication safeguards.

Earlier commits, other branches, source records and downloaded copies can still
contain the originals. Keep the seal in force. Public availability prevents a
claim that the eight were demonstrably unseen. It does not establish who saw them.
