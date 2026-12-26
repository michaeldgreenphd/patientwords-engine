# Handover to the lead thread

Sixth version, 2026-12-26, 00:39 UTC. It is written for the paper of 26 December, 00:19 UTC (version 1798244341-7202), which was made after the fifth version. Exploratory: every reading and every verdict here comes from instances of one language model. No clinician and no other person has checked them.

**Short answer.** The paper holds with limits, and we know of no wrong number in the newest version. Of the ten fixes of the fifth version five are done, four are done in part, and one is open. After it we compared the version of 25 December, 22:33 UTC: 166 changed sentences, captions and rows, no wrong number, and fourteen places that read as untrue or could mislead. The lead thread has taken all fourteen texts, two of them in other words. The strongest objection of all mock reviewers stands: no person has judged a reply. The clinicians' round (72 replies) can answer a part of it.

This file holds no manuscript text. The exact texts are in the project's private folder, `/mnt/project-files/independent_check/`, under `version_25_dec_22_33/` (newest) and `version_23_02/`. File names are those of the LaTeX source; `S:` is `supplement_body.tex`.

## Nine points that are still open, most important first

| | What is open | Where | Smallest change | Who | Evidence |
|---|---|---|---|---|---|
| 1 | The prescribed ethics sentence. | red gap, `closing.tex:16` | One of the three sentences of the call, when the ethics office has answered. | Michael | `submission_drafts/IRB.md` |
| 2 | What an author has checked. The statement on AI use says openly that no author made these checks. It leaves out some uses: the archive, the raters' page, the mock reviews, the writers of 812 pairs. | red gap, `ai_use.tex:6` | Do some of the nine proposed checks, then fill the gap, or use the complete draft (35 gaps for an author, 14 of them for checks or approvals that no file shows). | Michael | `submission_drafts/AI_USE.md`, sections 1, 2 and 5 |
| 3 | Who approved the texts for the clinicians, and when. | red gap, `ai_use.tex:20` | A name and a date. | Michael | `submission_drafts/CHECKLIST.md`, rows 48, 55, 56 |
| 4 | The licence, and where the data will be. | red gap, `closing.tex:8` | One sentence. Our proposal: MIT for the code, CC BY 4.0 for the data made in this study. | Michael | `package/REMOVED.md`, point 9 |
| 5 | The clinicians' ratings. Page 10 is full to its last line, and one more line runs onto page 11 in our test build. | red gaps on pages 4, 8 and 9 | Move Figure 3 to the supplement, or cut elsewhere, before the ratings come in. | Michael | `submission_drafts/CHECKLIST.md`, row 6 |
| 6 | Names of models: the Codex model, the Gemini model of November, the smaller Claude model of three later readings, the writer of the messages about eight emergencies. | `ai_use.tex`; S:294 | Four names. | Michael | `submission_drafts/AI_USE.md`, section 1, point 3 |
| 7 | Eleven places say "this project" or "the same project", which can show a reviewer whose earlier work it is. | `setup.tex:7` and ten places in the supplement | "An existing collection of pairs, included in the archive." | anyone who edits the text | `submission_drafts/BLIND_VS_ARXIV.md` |
| 8 | Three entries of the reference list are too thin, and four lack page numbers. | `refs.bib:8, 12, 16, 23, 33, 57, 78` | The page numbers stand on the private page. The three thin entries need a look at their pages. We could not open the first. | anyone who edits the text | `citations/` in the private folder |
| 9 | Two wordings: the abstract keeps the word "only" for the edit inside the model, and S13 gives 79 and 12 without the 12 and 8 of the pairs that nobody picked for a change. | `concept_abstract.tex`; S13 | One word, and one half sentence. | anyone who edits the text | `VERDICTS.md`, rows on the edit and on the 887 pairs |

## The ten fixes of the fifth version

- **Done:** 2 (three sentences on AI use), 5 (four close papers), 7 (later readings beside the count that moves most), 8 (the instructions were found and are printed), 9 (older sources of two tools).
- **Done in part:** 1 (the sentence on public models is right, the prescribed sentence is missing), 3 (point 2 above), 4 (the interviews are cited, licence and place are missing), 6 (the reader model is named, one writer is not).
- **Open:** 10 (point 8 above).
- One of our texts was declined because Michael had asked for the sentence that it cut.

## The anonymous archive

It was built again for the newest version, because three new counts and two table texts came in. File: `package/code_and_data.zip`, 24,552,587 bytes, SHA-256 `5c2a8952ef8f79f6355ce2287fd99a37c4a90dc4f2ca6946136cc79a29208a02`. In an empty folder without a network, 1,416 numbers, 38 tables, 382 lines of the claims table and 141 further results came out as printed. An older archive (SHA-256 beginning `be918dfe`) belongs to the version of 25 December, 22:33 UTC.

## For Michael, not for the lead thread to settle

The ethics sentence, what the authors themselves have checked, Figure 3 and the files behind its trace, whether an example leaves the paper after the clinicians' vote, the licence, and the titles of two pull requests. They stand with the reasons and dates on the [private page](https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq).
