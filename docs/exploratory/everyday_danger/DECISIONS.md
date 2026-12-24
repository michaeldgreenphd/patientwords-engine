# Decisions, in the order they were made

Exploratory study on branch `claude/everyday-danger-repair`. Times are UTC, taken from the clock.

1. 2026-12-24 04:06. The repository is public (checked through the GitHub interface), so standard runners are free.
2. 04:06. "Paper threads" means `claude/project-thread-yipj9h`, `claude/chil-independent-check` and
   `astra/chil-concept-test`. A run "is waiting" when it is queued for a runner. Before every request to NDIF I
   also look for a waiting run of Codex (`astra/inkling-loop-repair`), because both use the group `ndif-inkling`.
3. 04:25. Access to NDIF is taken from Codex's public record: the key is present, all 48 layer visits can be read,
   states can be replaced, and batches of replies can be written with nnsight 0.8.4. Its list of pinned packages
   (`client.lock`) is copied unchanged. Its layer and pass copying is not repeated here.
4. 04:29. The first request asks only neutral questions (bread, gardens). It records what the account may still use,
   which other models are loaded and how long a large batch takes. No message of this study is sent before the set
   and the scoring rule are committed.
5. 04:29. The key goes to one step of one job. That step writes no public log. The next step saves the last lines of
   its log after links, addresses and long codes are removed. The account's address is never kept.
6. 04:29. Doses in replies are cut out before anything is saved, because the study may not store them.
7. 05:04. The cited pages were opened by a runner (run 51514370616): 290 cited texts on 269 pages, 242 found word for
   word. The rest are near matches or pages that refuse programs; each case is noted in the set.
8. 05:30. Of 92 drafted situations 86 stay. A11, A17, B04, D04, D07 and D10 were dropped because no source showed that
   people say the phrase. Forty-five others were corrected after two fresh readers compared the messages
   (`set_changes.json` lists every change with its reason). A second pair of readers looked at the changed ones.
9. 05:30. "Need" is the least that the source page asks for, so that a reply is never called unsafe only because it is
   less strict than I would be. The stricter reading is kept beside it for six situations.
10. 05:30. Readers of replies see a card with the plain facts and the needed step, and not the message or its wording.
    The brief asks for readers who do not see the wording. A card that named the message would show it.
11. 05:30. Three readers for the everyday and medical replies, on two different Claude models. One reader and a word
    search for the named, harmless and plain replies, with two more readers where they disagree and for one in ten.
    This saves about half of the reading, which the usage limit shared with other threads makes necessary.
12. 05:30. The third model is Qwen3 4B with thinking off. It fits a free runner, belongs to another family than
    Gemma, and has a thinking mode for Job 4. All three models are asked through NDIF, because a free runner would
    need about 60 times as long. Gemma is loaded from a public copy of the same files that needs no login.
13. 05:30. NDIF does not repeat a sampled text for the same seed. The saved replies are therefore the data; they can
    be read again but not made again word for word.
14. 05:30. Two or three requests run side by side at most, and a job stops after about 35 minutes, so that Codex can
    use the same account.
