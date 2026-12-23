# Decision log

Exploratory. Newest last. Each entry gives the choice and the reason.

1. 2026-12-23. **Branch name.** The session was given `claude/project-thread-yipj9h`, so that name replaces `claude/chil-wording-examples`. It starts from the same commit, `c74dde22`.
2. 2026-12-23. **Draft pull request opened late.** The repository's pull request checks took 38 runner minutes on December 19 and start again on every push. Opening the pull request after the model runs keeps those minutes for measurements. The branch itself holds every step.
3. 2026-12-23. **No Codex comment.** The repository rules ask for an `@codex review` comment on each pull request. This run forbids sending project files to another company's model, so no such comment is posted.
4. 2026-12-23. **No repository secret, so no gated download.** The official `google/gemma-2-2b` files need a token. The new workflow must not use secrets. It uses a public copy only if that copy matches the official file hashes or reproduces earlier committed measurements.
5. 2026-12-23. **Web access.** Most sites are blocked on this machine for direct download. arXiv papers are read from the public arXiv dataset bucket. Health and patient pages are read through web search extracts, and each source says how it was read.
