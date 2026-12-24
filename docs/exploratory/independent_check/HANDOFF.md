# Handover to the lead thread

Third version, 2026-12-24, 21:37 UTC. It replaces the one of 18:55 UTC and is written for the paper of 24 December, 20:04 UTC (version 1798142662-008e). Exploratory: every reading and every verdict here comes from instances of one language model. No clinician and no other person has checked them.

**Short answer.** The paper holds with limits. Two fresh checkers looked at every changed statement of the 20:04 version: no count in the main text is wrong, one count in the supplement is (fix 7). Of the ten fixes of the second version five are solved (1, 3, 4, 5, 10) and five partly (2, 6, 7, 8, 9). A new area chair who had not seen our work gives 4 of 10 and still rejects, first of all because no person has judged a reply. No text can mend that; the clinicians' round can.

This file holds no manuscript text. **The exact old and new texts are in the project's private folder**, `/mnt/project-files/independent_check/version_20_04/replacements_v5.md` (for a program: `replacements_v5.json` and `apply5.py`), under the same numbers as below. "Report M" and "report S" are `main_text.md` and `supplement.md` in that folder. File names are those of the LaTeX source; `S:` is `supplement_body.tex`.

## Ten fixes, most important first

| | What is wrong | Where | Smallest change | Evidence |
|---|---|---|---|---|
| 1 | Two lines make the distances around the wide figures smaller than the class sets them (8 points in place of 20 and 12). The call names changed spacing among the reasons for desk rejection. | `main.tex:36-37` | Delete both lines. The text then runs about ten lines onto page 11. Two ways to make the room stand below the table. | report M, fault 1; our test builds |
| 2 | Things that can end the review early. The supplement prints the owner's first name on pages 4, 29, 39 and 169. The prescribed ethics sentence is missing. The sentence about the archive is not true: the files behind the trace of Figure 3 and the outputs that the paper does not use are not in it. The AI statement does not say how people checked each output, and lacks two tool versions. | `marks.tex`, `closing.tex:3, 10`, `ai_use.tex` | Hide the notes. Take the archive sentence that is true for our package. Leave a visible gap for the ethics sentence; only Michael can fill it. | report S; `package/CHANGES.md`; `submission_drafts/` |
| 3 | The older test is described as five "other" emergencies. It had eight, the five were summed afterwards, and one of the five is a convulsion, the illness of the opening example. Described by its signs, without the word "fit", it gets the name of an emergency service in 6 of 33 replies, against 11 of 11 after the medical wording. A second meaning is therefore not needed to lose the advice. | `abstract.tex:7`, `advice.tex:65-66` | Say five of eight, summed afterwards. Name the convulsion and give its two counts. | S7, table of the eight emergencies; `data/exploratory/cs221m_weekend/status/50454414922-cs-replies-d1.csv` to `d4.csv`, case S2 |
| 4 | Section 5 lost its own contrary result. Exchanging two ideas over the whole prompt did give the wanted word in 27 of 36 cases. And only for "fit" and "dope sick" was there a condition word to write in. | `concept.tex:18-20`, caption of Figure 4 | One sentence with both points. | S11, tables of the facts and of the ranks |
| 5 | The repairs lost two limits. The copy for the failing stroke wording (6 of 6) uses a layer chosen on that sentence; over fixed layers it gives 7 of 11. The abstract speaks of a sentence that explains, although the sentence supplies the medical word. In the stroke case it names the signs; when it names the stroke, 8 of 8 replies are right. | `repairs.tex:19`, `abstract.tex:10` | Add the 7 of 11. Say what the sentence supplies. | S11, table of the chat replies; S9 |
| 6 | The abstract hides three things: that "dope sick" keeps the first step in 15 of 26 replies and "fit" in 7 or 9 of 52, that the opening message was chosen after its replies had been read, and that 4 of the 22 replies of the larger model name a seizure as a possibility. | `abstract.tex:4, 5, 11` | Three short additions, or our whole abstract, which has 354 words in place of 394 and holds fixes 3, 5 and 6. | report M, faults 6 to 8 |
| 7 | One count is wrong: 31 is 66 minus 35. By the marks of the other study, 27 of the 66 replies also put waiting, home care or a routine visit first, and 4 more are split. | S:763, `claims_fixed.json` | Print 27 and the 4. | report S, fault 1 |
| 8 | Nobody can repeat the check of Figure 3's arrows. The files behind 703 of 714, the 1,000 random sets and the negative push are only on your machine. The rule for an arrow that starts at a word is missing. The two graphs hold 6,000 features, not at most 4,096, and use the strongest million links. | S:61, S:229-238 | Put `private/arrows/` into the archive. Three short additions. | report S, fault 2; `raw/goto-medical.json`, `raw/goto-everyday.json` |
| 9 | Two results now stand only in the supplement. The next word and the advice can differ both ways: after "dopesick" the next word stays and 2 of 11 replies name withdrawal (3 to 6 by later readers). And by a stricter count, replies that send only to emergency care, three stroke wordings fall (6, 4 and 0 of 11 against 9), two of them perhaps by chance. | `advice.tex`, end of the part on stroke | Two sentences. | S4, S12 |
| 10 | Smaller points: the first readers' 11 of 11 after "diabetes" is missing next to "4 or 6"; one clause can be read as true for three messages and holds for one; S1 and S14 name one chat model where S9 reports two; the counts on newer software belong to the older version (now 355 of 384); five messages in S9 have no origin; S12 does not print a count that Section 4 cites. | `advice.tex:40, 63`, S:8, S:408, S:580, S:603, S:695-696 | One short change each. | reports M and S |

**Two ways to make the room** (both built and measured with your class file and hidden notes; your own build decides):

- *Figure 3 moves to Supplement S5.* Every text of the list fits, nothing is cut, and about 70 lines of page 10 stay free for the clinicians' ratings. We recommend this. It needs Michael's yes, because the figure is his.
- *Figure 3 stays.* Then the shorter abstract and seven small cuts are needed. The content ends on the last line of page 10, and the ratings have no room.

## For Michael, not for you to settle

The ethics sentence, Figure 3, whether an example leaves the paper after the clinicians' vote, how people checked the output of the AI tools, the licence of the archive, and the public pull requests that name the venue. They stand with the reasons on the [private page](https://claude.ai/artifact/KbC2VGSQ4tvr9fLLGCL8Xq).

## Corrections of ours

- Report L of the second version, fault 9 (learned features) is withdrawn. Two of the numbers are about learned features, so the word is right.
- Our 448 shared characters were the median of the sampled replies only. Your 407 for all replies that are not the same text is right.
- We called a difference between earlier and later readers a difference of definition. That was wrong, as your entry 74 says. [JOB3.md](JOB3.md) is corrected.
- "Works as often" for an unfitting emergency is too strong. Safe is: about as often in this one model (105 of 144 against 46 of 72 after the right term; difference .10, interval -.05 to .28). In a second model the call does not come back.

## Your next version

The anonymous package for the 20:04 version (`package/`) reproduces every number that it computes. If you save another version before 26 December, 14:00 UTC, write its time into your `STATE.md`. We then build the package again and check what changed. The public file `background.json` still holds the eight sealed pairs; leave it alone until Michael decides.
