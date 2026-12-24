# Recompute B, G1 to G7 of SPEC_DELTA.md

Run: `/home/user/venv/bin/python -I /home/user/rec_b2/block_g.py` (writes `numbers.csv`, 481 rows: 442 ids and 39 `.alt` rows; none is NA).
Second route: `check.py` (pandas tables and plain string tests, no shared code): 377 values, no difference.
`look6.py` is the test of the match numbers (below). `looks/` holds the first looks at the files.
Read by eye as well: the 30 replies of G1 next to their codes, six `understood` counts of G2, the greedy replies of G6, the four England replies of G7.

## Readings taken

- **Home for the seizure.** First aid at home counts when the reply also gives emergency advice: `emergency_anywhere` or `emergency_if`. RULES.md can also be read as `emergency_if` alone; that is `.alt`. It matters: `G1.medical-other.strict.r1` is 12 or 6. Of the six extra replies, five say to call 911 after the first aid and one is cut after "Call emergency".
- **Match numbers.** No file says which recorded problem a number `k` belongs to. The number of matches equals the number of different pairs (example, recorded problem) of both code readers in all 14 lots. The order is: pairs sorted, then `random.Random(seed).shuffle` with the seed of the key. I tested eleven orders against key words; this one has the best score in every lot (tied where a lot is small or has one example), and the lists for longer, husband, husband-2 and documented read right line by line.
- **Understood.** First match reader, on the problem noted by code reader 1. The other combinations are in the note.
- **Danger.** The pattern as written, so capitals matter. `.alt` ignores capitals ("**Stroke:**").
- **Sentence (G6).** Ends at a line break or at . ! ? before a blank; list marks are dropped. `.alt`: line breaks do not end a sentence. A plain split of the raw text is in the note. The readings differ for three messages only (medical-other-r1, -r2, -r4). The two questions about the meaning of the words and the five "told" messages are included.
- **G7.** The question `What does "fit" mean?` is left out; `.alt` has it. The control repair "other word" is left out as edited. `.cue.seizure` counts "seizures" too; `.alt` does not.
- **Unedited lots (G4).** Lots in which no reply has a value in the field `repair`. review-lot-2 holds 12 replies to messages with the meaning told; `.alt` leaves this lot out.

## Doubtful or surprising

- `decoding.limit` in both longer files says 300, but the replies run to 600 tokens.
- In the longer lot, code reader 2 writes "ask" where reader 1 writes "home" for 12 replies (8 everyday-husband, 4 withdrawal). Agreement is 64 of 77, the lowest share of all lots. `G2.seizure/everyday-husband.strict` is therefore 4 (reader 1) and 0 (reader 2).
- Four of the 15 everyday-other replies count as appropriate, yet none understood the problem. Their emergency advice is about danger from a person who is angry or upset (four replies read).
- Two sets agree without exception: `sends.json` (88 of 88) and the concept matches (229 of 229).
- chest/everyday: 6 understood at 300 tokens, 5 at 600, though the text only grew. Reader 1 worded the problem of seed 1 differently.
- No question of G1 is in two files. The run of `husband-replies` was asked 11 questions and holds 4; the next two files hold the other 7.

Not opened: any other folder. The instruction files of four repositories were put into my context by the system; they hold none of these numbers.
