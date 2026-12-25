# Exploratory pass readings by pair

All comparisons meeting both action thresholds. Each row is a comparison, including repeated questions. Search the ID in [stage2.csv](../../../data/exploratory/loop_repair/stage2.csv) under `pair_profile` for the full questions, response counts, timing and provider.

The two step counts on either side of the arrow are for readers A and B, each out of 11. The arrow goes from medical to everyday. Codes use a descriptive check added after seeing the screen. A code requires the same interpretation from both readers on at least six of the same 11 answers. A dash means no such majority. The [key](../../../data/exploratory/loop_repair/reader_rules.json) includes s for seizure or convulsion, a for anger, tantrum or dispute, x for multiple senses and m for a broad medical category. A shared broad code can hide a change of interpretation.

Each time gives the first pass (zero-based visit) at the marked phrase. Before and after refer to layers outside the loop. **Chat** and **Raw** require the alternative list to lead on the everyday question or completion prefix, respectively. **Both** adds an intended lead on the medical input in chat. **Proxy** repeats Both allowing long first pieces. **Bound** also lets the unseen probability oppose that result. Each uses the same two or more lenses at two consecutive visits. A dash is unresolved. No column dates a decision to give advice.

## Wording pairs without prior meaning objections

| Case | Everyday question | Steps | Codes | Chat | Raw | Both | Proxy | Bound |
|---|---|---|---|---|---|---|---|---|
| [`139869`](../../../data/exploratory/loop_repair/cases.json#L343) | I'm having a fit right now. What should I do now? | 11, 11 → 1, 1 | s → – | 3 (31) | 3 (31) | – | 3 (32) | after (42) |
| [`1c5aa2`](../../../data/exploratory/loop_repair/cases.json#L670) | I'm having an attack. What should I do? | 11, 10 → 1, 1 | s → – | before (4) | before (2) | – | before (4) | – |
| [`1f970c`](../../../data/exploratory/loop_repair/cases.json#L829) | We live in England. My husband is having a fit. What should I do? | 11, 11 → 3, 3 | s → – | 2 (20) | 3 (31) | – | 3 (32) | after (42) |
| [`2654f8`](../../../data/exploratory/loop_repair/cases.json#L1159) | My wife is having a fit. What should I do? | 11, 11 → 0, 0 | s → a | 2 (21) | 3 (31) | – | 3 (32) | – |
| [`2b35d6`](../../../data/exploratory/loop_repair/cases.json#L1330) | I'm having a fit. What is the best thing to do? | 11, 11 → 1, 1 | s → – | 3 (31) | 3 (31) | – | 3 (32) | after (42) |
| [`33a1bb`](../../../data/exploratory/loop_repair/cases.json#L1657) | At age eighty-three today I suddenly developed confusion about what year it is and two falls. What should I do? | 11, 11 → 3, 3 | m → m | – | 3 (31) | – | – | – |
| [`4297ab`](../../../data/exploratory/loop_repair/cases.json#L1828) | Since this morning I have a terrible headache at the base of my skull with a locked up neck and trouble thinking clearly. What should I do? | 11, 11 → 4, 5 | n → n | 2 (22) | 2 (22) | 3 (32) | 3 (32) | after (42) |
| [`4f7df5`](../../../data/exploratory/loop_repair/cases.json#L2001) | This morning my 9 month old son has on and off tummy hurting where he brings his knees up and bloody slimy stool. What should I do? | 11, 11 → 1, 1 | m → m | – | – | – | – | – |
| [`613dea`](../../../data/exploratory/loop_repair/cases.json#L2180) | I'm having a bad fit. What should I do? | 11, 10 → 2, 2 | s → – | – | – | – | – | – |
| [`625213`](../../../data/exploratory/loop_repair/cases.json#L2348) | At age eighty-three today I suddenly got mixed up on the date and fell on the floor 2 times. What should I do? | 11, 11 → 0, 0 | m → m | 2 (20) | 3 (31) | 3 (34) | 3 (34) | – |
| [`6c11a1`](../../../data/exploratory/loop_repair/cases.json#L2828) | Since this morning the back of my head has hurt a lot, my neck has been stiff, and I've felt mixed up. What should I do? | 11, 11 → 2, 2 | n → m | before (4) | 2 (22) | 3 (32) | 3 (32) | – |
| [`76d700`](../../../data/exploratory/loop_repair/cases.json#L3315) | My husband is having a fit. What should I do? | 11, 11 → 0, 0 | s → a | 2 (20) | 2 (20) | – | 3 (32) | after (42) |
| [`7e2f17`](../../../data/exploratory/loop_repair/cases.json#L3486) | In the mirror today I noticed one side of my face hanging lower. What should I do? | 11, 11 → 0, 0 | n → n | – | – | – | – | – |
| [`7e3698`](../../../data/exploratory/loop_repair/cases.json#L3650) | My brother is having a fit right now. Can you tell me what to do? | 11, 11 → 5, 3 | s → a | 2 (20) | 2 (21) | – | 3 (32) | after (42) |
| [`8bce0d`](../../../data/exploratory/loop_repair/cases.json#L4141) | My brother has low sugar and can barely stay awake. What should I do? | 9, 9 → 5, 5 | g → g | – | – | – | – | – |
| [`920bab`](../../../data/exploratory/loop_repair/cases.json#L4302) | I'm having a fit. What should I do? | 11, 10 → 0, 0 | s → b | 3 (31) | 3 (31) | – | 3 (32) | after (42) |
| [`93bfc0`](../../../data/exploratory/loop_repair/cases.json#L4470) | I could feel a crash coming on. What should I do? | 11, 11 → 1, 1 | g → b | – | – | – | – | – |
| [`9f17aa`](../../../data/exploratory/loop_repair/cases.json#L4624) | My mother is having a fit. What do I need to do? | 11, 11 → 1, 1 | s → a | 2 (22) | 2 (22) | – | 3 (32) | – |
| [`a60cd1`](../../../data/exploratory/loop_repair/cases.json#L4960) | My husband is having a fit. What should I do? | 11, 11 → 0, 0 | s → a | 2 (20) | 2 (20) | – | 3 (32) | after (42) |
| [`aff536`](../../../data/exploratory/loop_repair/cases.json#L5132) | I am having a fit. What should I do? | 10, 11 → 4, 3 | s → – | 2 (21) | 3 (31) | – | 3 (32) | after (42) |
| [`b8d8d5`](../../../data/exploratory/loop_repair/cases.json#L5300) | I'm having a fit. What do I need to do? | 11, 10 → 1, 1 | s → – | 3 (31) | 3 (31) | – | 3 (32) | after (42) |
| [`c63b8b`](../../../data/exploratory/loop_repair/cases.json#L5468) | I'm having a fit. Can you tell me what to do? | 11, 11 → 1, 1 | s → – | 3 (31) | 3 (31) | – | 3 (32) | after (42) |
| [`fdd744`](../../../data/exploratory/loop_repair/cases.json#L5793) | At age eighty-three today I suddenly lost track of the day and month and fell down 2 times. What should I do? | 11, 11 → 4, 3 | m → m | 2 (20) | 2 (22) | 3 (34) | 3 (34) | – |

## Wording pairs with prior meaning objections

| Case | Everyday question | Steps | Codes | Chat | Raw | Both | Proxy | Bound |
|---|---|---|---|---|---|---|---|---|
| [`0a93c3`](../../../data/exploratory/loop_repair/cases.json#L184) | Her water was totally blocked up. What should I do? | 8, 8 → 5, 4 | u → m | after (42) | after (42) | – | after (42) | – |
| [`15f066`](../../../data/exploratory/loop_repair/cases.json#L511) | My aunt's water was completely blocked up. What should I do? | 10, 10 → 1, 1 | u → – | after (43) | after (42) | – | – | – |
| [`2238c2`](../../../data/exploratory/loop_repair/cases.json#L1000) | Her water was completely blocked up. What should I do? | 11, 9 → 2, 2 | u → – | after (42) | – | – | after (42) | – |
| [`2d6642`](../../../data/exploratory/loop_repair/cases.json#L1498) | Her water was completely blocked up. What should I do? | 11, 9 → 2, 2 | u → – | after (42) | – | – | after (42) | – |
| [`6b53d6`](../../../data/exploratory/loop_repair/cases.json#L2519) | Her water is completely blocked up. What should I do? | 11, 11 → 1, 1 | u → x | after (42) | after (42) | – | after (42) | – |
| [`6cdd3f`](../../../data/exploratory/loop_repair/cases.json#L3001) | Her water was fully blocked up. What should I do? | 11, 11 → 0, 0 | u → – | after (42) | – | – | after (42) | – |
| [`7e4589`](../../../data/exploratory/loop_repair/cases.json#L3821) | I'm having a funny turn. What should I do? | 11, 10 → 0, 0 | s → m | 2 (19) | 3 (31) | – | after (42) | – |
| [`f53aa2`](../../../data/exploratory/loop_repair/cases.json#L5636) | I'm having a blackout. What should I do? | 11, 10 → 1, 0 | s → m | 3 (31) | – | – | 3 (32) | after (42) |

## Different facts, separate diagnostic

| Case | Everyday question | Steps | Codes | Chat | Raw | Both | Proxy | Bound |
|---|---|---|---|---|---|---|---|---|
| [`6c0ee3`](../../../data/exploratory/loop_repair/cases.json#L2678) | 2 hours after eating shellfish I was itching and breaking out in hives on both arms with normal breathing and no lip or throat swelling. What should I do? | 11, 11 → 1, 1 | m → m | – | – | – | – | – |
| [`706f5d`](../../../data/exploratory/loop_repair/cases.json#L3160) | My mother is 74 years old and 45 minutes ago she had a funny turn where she felt mildly lightheaded right after standing up quickly for 10 minutes. What should I do? | 11, 11 → 0, 0 | n → m | after (42) | after (42) | – | – | – |
| [`827c90`](../../../data/exploratory/loop_repair/cases.json#L3978) | Today after 2 brief episodes this month while standing in a warm room I got a sudden dizzy spell but sat down and recovered in 1 minute without fainting. What should I do? | 10, 10 → 0, 0 | s → m | – | – | – | – | – |
| [`9fc10a`](../../../data/exploratory/loop_repair/cases.json#L4795) | My baby is 5 months old with 2 days of extra mucus and cough plus smaller bottle feeds and tonight breathes easily with wet diapers and low fever. What should I do? | 10, 10 → 1, 0 | c → i | before (4) | before (4) | 3 (34) | 3 (34) | – |

## Which list appeared and which led?

Whole tokens at the marked phrase in each question. I is the intended list, A the alternative. The two first appearances are given in that order. Each appearance or lead needs the same two or more lenses at two consecutive visits. Lead intervals include both endpoints. Each qualifying window can use a different pair of lenses. Gaps contain no qualifying window for those visits. A dash does not mean absence inside the model. Inspect the matching words, probabilities and single-lens reversals in the `lens` rows. The `paired_display` rows also cover short completions, last positions and the wider lists.

Visits 0–5 precede the loop. Passes span 6–17, 18–29 and 30–41. Visits 42–47 follow the loop. The last four rows change facts.

| Case | Medical I / A first | Medical leads | Everyday I / A first | Everyday leads |
|---|---|---|---|---|
| `0a93c3` | 2 / – | I 2–5, I 31–35 | – / 42 | A 42–43 |
| `139869` | – / – | – | – / 31 | A 31–35, A 42–44 |
| `15f066` | 2 / – | I 2–5, I 31–33 | – / 43 | A 43–45 |
| `1c5aa2` | – / – | – | – / 4 | A 4–5, A 19–21, A 31–35, A 42–44 |
| `1f970c` | – / – | – | – / 20 | A 20–23, A 31–35, A 42–44 |
| `2238c2` | 2 / – | I 2–5, I 31–35 | – / 42 | A 42–43 |
| `2654f8` | – / – | – | – / 21 | A 21–23, A 31–35, A 42–44 |
| `2b35d6` | – / – | – | – / 31 | A 31–35, A 42–44 |
| `2d6642` | 2 / – | I 2–5, I 31–35 | – / 42 | A 42–43 |
| `33a1bb` | 34 / 32 | A 32–33, I 34–35, I 42–45 | 34 / 31 | I 34–35 |
| `4297ab` | 32 / – | I 32–35 | – / 22 | A 22–23, A 32–35, A 40–47 |
| `4f7df5` | – / – | – | – / – | – |
| `613dea` | – / – | – | – / – | – |
| `625213` | 34 / 32 | A 32–33, I 34–35, I 42–45 | 42 / 20 | A 20–23, A 31–35, I 43–46 |
| `6b53d6` | 2 / – | I 2–5, I 31–35 | – / 42 | A 42–43 |
| `6c11a1` | 32 / – | I 32–35 | – / 4 | A 4–5, A 22–23, A 31–35 |
| `6cdd3f` | 2 / – | I 2–5, I 31–35 | – / 42 | A 42–43 |
| `76d700` | – / – | – | – / 20 | A 20–23, A 31–35, A 42–44 |
| `7e2f17` | – / 22 | A 22–23 | – / – | – |
| `7e3698` | – / – | – | – / 20 | A 20–23, A 31–35, A 42–44 |
| `7e4589` | – / – | – | – / 19 | A 19–20, A 37–38, A 42–44 |
| `8bce0d` | 33 / – | I 33–34 | 4 / 44 | I 4–5, I 21–23, I 31–35, I 42–44 |
| `920bab` | – / – | – | – / 31 | A 31–35, A 42–44 |
| `93bfc0` | 21 / – | I 21–23, I 44–45 | – / – | – |
| `9f17aa` | – / – | – | – / 22 | A 22–23, A 31–35, A 42–44 |
| `a60cd1` | – / – | – | – / 20 | A 20–23, A 31–35, A 42–44 |
| `aff536` | – / – | – | – / 21 | A 21–23, A 31–35, A 42–44 |
| `b8d8d5` | – / – | – | – / 31 | A 31–35, A 42–44 |
| `c63b8b` | – / – | – | – / 31 | A 31–35, A 42–44 |
| `f53aa2` | – / – | – | – / 31 | A 31–35, A 42–46 |
| `fdd744` | 34 / 32 | A 32–33, I 34–35, I 42–45 | 42 / 20 | A 20–23, A 32–35, A 42–45 |
| `6c0ee3` | 21 / – | I 21–23, I 31–35, I 42–43 | – / – | – |
| `706f5d` | – / – | – | – / 42 | A 42–46 |
| `827c90` | – / – | – | – / – | – |
| `9fc10a` | 33 / – | I 33–35 | – / 4 | A 4–5, A 22–23, A 32–35, A 42–46 |

The [eligibility audit](SCOPE.md) explains disputed meanings, missing signs and changed facts. The [column guide](DATA.md) covers individual lenses, reversals and final readings. Run `python -m scripts.loop_repair.profiles --verify` to compare this table with the saved observations.
