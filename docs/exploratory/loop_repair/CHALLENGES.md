# Could simpler explanations account for this? · exploratory

After both readers finished and the workflow closed, two new agents reviewed the evidence independently. One challenged the timing and carrier. The other challenged the meaning of an action score, the framing and the alarm rule. They saw study results and could inspect the archive. Neither scored the replies. The checks below use existing observations. The additional tests were suggested with knowledge of the results. No test changes the original decisions.

## What I checked first

- **More pieces or rarer words.** Compare the differing token intervals and the external frequency of the least common word and the mean over words. Count every direction of the difference. Keep the [limits of the frequency proxy](BASELINES.md).
- **Multiple meanings and sentence endings.** Check the 18 previously collected contexts for the same word. Match pairs that have the same two chat questions but different completion cues. Each shared question has just one set of replies.
- **Early readout quality.** On 12 ordinary facts compare each lens with the generated first token at the last position. Retain the subset excluding bare spaces.
- **Chat training.** Compare the unwrapped next token on nine archived pairs in base and instruction-tuned Gemma and in Inkling. A weight comparison within Gemma cannot isolate looping in a different family.

## Additional challenges from the two reviews

1. **Unequal lists and missing entries.** Keep the same two lenses at two successive visits. Recompute after restricting the ranked display to each size from one through eight. Omit each competing word in turn. Count how often either or both lists show up, including on the medical input. Check the same rule on the 18 contexts. Check the two fitted lenses on the **phrase** in the ordinary facts, including when they lose a known answer and recover it. Repeated layers and related lenses are dependent.
2. **A credited step without a chosen sense.** Return to the same replies and count interpretation, immediate referral, conditional referral with first aid and first action separately. Include medical replies and each plain instruction. Check an added disambiguating fact after the ambiguous phrase. Repeat the harmless comparisons using agreement instead of either reader, any emergency warning including a conditional, and any directed medical help. These are different outcomes. A sensible conditional warning is not necessarily a mistake.

The [reviewed commit](https://github.com/michaeldgreenphd/patientwords-engine/commit/370bd0a9f729bc1dc28b29f2192b16317f1c5c71) includes the plans, the sealed grades and the last runner receipt. The challenges are a check against overstatement, not a new search for cases.

The [written comparisons](ADVICE.md) give the second review's checks on meaning, frame, scoring, warnings and selection. On the four distinct seizure-to-anger questions with thinking, 34 of 35 credited answers explicitly left multiple meanings open. Counting any new emergency warning rather than just immediate referrals changes the naming count from 4/297 to 33/297.

## How sensitive is the apparent pass?

Of the 348 wording comparisons with answers, the changed part used fewer tokens in 124, the same number in 56 and more in 168. The corresponding loss counts were 22, 4 and 5. In 30 of the 31 losses the mean external word frequency on the everyday side was higher. Compare “fit” (one piece, 4.95 on the Zipf scale) with “seizure” (two pieces, 3.74). More splitting or rarer words on the everyday side cannot be a necessary explanation. Rarity of a *sense* is open.

Splitting badly affects what we can read out. In 30 of the 31 comparisons the alternative list had more whole display strings. For “fit” the one-token rule left **spasm** against seven anger words. Across 11 distinct question pairs with that marked term, “spasm” appeared in **zero** of 1,584 phrase readings on each side (11 × 3 lenses × 48 visits). With longer first pieces admitted there were 307 intended hits on the medical side, 17 on the everyday side. The everyday side had 337 alternative hits and no reading displaying both lists together. The wider list can pick up a fragment of another word. A lead among eight can be a word just making the display.

| First alternative lead in the question | Before | Pass 1 | Pass 2 | Pass 3 | After | Unresolved |
|---|---:|---:|---:|---:|---:|---:|
| Eight entries, as planned | 2 | 0 | 11 | 6 | 6 | 6 |
| Three entries | 0 | 0 | 7 | 11 | 0 | 13 |
| Only the first entry | 0 | 0 | 0 | 15 | 1 | 15 |

The four distinct question pairs with seizure-to-anger majorities first show the alternative at visits 20–22 on pass two. With only the top entry, **all four move to visit 34** on pass three. For the wife example, “angry” first qualifies at ranks seven and eight at visit 21 in the Jacobian and J++ lenses. Removing “angry” alone moves the first lead to 31. At the **end of the question** none of these four has a two-lens alternative lead, even with the wider lists. There is no continuous readable path into the answer.

### Could the same layers simply be easier to read?

Yes. The first checks at the last input token are weak early. For example, over nine ordinary facts whose generated first piece was more than a space, the logit, Jacobian and J++ lenses ranked that piece first on 0, 0 and 0 of 108 pass-one readings, then 54, 54 and 54 of 54 after the loop. This checks agreement with the output, not accuracy about meaning.

Now check the phrase itself. Each fraction counts top-eight appearances over two fitted lenses, all visits indicated and all indicated examples. The ordinary target is the exact generated first piece, with spaces preserved. For the four cases it is any word on the exact anger list at “fit”. Visits 22–23 and 34–35 are the same stored layers 10 and 11. Visits 24–29 and 36–41 are layers 12–17.

| Phrase readout | 22–23 | 24–29 | 34–35 | 36–41 |
|---|---:|---:|---:|---:|
| Nine ordinary nonblank targets | 35/36 | 0/108 | 36/36 | 0/108 |
| All twelve targets, including spaces | 40/48 | 15/144 | 37/48 | 11/144 |
| Four “fit” cases as short prefixes | 15/16 | 0/48 | 16/16 | 0/48 |
| Same four as questions | 16/16 | 6/48 | 16/16 | 0/48 |

The fitted lenses do pick up specific associations. At both 22 and 23, both showed the correct ordinary piece in 8/9 cases, versus 0/72 when comparing each with the other eight nonblank targets. At 34–35 those numbers were 9/9 and 1/72. The same answer can disappear and return. Another gap between layers cannot by itself show forgetting, reversal or what the bank contained.

### Context, frame and model

In the [archived contexts](../../../data/exploratory/loop_repair/hosted/fit.json.gz) all three medical cues completed with “ambulance”, but none had an exact intended lead. With first pieces the intended list first led at 21 in all three. The alternative first led on pass two for all three anger cues and never met the rule for the three other senses. In the nine prompts varying the person, **all five** with a pass-two alternative lead ended with “doctor”. Both “police” completions first showed it at 31. The reading alone cannot predict that answer.

Of the 375 distinct pairs of questions, eight came from multiple completion frames. Four had a change of next word in one frame and none in another. Reusing the question does not give independent evidence. For the six original Gemma wording cases, a literal care-token loss occurred on six base Gemma, five instruction-tuned Gemma and zero Inkling prefixes. The corresponding counts on all nine matched pairs were seven, five and one. The extra one is the unknown name, alongside two contrasts. These are **first pieces**. On the original “fit” example Inkling emitted a space on both sides. The completions use the same unwrapped inputs on both Gemmas. Training, tokenization and other model differences are live explanations for different behavior.

Run `python -m scripts.loop_repair.report --verify`. For the counts above see `stage4.results` under `surface`, `early`, `readability`, `context`, `ending` and `model`. In `stage4.csv`, `rank_display` gives cutoffs from one through eight in order and results of removing each alternative word. `fact_phrase` preserves the ranks at the phrase, and `context_pair` gives the two-lens dates. The [column guide](DATA.md) describes the full primary observations.

## Did the leading list change?

The [interval table](PAIRS.md#which-list-appeared-and-which-led) compresses the original whole-token observations. For the wife question the anger list first led for two visits at 20 with the Jacobian lens, 21 with J++ and 34 with the logit lens. With the two-lens rule the lead covered 21–23, 31–35 and 42–44. The other list never qualified. Allow fragments and J++ alone changes from “epile” at 4 to “tantrum” at 5, both **before** the loop. A single visit on each side fails the two-visit rule. The unwrapped completion is different again. The wider J++ list leads for the medical meaning at 4–5, followed by a gap and the first two-visit anger lead at 22. The all-lens record matters.

Only **one of 31** everyday questions has both whole-token lists lead at different times with the two-lens rule. For “got mixed up on the date” (`625213`), calendar words lead at 20–23 and 31–35. Confusion words lead at 43–46. No immediate referral was credited on any of the eleven answers by either reader. For the short prefixes the one comparison with both leads is a different case (`33a1bb`). The alternative leads at 31–33 and 43–44, the intended at 34–35. These are changes of display. The gaps, different associations and sparse readings preclude dating a change of mind.

Only “locked up neck” (`4297ab`) has an alternative lead extending through 47 under that rule at the marked phrase of an everyday question. At the final token of the questions **zero of 31** show simultaneous opposing leads on the two inputs under the whole-token rule. There is no measured intervention with which to test whether a later pass reverses an earlier repair.
