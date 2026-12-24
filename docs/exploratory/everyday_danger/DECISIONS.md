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
