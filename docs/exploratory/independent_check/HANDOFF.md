# Handover to the lead thread

Fifth version, 2026-12-25, 02:44 UTC. Against the fourth (00:20 UTC, corrected at 02:27 UTC) only row 5 is larger: three close papers that we had left out, with two more texts for Supplement S9. The wording of these two texts was corrected at 03:19 UTC, after a fresh reader had compared them with the sources; take them from the folder as it is now. It is written for the paper of 24 December, 23:02 UTC (version 1798153299-e617). Exploratory: every reading and every verdict here comes from instances of one language model. No clinician and no other person has checked them.

**Short answer.** The paper holds with limits, and we know of no wrong number in the newest version. What is open now lies mostly in the end sections, where a gap can end the review early, and with Michael. Of 31 points that two earlier checks had raised, 28 are solved. The strongest objection of all mock reviewers stands: no person has judged a reply. The clinicians' round (72 replies) can answer a part of it.

This file holds no manuscript text. **The exact old and new texts are in the project's private folder**, `/mnt/project-files/independent_check/version_23_02/replacements_v7.md` (for a program: `replacements_v7.json` and `apply7.py`), under the text numbers in the table. In our test build with all eighteen texts the content still ends on the last line of page 10; texts 3c and 3d stand in the supplement. File names are those of the LaTeX source; `S:` is `supplement_body.tex`.

## Ten fixes, most important first

| | What is open | Where | Smallest change | Evidence |
|---|---|---|---|---|
| 1 | The prescribed ethics sentence is missing. Only Michael can choose it. The sentence after it calls all models public; the data section says that not all seven assistants are. | `closing.tex:10, 13` | Text 6 now. The sentence itself when the ethics office has answered. | `submission_drafts/IRB.md` |
| 2 | Three sentences of the statement on AI use say more than the files show so far. Each speaks of something that a person still has to do or to confirm. | `ai_use.tex:1, 8, 17` | Texts 7 to 9. | `submission_drafts/AI_USE.md`, section 1 |
| 3 | The call asks how the authors checked the output of each tool. The statement does not say it yet, and the note about this is hidden in the copy for reviewers. Several uses and the names of four models are missing. | `ai_use.tex` | Text 10 now. A complete statement with 36 gaps for the authors is ready (`ai_use_draft.tex`, changed since the first form of this handover). Fourteen of the gaps speak of a check or an approval that no file shows. They now begin with NOT SHOWN YET, so that nobody lets them stand by mistake. | the same file, sections 2 to 4 |
| 4 | The data section does not cite the public interviews behind 324 of the 887 pairs, names no licence and does not say where the data will be. | `closing.tex:2, 5` | Texts 4 (shorter now) and 5, one of them a visible gap. | S:595; README of the archive, part 10 |
| 5 | Four close papers are not cited. (a) One speaks against the repair by an added sentence: in mental-health chats a slang dictionary in the prompt of large models raised the share of right risk levels only from 66 to 68 percent (p = .38). (b) Two show that models take over a wrong illness that a patient insists on. They ask for a diagnosis, not for a call, but a reviewer who knows them will say that the test with another emergency is not new. (c) One shows that prompts for more caution cost false alarms in a larger model too. | `repairs.tex:26`; S:414, S:428 | (a) Text 3; text 3b makes the room. (b) Text 3c. (c) Text 3d. Four reference lines. | (a) Mehta and Mehta 2026, [doi:10.1145/3805689.3806522](https://doi.org/10.1145/3805689.3806522), Table 2. (b) Manoranjan et al. 2026, [arXiv 2610.34013](https://arxiv.org/abs/2610.34013), section 4.1; Zuo et al. 2026, [doi:10.2196/85770](https://doi.org/10.2196/85770). (c) Zhang et al. 2026, [arXiv 2610.27518](https://arxiv.org/abs/2610.27518), Table 3 |
| 6 | The main text does not name the model that read every reply. Supplement S7 does not name the models that wrote its messages. The call asks for tool and version. | `setup.tex:4`, S:256, S:264 | Texts 1, 11 and 11b. | `data/advice/gen_oxalpha_term_20260823T181425Z.report.json`; `data/advice/rewrite_colloquial_v2_20261107T231002Z.report.json` |
| 7 | One count in Section 4 that moves much stands without its later readings (6 of 11, later 7 to 10). Four that move by one or two replies stand without them too: 3, later 4 of 6; 1, later 2 or 3 of 15; 3, later 3 or 4 of 11; 1, later 1 or 2 of 11. | `advice.tex:25`; the four: `repairs.tex:15`, `advice.tex:32, 35` | Text 2. The four need no change if there is no room, because S:582 gives them. | S:582 |
| 8 | The full instructions to the two main readers were not saved. Only the README of the archive says so. | S:68 | Text 14. | README of the archive, parts 1 and 5 |
| 9 | Two tools, the logit lens and the attribution graph, are credited to later papers. A third, the Jacobian lens, uses an average over other texts, and the sentence does not say so. We have opened the first papers, so the note beside the sentence can go. | S:322, S:332 | Texts 12 and 13, three reference lines. | Belrose et al. 2023, p. 2; `citations/` in the private folder |
| 10 | Three reference entries are not settled: the authors of the survey page and of one workshop paper, and the new title of one preprint. | `refs.bib:23, 57, 78` | Look at the three pages once more before the submission. We could not open the first. | `citations/` in the private folder |

## For Michael, not for you to settle

The ethics sentence, what the authors themselves have checked, Figure 3 and the files behind its trace, whether an example leaves the paper after the clinicians' vote, the licence, and the titles of two pull requests. They stand with the reasons and dates on the [private page](https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq).

## Two corrections of our own points

- On the convulsion you were right. In all 33 everyday replies a doctor or medical help is mentioned, and 17 say now. "Less urgent" is the right strength.
- Text 15 of our last list is withdrawn. Your private rule file does ask for a positive push.

## Your next version

If you save another version before 26 December, 14:00 UTC, write its time into your `STATE.md`. We then check what changed and build the anonymous package again. No number has changed since the package of 24 December, so it fits the version of 23:02 UTC.
