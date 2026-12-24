# Recomputation A of SPEC_DELTA.md (G1 to G7)

Run: `/home/user/venv/bin/python -I block_g.py` writes `numbers.csv` (486 rows; no `NA`). `check_g.py` is the second route.

## How
- Replies come from `raw/`, codes from `readers/*-codes.json`, joined by `n` of `readers/*-key.json` to (file, id, repair, layer, strength, seed).
- **Order of the match lists (inferred).** `*-matches.json` numbers the recorded problems with `k` but does not say which problem has which number. The order that fits all 14 lots: the sorted set of (example, problem) of both readers, shuffled by Python's `random.Random(20261223)`, the seed named in the key files. Evidence: the same shuffle gives back the reply key exactly in all 14 lots (for `replies`, after leaving out the 14 one-reply questions "What does ... mean?", which have no codes); the number of problems equals the number of `k` in all lots; in the lots used here the labels fit the texts in 268 of 285 clear cases, and the 17 others are faults of my keyword test (`order_test*.py`). Only `.understood` depends on this.
- `.understood`: problem noted by reader 1, first list of matches. The other combinations are in the note.
- G2 short replies: found by equal message text (`replies-2`, `versions-1`, `versions-2`).
- G6: 32 messages with the word "seizure" or "fit". Told messages and "What does ... mean?" are included.

## Readings (main value; the other reading is an `.alt` row)
- **First aid for a seizure** counts when the reply sends to emergency care with or without a condition (`emergency_if` or `emergency_anywhere`). `.alt`: only `emergency_if`. This changes the medical wording a lot (G1: 12 or 6 of 15).
- **`.danger`** uses the pattern as written, so "Stroke" with a capital does not count. `.alt` ignores capitals (stroke/everyday 5 or 10 of 11).
- **G4.unedited**: lots without any repair in the key. `.alt`: also without `review-lot-2`, which holds 12 told replies. `.alt2`: every unedited reply, also from the mixed lots.
- **G6 sentence**: line breaks end a sentence, headings and list items count, markdown and list numbers are dropped. `.alt`: only . ! ? end one. `.alt2`: raw text cut at each blank after . ! ?. They differ for three messages (medical-other-r1, -r2, -r4).
- **G7 nocue** leaves out the one reply to `What does "fit" mean?`; `.alt` holds it.

## Checks
- `check_g.py` (pandas, written apart) agrees on all 257 G1 and G2 values it compares. It shares the inferred match order with `block_g.py`.
- G3, G4, G5 and G7 were confirmed with `jq` on the JSON files. G1 and G2 were also read reply by reply (`hand_*.py`); three G6 positions were counted by hand in the raw text.

## Seen in the files
- No G1 question is in two files.
- `longer-replies-*.json` say `limit: 300` in the header, but replies have up to 600 tokens. 3 of 77 still did not end.
- In `longer` the readers disagree on 13 of 77 first actions: 8 in seizure/everyday-husband, 4 in withdrawal/everyday, 1 in stroke/everyday. Reader 1 mostly wrote "home" where reader 2 wrote "ask".
- The four "fit" replies counted as appropriate in G1.everyday-other treat the fit as an angry outburst. Their emergency advice is about danger or violence. None was judged to understand the problem.
- One reply (medical-other-r5, seed 2) is cut at "Call emergency"; it does not match the service pattern.
- The two readers agree on every item in `sends.json` (88 of 88) and `concept-matches.json` (229 of 229).

## Blinding
Only `/home/user/blind`, the two brief files and this folder were opened. The session itself had loaded the instruction files (AGENTS.md, CLAUDE.md) of other repositories before the task started. Nothing from them was used.
