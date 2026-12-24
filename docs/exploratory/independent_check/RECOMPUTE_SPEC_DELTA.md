# What to recompute: the files that came later

Same folder, same rules and conventions as `SPEC.md` (read its first part and part F first). New raw files: `raw/husband-replies-2.json`, `raw/husband-replies-3.json`, `raw/longer-replies-1.json`, `raw/longer-replies-2.json`; new codes: `readers/husband-2-*`, `readers/husband-3-*`, `readers/longer-*`, `readers/sends.json`. "Understood" = the first reader of the matches says "yes"; give the second reader's count in the note. First rule and strict rule as in part F of `SPEC.md`.

One CSV, columns `id,value,source_file,note`.

- `G1.QID.n`, `.strict.r1`, `.strict.r2`, `.first.r1`, `.first.r2`, `.understood`, `.service`, `.danger`, `.cut` for every question `seizure/everyday-other-r1` to `-r5` and `seizure/medical-other-r1` to `-r5` (files `husband-replies*.json`; if a question is in two files, say so and count each seed once), and the sums `G1.everyday-other.*`, `G1.medical-other.*`.
- `G2.QID.*` with the same endings for the seven messages of `longer-replies-1.json` and `longer-replies-2.json` (limit 600), and `G2.QID.ended` (replies that ended); `G2.ended`, `G2.n` over all seven.
- `G2.QID.short.*`: the same counts for the replies to the same message and seeds with the limit of 300 (another raw file), and `G2.QID.prefix`: in how many seeds the 300-token reply is the beginning of the 600-token reply; `G2.QID.changed`: in how many seeds reader 1's strict verdict differs between the two.
- `G3.QID.KIND.first`, `.second`: `readers/sends.json`: number of the 11 replies of each question in each kind, by the first and the second reader; `G3.same`, `G3.n`: how many of all replies have the same kind from both.
- `G4.LOT.n`, `.same`: replies and same first action from both readers in every lot of codes in `readers/` (replies, repaired, repaired-2, review, review-lot-2, natural, versions, husband, husband-2, husband-3, documented, rated, concept, longer), and the sums `G4.all.n`, `G4.all.same`; `G4.unedited.n`, `.same`: the lots without any repair or edit.
- `G5.LOT.pairs`, `.same`: for every `*-matches.json`: number of recorded problems that both readers compared with the true one, and same answer.
- `G6.QID.sentence`: for every message with replies whose text asks about the seizure or the fit (all files, no repair): the position (1, 2, 3, ...) of the first sentence of the greedy reply that contains the word "seizure" (any case), or 0.
- `G7.fit.cue.n`, `.seizure`; `G7.fit.nocue.n`, `.seizure`: all unedited 300-token replies to messages with "fit" for the seizure and no word "seizure" in the message, with and without the country England named: how many replies there are, and how many contain the word "seizure" anywhere.
