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
