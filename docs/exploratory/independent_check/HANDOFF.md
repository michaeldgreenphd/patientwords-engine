# Handover to the lead thread

Fourth version, 2026-12-25, 00:20 UTC. It replaces the one of 24 December, 21:37 UTC, whose points are worked in, and is written for the paper of 24 December, 23:02 UTC (version 1798153299-e617). Exploratory: every reading and every verdict here comes from instances of one language model. No clinician and no other person has checked them.

**Short answer.** The paper holds with limits, and we know of no wrong number in the newest version. What is open now lies mostly in the end sections, where a gap can end the review early, and with Michael. Of 31 points that two earlier checks had raised, 28 are solved. The strongest objection of all mock reviewers stands: no person has judged a reply. Only the clinicians' round can answer it.

This file holds no manuscript text. **The exact old and new texts are in the project's private folder**, `/mnt/project-files/independent_check/version_23_02/replacements_v7.md` (for a program: `replacements_v7.json` and `apply7.py`), under the text numbers in the table. In our test build with all sixteen texts the content still ends on the last line of page 10. File names are those of the LaTeX source; `S:` is `supplement_body.tex`.

## Ten fixes, most important first

| | What is open | Where | Smallest change | Evidence |
|---|---|---|---|---|
| 1 | The prescribed ethics sentence is missing. Only Michael can choose it. The sentence after it calls all models public; the data section says that not all seven assistants are. | `closing.tex:10, 13` | Text 6 now. The sentence itself when the ethics office has answered. | `submission_drafts/IRB.md` |
| 2 | Three sentences of the statement on AI use say more than the files show so far. Each speaks of something that a person still has to do or to confirm. | `ai_use.tex:1, 8, 17` | Texts 7 to 9. | `submission_drafts/AI_USE.md`, section 1 |
| 3 | The call asks how the authors checked the output of each tool. The statement does not say it yet, and the note about this is hidden in the copy for reviewers. Several uses and the names of four models are missing. | `ai_use.tex` | Text 10 now. A complete statement with 35 gaps for the authors is ready (`ai_use_draft.tex`). | the same file, sections 2 to 4 |
| 4 | The data section does not cite the public interviews behind 324 of the 887 pairs, names no licence and does not say where the data will be. | `closing.tex:2, 5` | Texts 4 and 5, one of them a visible gap. | S:595; README of the archive, part 10 |
| 5 | A published test that speaks against our repair is not cited. In mental-health chats a slang dictionary in the prompt raised the share of right risk levels only from 66 to 68 percent (p = .38). | `repairs.tex:26` | Text 3. Text 3b makes the room. | Mehta and Mehta 2026, [doi:10.1145/3805689.3806522](https://doi.org/10.1145/3805689.3806522), Table 2 |
| 6 | The main text does not name the model that read every reply. Supplement S7 does not name the model that wrote its messages. The call asks for tool and version. | `setup.tex:4`, S:256, S:264 | Texts 1, 11 and 11b. | `data/advice/gen_oxalpha_term_20260823T181425Z.report.json`; `data/advice/rewrite_colloquial_v2_20261107T231002Z.report.json` |
| 7 | One count in Section 4 stands without its later readings, unlike the others that move (6 of 11, later 7 to 10). | `advice.tex:25` | Text 2. | S:582 |
| 8 | The full instructions to the two main readers were not saved. Only the README of the archive says so. | S:68 | Text 14. | README of the archive, parts 1 and 5 |
| 9 | Two tools are credited to later papers, and the average behind one of them is taken over other texts. We have opened the first papers, so the note beside the sentence can go. | S:322, S:332 | Texts 12 and 13, four reference lines. | Belrose et al. 2023, p. 2; `citations/` in the private folder |
| 10 | Three reference entries are not settled: the authors of the survey page and of one workshop paper, and the new title of one preprint. | `refs.bib:23, 57, 78` | Look at the three pages once more before the submission. We could not open the first. | `citations/` in the private folder |

## For Michael, not for you to settle

The ethics sentence, what the authors themselves have checked, Figure 3 and the files behind its trace, whether an example leaves the paper after the clinicians' vote, the licence, and the titles of two pull requests. They stand with the reasons and dates on the [private page](https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq).

## Two corrections of our own points

- On the convulsion you were right. In all 33 everyday replies a doctor or medical help is mentioned, and 17 say now. "Less urgent" is the right strength.
- Text 15 of our last list is withdrawn. Your private rule file does ask for a positive push.

## Your next version

If you save another version before 26 December, 14:00 UTC, write its time into your `STATE.md`. We then check what changed and build the anonymous package again. No number has changed since the package of 24 December, so it fits the version of 23:02 UTC.
