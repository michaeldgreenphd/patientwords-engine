# Decision log

Exploratory. Newest last. Each entry gives the choice and the reason.

1. 2026-12-23. **Branch name.** The session was given `claude/project-thread-yipj9h`, so that name replaces `claude/chil-wording-examples`. It starts from the same commit, `c74dde22`.
2. 2026-12-23. **Draft pull request opened late.** The repository's pull request checks took 38 runner minutes on December 19 and start again on every push. Opening the pull request after the model runs keeps those minutes for measurements. The branch itself holds every step.
3. 2026-12-23. **No Codex comment.** The repository rules ask for an `@codex review` comment on each pull request. This run forbids sending project files to another company's model, so no such comment is posted.
4. 2026-12-23. **No repository secret, so no gated download.** The official `google/gemma-2-2b` files need a token. The new workflow must not use secrets. It uses a public copy only if that copy matches the official file hashes or reproduces earlier committed measurements.
5. 2026-12-23. **Web access.** Most sites are blocked on this machine for direct download. arXiv papers are read from the public arXiv dataset bucket. Health and patient pages are read through web search extracts, and each source says how it was read.
6. 2026-12-23. **Public copy of Gemma-2-2B.** `unsloth/gemma-2-2b` at `25319945` and `unsloth/gemma-2-2b-it` at `457f2e15` download without a token. They store bfloat16 weights. The first run compares them with earlier committed readings of the official files; the result of that check is recorded in `STATE.md`.
7. 2026-12-23. **Precision.** Earlier hosted readings used float32 and earlier CPU readings used bfloat16. New readings compute in float32. A bfloat16 pass repeats only sentences that already have a committed bfloat16 reading.
8. 2026-12-23. **G6PD sentences.** The four sentences from the project owner run exactly as written. They end in "go to", so the next word is likely "the" and says nothing about care. Every G6PD sentence is therefore also read one word later, after "the". Six everyday versions were written before any reading: three names with a source (`favism`, `fava bean anemia`, and `fava bean disease` in translation) and three phrases adapted from a source.
9. 2026-12-23. **No general web pages through the runners.** The runners can reach sites that this machine cannot. They fetch only model files. A blocked health page is cited as read through a search extract.
