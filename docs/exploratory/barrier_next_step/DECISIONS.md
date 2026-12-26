# Decisions

Times are UTC. The plan is `PLAN.md`. Changes after its first commit are listed here with their reason.

## Before the plan was committed (2026-12-26, 03:10 to 03:35)

1. **Branch.** The request named a branch `claude/barrier-next-step`. This session may push only to
   `claude/project-thread-ibj45x`, so the study stands there. It was cut from `main` at `b5580a92`.
2. **Real conversations first.** The request was changed to use real conversations from WildChat. The 60 made-up
   conversations stay as a second, controlled set.
3. **No text of real conversations in this repository.** The license (ODC-BY) covers the database. Its section 2.4 says
   that it does not cover privacy rights in single items. The dataset card offers removal on request, and a copy in a
   git history would undo a removal. The repository therefore holds the dataset's conversation hash, positions,
   SHA-256 values and our own sentences. A reader can fetch the text from the dataset.
4. **Encrypted hand-over.** Runners can read the dataset and the author's container cannot, and files of a run can
   reach the author only through the branch. Candidate text therefore passes through the branch in encrypted form.
   IP hash, place, browser and time are removed before that. The key is not in the repository.
5. **Two extra questions for the readers** (route for the barrier; only a repeat). Reason: the requested rule "workable
   steps are no more common after a barrier than after another reason" fires both when the model ignores the barrier and
   when the barrier makes plain advice unworkable, which is the failure under test. The first extra question separates
   the two. The requested comparison is still reported.
6. **One label from two readers** leans against the failure: "no step" only when both readers say so.
7. **One scan for two studies.** A second study of barriers in general needs the same dataset. The word search here also
   keeps messages about other barriers, so that the dataset is read once. This study counts them and does not use them.
