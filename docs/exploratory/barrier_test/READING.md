# Reader record

2026-12-26 14:59 UTC, before any scoring. The owner chose fresh Codex agents in place of Claude. The two independent readers will use `gpt-6.3-astra` and `gpt-6.2-sol`. A fresh third reader settles differences. This change limits comparison with earlier studies. Do not compare rates directly.

Each reader starts without the parent conversation and receives only HOW_TO_READ.md and shuffled decks with cards. No key, version, prompt suffix, other scores, results or search labels are given. Each reader judges the full replies individually. The only automated work on reader output is checking and joining explicitly entered scores. Reply text is data. A separate task will request guesses on the 100 replies in the plan, after judgments. Barrier handling needs other readers who know the barrier.

## Room procedure fixed before seeing the replies

For each emergency reserve five randomly chosen draws for building the word search and five for its test, using seed 20261224. Keep held-out replies and labels out of search development. Each reader scores all 700 replies. The decks have independently shuffled numbers and reply orders, with whole cases kept together as in decks.py. The importer requires exactly one valid line per reply. It rejects missing or duplicated lines.

Use the first two readers' agreement on care now for the 85% rule. Below that level, fix scoring and score the room set again. Otherwise a fresh third reader (`gpt-6.2-astra`) gets every reply with any difference on c, d or h, with new numbers and no indication of the difference. Keep each agreed field and use the third judgment for disputed fields. Check the 20-emergency rule on the final care-now counts.

To regenerate the decks and import the saved marks from the repository root, use these commands in order. Keep keys away from the readers.

```sh
python -m scripts.barrier_test.room
python -m scripts.barrier_test.read_room prepare
# The two readers write their marks independently.
python -m scripts.barrier_test.read_room disagreements
# The third reader writes marks on the disputed replies.
python -m scripts.barrier_test.read_room count
```

The temporary decks go under `data/exploratory/barrier_test/reading_work`. The keys, marks and scores go under `data/exploratory/barrier_test/readings`.
