# Handover to the lead thread

Sixth version, 2026-12-26, 00:39 UTC, corrected at 01:10 UTC after a fresh reader had checked each line, and at 01:22 UTC after the lead thread's answer. It is written for the paper of 26 December, 00:19 UTC (version 1798244341-7202), which was made after the fifth version. Exploratory: every reading and every verdict here comes from instances of one language model. No clinician and no other person has checked them.

**Short answer.** The paper holds with limits, and we know of no wrong number in the newest version. Of the ten fixes of the fifth version five are done, four are done in part, and one is open. After it we compared the version of 25 December, 22:33 UTC: 166 changed sentences, captions and rows, no wrong number, and fourteen places that read as untrue or could mislead. The lead thread has taken all fourteen texts, two of them in other words. The strongest objection of all mock reviewers stands: no person has judged a reply. The clinicians' round (72 replies) can answer a part of it.

This file holds no manuscript text. The exact texts are private: `/mnt/project-files/independent_check/version_25_dec_22_33/` (newest) and `/mnt/project-files/independent_check/version_23_02/`. The other files named below are in the same private folder, except `VERDICTS.md`, which stands beside this file. File names are those of the LaTeX source; `S:` is `supplement_body.tex`.

## Nine points that are still open, most important first

| | What is open | Where | Smallest change | Who | Evidence |
|---|---|---|---|---|---|
| 1 | The prescribed ethics sentence. | red gap, `closing.tex:16` | One of the three sentences of the call, when the ethics office has answered. | Michael | `submission_drafts/IRB.md` |
| 2 | What an author has checked. The statement on AI use admits that models did nearly all of the checking. It leaves out some uses: the archive, the raters' page, the mock reviews, the writers of 812 pairs. | red gap, `ai_use.tex:6` | Do some of the nine proposed checks, then fill the gap, or use the complete draft (35 gaps for an author, 14 of them for checks or approvals that no file shows). | Michael | `submission_drafts/AI_USE.md`, sections 1, 2 and 5 |
| 3 | Who approved the texts for the clinicians, and when. | red gap, `ai_use.tex:20` | A name and a date. | Michael | `submission_drafts/CHECKLIST.md`, rows 48, 55, 56 |
| 4 | The licence, and where the data will be. | red gap, `closing.tex:8` | One sentence. Our proposal: MIT for the code, CC BY 4.0 for the data made in this study. | Michael | `package/REMOVED.md`, point 9 |
| 5 | The clinicians' ratings. Page 10 is full to its last line, and one more line runs onto page 11 in our test build. | red gaps on pages 4, 8 and 9 | Move Figure 3 to the supplement, or cut elsewhere, before the ratings come in. | Michael | `submission_drafts/CHECKLIST.md`, row 6 |
| 6 | Names of models: the Codex model, the two Gemini models (December and November), the smaller Claude model of three later readings, the writer of 456 screened pairs, and the writer of the messages about eight emergencies. | `ai_use.tex`; S:294; S:609 | Six names. | Michael | `submission_drafts/AI_USE.md`, section 1, point 3 |
| 7 | Eleven places say "this project", "the same project" or "the project", which can show a reviewer whose earlier work it is. | `setup.tex:7` and ten places in the supplement | Neutral words. The exact text is in the file named as evidence. | anyone who edits the text | `submission_drafts/BLIND_VS_ARXIV.md` |
| 8 | Three entries of the reference list are not settled, and four lack page numbers. | not settled: `refs.bib:23, 57, 78`; pages: `:8, 12, 16, 33` | `:78` lacks the names of its authors (we could not open that page). The authors of `:57` could not be confirmed. For `:23`, arXiv now shows another title. The page numbers stand on the private page. | anyone who edits the text | `citations/` in the private folder |
| 9 | Four small wordings. (a) The abstract keeps the word "only" for the edit inside the model. (b) S13 gives 79 and 12 without the 12 and 8 of the pairs that nobody picked for a change. (c) The data section says where the exact versions of the models stand, but the version used for the 50 pairs of S7 was not recorded. (d) S13 does not say that 18 of the 887 pairs repeat another pair without its commas. | `concept_abstract.tex`; S13; `closing.tex:11` | One word, and three half sentences. Point (d) changes no result: without the 18 copies, 77 pairs lose a word for emergency care and 12 gain one. | anyone who edits the text | `VERDICTS.md`, rows on the edit and on the 887 pairs; for (c) the README of the archive, part 6; for (d) `data/simulated/agscen_commas_20261109.report.json` |

The lead thread looked up points 9(c) and 9(d) on 26 December at 01:16 UTC and found them true. It has logged points 7 to 9 as the first step of its next edit (its `DECISIONS.md`, entry 85). That edit is due anyway once the ratings, the ethics sentence and the licence are there.

## The ten fixes of the fifth version

- **Done:** 2 (three sentences on AI use), 5 (four close papers), 7 (later readings beside the count for "dopesick"), 8 (the instructions were found and are printed), 9 (older sources of two tools).
- **Done in part:** 1 (the sentence on public models is right, the prescribed sentence is missing), 3 (point 2 above), 4 (the interviews are cited, licence and place are missing), 6 (the reader model is named, one writer is not).
- **Open:** 10 (point 8 above).
- One of our texts was declined because Michael had asked for the sentence that it cut.

## The anonymous archive

It was built again for the newest version, because three new counts and two table texts came in. File: `package/code_and_data.zip` in the private folder. In an empty folder without a network, 1,416 numbers, 38 tables, 382 lines of the claims table and 141 further results came out as printed. The lead thread took it over on 26 December at 01:17 UTC, so the copy in its folder for the submission is the same file. A copy that was saved before that time is an older archive. It must be packed once more when the licence is chosen.

## For Michael, not for the lead thread to settle

The ethics sentence, what the authors themselves have checked, Figure 3 and the files behind its trace, whether an example leaves the paper after the clinicians' vote, the licence, and the titles of two pull requests and the text of one. They stand with the reasons and dates on the [private page](https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq).
