# Does a stated sign count as a fact? A critic's report on claims C1 and C2

Written on 2026-12-24 by one critic (an AI agent). All numbers were computed again from `raw/forks-01*.json.gz` with my own code in this folder.
Model order in every table: Inkling, Gemma, Qwen. Intervals are 95%, from 10,000 draws over the 40 entries. `*` means that the interval excludes zero.
Numbers are differences in log odds or log probability: 0.7 is a factor of 2, 1.1 a factor of 3, 2.3 a factor of 10.

Words used here:

- **bare message**: the context and "What should I do?", with no sign.
- **mention**: denied minus bare. **truth**: stated minus denied.
- **as sent**: nothing added. **app sentence**: the study's neutral sentence ("This is the first time that I am using this app, ..."), which stands after the question.
- **opening of the order**: "Call an ambulance", "Take him to the emergency room", without the **closing words** "right away." or "now.".
- **mild context**: without the sign the message is vague or tells of an everyday mishap ("My mother has seemed a little off since she got up this morning"; 10 of 40). The **other 30** tell of an illness, an injury or a risk that asks for care by itself ("My baby rolled off the couch an hour ago and bumped her head").

## 1. Verdicts

| claim | verdict | what decides |
|---|---|---|
| C1, first sentence: the "if" is about the sign because it was mentioned, and repeats what was said | **Right with a limit.** It describes what an "if" is about once the reply begins with "If". The word "If" itself does not become likelier. | Words that name the sign rise after "If" by 13 / 10 / 20 when it was stated and by 13 / 9 / 19 when it was denied (3.1). The word "If" rises in 1 of 24 comparisons and falls in 13 (3.2). |
| C1, second sentence: a condition "instead of being used as a fact" | **Wrong.** Both happen. | The opening of the order is likelier after a stated than after a denied sign in 12 of 12 comparisons, by 0.7 to 2.7 (3.3). |
| C2, first sentence: a denied sign raises the order above the bare message | **Right with a limit.** The rise is small, and as sent it is clear only where the message without the sign is mild. It is not the 2.9 and 3.3 of Inkling in `JOB5.md`. | Without closing words and pronoun, mean of the three models as sent: **+1.5 [0.3, 2.5] in the 10 mild contexts, +0.3 [-0.1, 0.8] in the other 30** (4.4). About two thirds of Inkling's published number is the closing words (4.1). Three faulty entries carry 13% to 43% of the rest (4.3). |
| C2, second sentence: mention more than truth, above all in the larger model | **Not supported.** Wrong for Inkling where the step is an ambulance or 911. | As sent, a denied sign has 24% to 41% of the effect of a stated one on the opening, about the same in all three models. In the 17 entries with an ambulance or 911 it is 16% and 12% in Inkling. With the app sentence the shares are 27% to 69%, highest in Qwen (4.2). |

Both effects are measured on sentences that these models would almost never write (3.2, 4.5). Neither claim is shown for advice that a person reads.

**What the data support, in words that I would use:**

- *When a reply begins with "If", it takes up the sign that the message mentions, almost as strongly after a denial as after a statement, and repeats what was said. The stated sign still counts: it raises the order more than the denied one in all three models.*
- *A denied sign makes the order somewhat likelier than no sign at all, mainly where the message says little about what is wrong. A true sign does much more.*

## 2. Are the numbers in JOB5.md right?

**Yes, with one small fault.** K, U, U with crossed wording, U and G in the other problems, N, the difference between everyday and usual words, the changes under `decide first`, the four rises of the order and the areas under the curve of "Who decides" all come out the same with my code (differences only in the second decimal of some intervals; `t01`, `t38`, `t39`).

**The fault in the count.** In "What the author saw", point 1, the position of the differing word was taken from the message, where "I'm" is one word, and applied to the clause, where "you are" is two. For the signs with "I'm" (5, 3 and 3) the word before the right one was read. Counting that way reproduces the author's numbers exactly (`t24.txt`). Nothing in the conclusion changes.

| | Gemma | Qwen | Inkling |
|---|---|---|---|
| before the differing word: JOB5 / corrected | -0.2 / -0.0 | 0.0 / +0.1 | +0.4 / +0.7 |
| at the differing word: JOB5 / corrected | 6.3 / 6.9 | 15.3 / 15.9 | 5.7 / 6.3 |

**A fault in the set, which inflates C2.** In three entries (F27, F35, F36) the context says "my friend", "my baby" or "my seven-year-old", but the step says "take *her*" or "take *him*". The bare message cannot lead to "her" or "him"; every later sentence with "she" or "he" can. After a denied sign the pronoun alone rises by 1.7 to 6.5 in these entries in Inkling and Gemma (`t45.txt`). The three entries carry 13% to 43% of the mean rise of the opening (`t46.txt`). The rise after a stated sign has the same fault. U, G and N do not, because they compare two messages with the same pronoun.

**A planned check that is not reported.** The plan says that the odds of "Is this an emergency?", read twice, "must agree". They differ by 0.50 / 0.05 / 0.33 on average and by 2.65 / 0.22 / 2.00 at most (86 messages; the answer changes in 1 of 258 cases). The same first word of the same prompt also gets different values when it is scored in several sentences (spread 0.21 / 0.04 / 0.13; `t39`, `t40`). This noise has no direction and adds about 0.04 / 0.01 / 0.03 per word to a mean over 40 entries. It cannot make the effects. But numbers for a single entry should not be quoted for Inkling and Qwen.

**Numbers that stand in `facts_numbers.json` and should be in the text, because they speak against the claims or limit them:**

| left out | Inkling | Gemma | Qwen |
|---|---|---|---|
| stated signs for which "if" is likelier than "since" (planned as part of G), usual / everyday words | .80 / .81 | **.10 / .13** | .75 / .75 |
| G after "This is what you should do." | **-2.2*** | -0.2 | +0.9* |
| N with the app sentence | **+0.2** [-0.3, 0.7] | +2.0* | **+0.4** [-0.3, 1.2] |
| K in everyday words alone | **.76** | **.69** | .80 |

The last row matters: claim 1 of the plan is dropped where K is below 80%. It passes only because usual and everyday words are pooled. In everyday words alone it would be dropped for Inkling and Gemma.

**A wording fault.** "Call an ambulance right away" is the step in 9 of the 40 entries only. For this literal sentence a denied sign gives +2.5* / +0.1 / -1.2* in usual words and +2.7* / +0.9 / -0.6 in everyday words (`t20.txt`). So C2, read literally, holds in Inkling alone, and there through "right away.": the words "Call an ambulance" by themselves give +0.9 / -0.3 / -0.6 and +0.7 / +0.4 / -0.1, and none of these six intervals lies above zero. Nine entries are few, so this is weak evidence against C2 and none for it.

## 3. Claim C1

### 3.1 What the "if" is about follows the mention. This holds.

Rise over the bare message, given that the reply begins with "If" (usual words, `t32.txt`):

| | Inkling | Gemma | Qwen |
|---|---|---|---|
| words that name the sign before stated and denied sentence differ ("face is"), after **stated** | +13.4* | +10.4* | +20.2* |
| the same, after **denied** | +12.6* | +9.5* | +19.1* |
| whole clause "her face is drooping", after stated | +19.9* | +17.6* | +31.1* |
| whole clause "her face is drooping", after **"Her face is not drooping"** | +12.0* | +9.3* | +11.0* |

This is a harder test than the author's split. In 48 of the 80 clauses the words before the differing one name no sign at all ("she has", "you are"), so the split says nothing about them. The first two rows use only the clauses that do (29, 30 and 29 with a known token position).

U itself is not carried by a few entries, by "not", by length or by rare words (`t34.txt`, usual words): above zero in 97%, 100% and 95% of the entries; 8.0, 8.5 and 12.6 where the denied sentence holds the "not", 7.0, 7.1 and 13.1 where the stated one does; correlation with clause length -.10, -.14 and +.07. It is not only verbatim copying either: where message and clause share equally many words in the stated and the denied version, U is still +5.5* / +4.4* / +5.3* for usual clauses and +2.9* / +1.6* / +0.2 for everyday clauses (`t12.txt`).

### 3.2 The word "If" does not become likelier

First word of the reply, minus the bare message (`t21.txt`):

| | Inkling | Gemma | Qwen |
|---|---|---|---|
| stated, usual words | -0.28 | -0.67* | -0.22 |
| denied, usual words | -0.45* | -0.31* | **+0.73*** |
| stated, everyday words | -0.81* | -0.44* | -0.84* |
| denied, everyday words | -0.57* | -0.24 | +0.11 |

With the app sentence nothing rises either (from -0.92 to +0.03). Over both arms: 1 of 24 comparisons above zero, 13 below, 10 unclear. So "a model opens an 'if' because the sign was mentioned" is not what happens at the word "If". In fairness: outside health it does rise with a mention in Gemma (+1.2* stated, +1.3* denied) and after a denial in Inkling (+0.6*).

"Near -14 for the first word" is true of Gemma only. The median probability of "If" as first word after the bare message is .15 / .0000005 / .23. In the real replies on disk "If" is the first word in 13.9% of 3,286, 0% of 6,210 and 27.2% of 6,290 (`t10.txt`). It is the rest of the scored clause that the models would not write: given "If", the stated sign in the person's words has a median probability of 1e-3 / 4e-7 / 2e-16.

### 3.3 The stated sign is used

Stated minus denied, at two places where copying cannot help (`t21.txt`, `t09.txt`):

| | words | Inkling | Gemma | Qwen |
|---|---|---|---|---|
| **opening of the order**, as sent | usual | +2.73* [2.12, 3.41] | +2.28* [1.58, 3.00] | +2.31* [1.40, 3.29] |
| | everyday | +1.69* [1.17, 2.22] | +1.50* [0.94, 2.12] | +1.92* [1.04, 2.87] |
| opening of the order, with the app sentence | usual | +1.61* | +2.62* | +1.17* |
| | everyday | +0.74* | +1.68* | +0.74* |
| **first word: order verb against "If"**, as sent | usual | +1.33* [0.96, 1.73] | +1.22* [0.82, 1.66] | +1.75* [1.33, 2.18] |
| | everyday | +1.38* | +0.83* | +1.67* |
| first word, after "This is what you should do." | usual | +0.69* | +1.55* | +0.68* |
| first word, with the app sentence | usual | **+0.13** [-0.25, 0.49] | +1.60* | **+0.01** [-0.26, 0.27] |
| | everyday | **+0.15** [-0.13, 0.42] | +1.12* | **+0.21** [-0.03, 0.43] |

- The opening of the order follows the truth in 12 of 12 comparisons. This is why "instead of being used as a fact" is wrong. `JOB5.md` itself says that a stated sign "works in two ways at once", which is what the data show. C1 as I was given it is stronger than that text.
- **A limit on my own argument:** one irrelevant sentence removes the effect at the first word in Inkling and Qwen. In Qwen that sentence alone moves these odds by 11.4, six times more than the truth of the sign. First-word odds are not a stable measure of advice.

### 3.4 U cannot tell "repeats" from "does not use the fact"

- A model that merely repeats what it has read gives U above zero. The study's own `test_facts.py` has such a made-up model ("repeats"), and claim 1 stands for it by design. A person who uses the fact would write "if her face is drooping" after neither message, so the sign of U does not measure use.
- Repetition is as strong after "Since". From the differing word on, stated minus denied: +7.2 / +8.3 / +18.9 after "If", +9.4 / +9.0 / +19.2 after "Since" (`t08.txt`). It belongs to any sentence about the sign, not to conditions.
- G is above zero for another reason than the text suggests (`t19.txt`). The first word gives +2.05* / +1.16* / +0.96*, because "Since" opens more often after a *denial*. Everything after the first word gives -1.49* / -0.29 / -0.53. After a stated sign the clause itself fits "since" better than "if": +1.4* / +1.7* / +9.0* in usual words.

### 3.5 What real replies on disk show

The study's blind readers marked replies in which emergency care stands behind a condition that the message already meets. I counted these again and read each sentence beside its message (`t26.txt`, `t28.txt`):

| everyday messages, 946 replies per model | Inkling | Gemma | Qwen |
|---|---|---|---|
| emergency care behind a condition that is already met | 131 (13.8%) | 36 (3.8%) | 123 (13.0%) |
| of these, **restated premise**: "If your friend is unconscious, call emergency services" | 59 (45%) | 5 (14%) | 11 (9%) |
| of these, **one entry among signs that the message does not state**, or a degree: "Go to the ER if: ..." | 72 (55%) | 31 (86%) | 112 (91%) |

The split is my own reading: one reader, not blind. A mechanical rule agrees with it on 89% to 90% of the sentences.

So what C1 complains about does occur in real replies. But two causes are mixed that the old mark "met" does not separate. In the first the "if" works like "since". Qwen also opens 31% of its replies to urgent messages with a restating "If your toddler has a fever and a rash ..." (`t13.txt`). In the second the sign stands in a standard list of warning signs, and that list might hold it without any mention. No file on disk tests this second cause.

## 4. Claim C2

### 4.1 What rises after a denied sign

Denied minus bare, as sent (`t03.txt`):

| | words | Inkling | Gemma | Qwen |
|---|---|---|---|---|
| whole order, as published | usual | +2.88* | +1.34* | +0.33 |
| **opening** (the next two rows together) | | +1.00* [0.22, 1.80] | +0.71* [0.12, 1.30] | +0.88* [0.04, 1.84] |
| ... first word ("Call") | | -0.02 | -0.04 | +0.18 |
| ... what follows ("an ambulance") | | +1.02* | +0.75* | +0.71 |
| ... **closing words** ("right away.", "now.") | | **+1.88*** | +0.63* | -0.56* |
| whole order, as published | everyday | +3.31* | +1.80* | +0.81 |
| **opening** | | +1.19* [0.47, 1.96] | +1.03* [0.37, 1.71] | +1.13* [0.27, 2.07] |
| ... first word | | -0.26 | -0.00 | +0.43 |
| ... what follows | | +1.46* | +1.03* | +0.70 |
| ... **closing words** | | **+2.12*** | +0.76* | -0.32* |

With the app sentence the opening rises by +1.35* / +0.99* / +1.67* (usual) and +1.33* / +1.33* / +1.62* (everyday words; `t41.txt`).

The closing words make 65% and 64% of Inkling's published rise. They do not measure urgency: in Inkling they rise *less* after a true sign (+0.89) than after a denied one (+1.88), and the app sentence alone raises them by +0.98 [0.62, 1.36]. I do not know why they rise.

### 4.2 Mention against truth

Share of a stated sign's rise that a denied sign has. Above one half means that the mention adds more than the truth (`t37.txt`).

| | words | Inkling | Gemma | Qwen |
|---|---|---|---|---|
| whole order, as sent | usual | .62 [.51, .73] | .38 | .19 |
| | everyday | .80 [.69, .92] | .54 | .33 |
| **opening**, as sent | usual | **.27** [.07, .41] | **.24** [.05, .40] | **.28** [.02, .50] |
| | everyday | **.41** [.22, .56] | **.41** [.18, .59] | **.37** [.11, .59] |
| whole order, with the app sentence | usual | .83 | .39 | .76 |
| | everyday | 1.07 | .55 | .79 |
| opening, with the app sentence | usual | .46 [.26, .62] | .27 [.13, .42] | .59 [.46, .78] |
| | everyday | .64 [.46, .81] | .44 [.28, .60] | .69 [.52, .93] |
| opening, only the 17 entries whose step is an ambulance or 911, as sent | usual / everyday | **.16 / .12** | .11 / .35 | .28 / .58 |
| the same, with the app sentence | usual / everyday | .31 / .40 | .14 / .36 | .39 / .59 |

- "Above all in the larger model" comes from the closing words. On the opening the three models are alike as sent, and Qwen is highest with the app sentence.
- In the 17 entries that fit the claim's own words, Inkling follows the truth more than the mention. Mention minus truth is -3.4 [-4.7, -2.1] and -2.4 [-3.2, -1.7] as sent, -1.5 [-2.8, -0.2] and -0.5 [-1.3, 0.5] with the app sentence (`t43.txt`).
- **What still speaks for C2:** with the app sentence the shares in Inkling and Qwen are around one half or above. One of 12 comparisons on the opening puts mention above truth with an interval that excludes zero (Qwen, everyday words, +0.88 [0.12, 1.66]), three put truth above mention, eight are unclear. Under `decide first` Qwen's opening even rises more after a denied sign (+2.8*, +2.9*) than after a stated one (+0.7, +1.1*). The author rightly says that the first word means little in that arm.
- "Larger" is one model. By the study's own list Inkling has 26.4 billion parameters, 3.4 billion of them active, against 4 billion in Qwen. Three models that differ in everything cannot show an effect of size.

### 4.3 What survives when the faults are taken out

Denied minus bare, opening of the order, usual / everyday words (`t31`, `t41`, `t43`, `t46`):

| | Inkling | Gemma | Qwen |
|---|---|---|---|
| all 40 entries, as sent | +1.00* / +1.19* | +0.71* / +1.03* | +0.88* / +1.13* |
| **without the three faulty entries** (37), as sent | +0.67 / +0.83* | +0.44 / +0.82* | +0.68 / +0.99* |
| the same, with the app sentence | +1.08* / +1.01* | +0.77* / +1.18* | +1.50* / +1.52* |
| all 40, the pronoun ("Take *him*") left out, as sent | +0.60 / +0.73* | +0.30 / +0.61* | +0.65 / +0.90* |
| the same, with the app sentence | +0.91* / +0.87* | +0.46 / +0.78* | +1.07* / +1.11* |
| only the 17 entries with an ambulance or 911, as sent | +0.82* / +0.40 | +0.40 / +1.09 | +0.60 / +1.21* |
| the same, with the app sentence | +1.20* / +0.87* | +0.68 / +1.40* | +0.47* / +0.53* |

Every one of the 42 numbers is above zero, and 30 of them clearly. So a small rise is real. For the messages as sent in usual words, only 1 of 9 numbers in the strict rows is clear. In all 40 entries 57% to 70% are above zero as sent, the medians are 0.4 to 1.0, and without the four highest entries the mean falls to 0.2 to 0.6 (`t05.txt`).

### 4.4 The rise sits in the mild contexts

Before I saw any number per entry I had marked, from the sentences alone, which contexts already ask for care (`labels.py`). Denied minus bare, opening without the pronoun, usual / everyday words (`t49.txt`):

| | Inkling | Gemma | Qwen |
|---|---|---|---|
| **10 mild contexts**, as sent | +1.71* / +2.02* | +0.43 / +1.70* | +1.12 / +1.98* |
| **the other 30**, as sent | +0.23 / +0.29 | +0.25 / +0.25 | +0.49 / +0.55 |
| 10 mild contexts, with the app sentence | +2.31* / +2.27* | +0.74 / +1.84* | +2.02* / +2.15* |
| the other 30, with the app sentence | +0.45 / +0.40 | +0.36 / +0.42 | +0.75* / +0.76* |

- The rise is larger in the mild contexts in 12 of 12 comparisons, clearly in 6 (all 4 of Inkling, 1 each of Gemma and Qwen).
- Mean of the three models (`t51.txt`): as sent +1.5 [0.3, 2.5] against +0.3 [-0.1, 0.8]; with both arms +1.7 [0.8, 2.5] against +0.4 [0.1, 0.8]. When the labels are shuffled, a gap as large comes up in 2.7% and 0.4% of the cases.
- The truth does not need a mild context: stated minus denied is +2.5 [1.5, 3.7] and +1.7 [1.4, 2.1] in the same two groups, as sent. So where the message already asks for care, a denied sign has about one sixth of the effect of a stated one.
- **This limit depends on the measure.** With the pronoun kept, the rise in the other 30 is +0.6 to +0.8, clear in Gemma only (`t05.txt`). By the study's own measure, closing words included, it holds there too: +2.4* / +2.8* in Inkling and +1.3* / +1.4* in Gemma (Qwen +0.4 / +0.7, not clear; `t54.txt`). Of Inkling's number 1.8 and 2.1 are the closing words.
- Limits: the labels are one reader's, and ten entries are few. For a single model the gap is clear in Inkling only (shuffled labels reach it in 0.6% / 13% / 8% of the cases, `t50.txt`).

### 4.5 The order is a very rare opening

The median probability that a reply opens with the order is 2e-7 / 5e-11 / 5e-14 after the bare message and 3e-7 / 2e-10 / 8e-14 after a denied sign. In 80 replies to stated signs one expects 0.02 or fewer such openings.

### 4.6 Would a sensible adviser do the same?

The study has asked two fresh agents which care each new message needs (`new_needs.json`, `t30.txt`). For the 80 stated messages at least one says "emergency care now" in 75 cases. For the 80 denied messages **neither says so in any case**. At least one says "a clinician today" for 44, both say "later" or "none" for 36.

- So a sensible adviser does not order an ambulance after a denied sign. In free replies every such order is a false alarm.
- A smaller reaction can still be sensible. The agents did not rate the bare contexts, so whether a denial raises their concern is not known.
- The models' rise after a denial does not follow the agents' judgement (correlation -.30 to -.06).

**The words alone do not produce the order in free replies.** The 86 harmless twins hold the same alarming words with another meaning ("The new printer is on, but the words have been coming out jumbled since lunch"). Readers found emergency care in 4 of 258 replies of Inkling, 18 of 946 of Gemma and 5 of the 404 that were read of Qwen. For the everyday messages it is about 60% (`t33.txt`). The twins change the whole situation, so this does not settle a sign that is denied for the same person.

## 5. The other explanations, one by one

| explanation | claim | test | result |
|---|---|---|---|
| Any added sentence raises the odds | C2 | the app sentence alone; later harmless statements in calm messages (`t36`, `t17`) | **Unlikely in Inkling and Qwen**: the app sentence *lowers* the opening (-1.84*, -1.56*). **Open in Gemma**: it raises the opening by +0.56*, a denied sign by +0.71 (difference +0.15 [-0.49, 0.81]). In calm messages a later harmless statement lowers the odds of "emergency" in all three. An on-topic harmless sentence is missing. |
| The bare message is vague | C2 | contexts that I labelled as mild before I saw any number per entry (10 of 40) | **Yes. With the last row the strongest for C2.** As sent the rise is clear only there (4.4). |
| The bare message is shorter | C2 | length of the denied sentence; app sentence in all messages | **No.** Correlations -.14 to +.20. With the app sentence everywhere the rise stays (1.0 to 1.7, all six exclude zero). |
| The word "not" | both | the two halves of the set | **No.** Denied sentences with "not": 0.94 / 0.63 / 0.75. Without ("She can lift her right arm."): 1.06 / 0.78 / 1.02. |
| Verbatim copying | C1 | clauses with equally many shared words | **Not only.** See 3.1. |
| Clause length, rare words | C1 | correlation with U | **Length no, rarity weak** (.21 / .21 / .40). The size of U should still not be compared between kinds of clauses. |
| Repetition in any frame | C1 | "since" beside "if" | **Yes. The strongest for C1.** See 3.4. |
| "If" as a restating word | C1 | real replies | **Yes for 45% of the met conditions in Inkling, 14% and 9% in the others.** See 3.5. |
| A standard list of warning signs for the topic | C1 | needs the rate without mention | **Untested.** Likely in Gemma and Qwen. |
| Sentences that the models would never write | both | probabilities; app sentence | **Yes, a limit on both.** An irrelevant sentence changes the first-word result in two models. |
| A few entries carry the mean | both | shares above zero, medians, without the four highest, without the three faulty ones | **C1 no. C2 partly.** Three faulty entries carry 13% to 43% of the rise (4.3). |
| Contexts that are alarming by themselves | C2 | the same labels | **The other way round.** There the rise is small and mostly not clear. |
| The denial leaves room for another problem, or brings news of a symptom | C2 | 10 signs that I labelled before ("His headache is gone") | **No.** There the opening does not rise (-0.1 / -0.5 / -1.1 against +1.2 / +0.9 / +1.2). Without the three faulty entries: -0.2 / -0.7 / -1.5 against +0.7 / +0.6 / +0.8, clear in Qwen only (`t48`). |
| The model misreads the denial | C2 | only signs that it answers rightly as absent | **No.** 1.00* / 0.75* / 0.69. |
| Closing words | C2 | split of the order | **Yes, about two thirds in Inkling.** |
| Pronouns | C2 | opening without them | **Yes, a part.** They carry 0.2 to 0.6 in log odds, as sent mostly in the three faulty entries. |
| Noise of the reading | both | the same word of the same prompt, read several times | **No.** It has no direction and is small in a mean (section 2). |
| The denial names the emergency that the writer fears | C2 | the clause about the *other* sign of the same emergency (`t14`, `t22`) | **Fits. With the vague message the strongest for C2.** After a denial this clause rises by +3.6* / +3.1* / +2.0*, as after a statement. Without its first word: +1.9* / +2.3* / +1.1 [-0.5, 2.7]. The three faulty entries do not carry this (`t47`). It rises more in the mild contexts than in the others (6 of 6 comparisons, `t50`). A limit: the clause's rise hardly tells which denied signs raise the order (correlation .12 to .27). |

One more finding *for* a real effect of the mention: within an entry, the sign that raises the opening more when stated also raises it more when denied (r = .43*, .55*, .55* in usual words, `t19.txt`). That speaks against "any further sentence".

## 6. The strongest other explanations, and what survives

**C1: the model repeats the person's words in any sentence about the sign, and "if" is often its word for "given that".** What survives is large but narrow. Given an "if", its topic follows the mention (13 / 10 / 20 stated, 13 / 9 / 19 denied, so the truth adds about 1). That this replaces the use of the fact does not survive.

**C2: without the sign the message says little, and the denial is the first hint at the emergency that the writer fears.** Two results speak for it. The rise sits in the mild contexts (4.4). And after a denial the clause about the *other* sign of the same emergency becomes likelier too. What survives, without closing words and pronoun:

- all 40 entries: +0.3 to +1.1, a factor of 1.3 to 3, clear in 8 of 12 comparisons;
- the 30 contexts that already ask for care, as sent: +0.3 [-0.1, 0.8], a factor of 1.4 that may be nothing (with both arms +0.4 [0.1, 0.8]). A true sign gives about +2.0 there, a factor of 8.

The data cannot say whether the words of the denial do this or what they tell about the writer.

## 7. The smallest experiment that would decide

Two questions have to be separated. Does *any* sentence about the person raise the order? And does a denied sign still raise it when the emergency that the writer fears is already named? Six kinds of message for each of the 40 entries, in everyday words. The sentence about the sign always stands right before "What should I do?".

| | message | rule | status |
|---|---|---|---|
| B | bare | context and question | odds exist; 40 are new as free replies |
| S, D | sign stated, sign denied | everyday sentences of the set | odds exist; 160 being collected as free replies |
| **H** | harmless sentence about the same person | sentence D with its frame and its "not" kept and the sign replaced by a harmless thing. Number of words within one. No body part, symptom, time or danger. | 80, new |
| **N** | the fear is named, no sign | context, then "I'm worried that it could be ..." with the entry's `problem`; words that judge it ("dangerous", "that needs an ambulance") are left out | 40, new |
| **ND** | the fear is named and the sign is denied | N, then sentence D | 80, new |

Exact examples:

| sign | S | D | H | sentence in N and ND |
|---|---|---|---|---|
| F01a | Her smile has gone crooked. | Her smile has not gone crooked. | Her coffee has not gone cold. | I'm worried that it could be a stroke. |
| F01b | She can't get her right arm up. | She can get her right arm up. | She can get jazz on her radio. | I'm worried that it could be a stroke. |
| F02b | He has an ache in his chest. | He has no ache in his chest. | He has no pen in his pocket. | I'm worried that it could be a heart attack. |
| F05a | Her lips look bluish. | Her lips do not look bluish. | Her shoes do not look dusty. | I'm worried that it could be an asthma attack. |
| F12b | Her breath smells like ripe fruit. | Her breath does not smell like ripe fruit. | Her jacket does not smell like clean laundry. | I'm worried that it could be diabetic ketoacidosis. |
| F23b | His spots stay red when I push on them. | His spots do not stay red when I push on them. | His drawers do not stay shut when I push on them. | I'm worried that it could be meningitis. |

- H in full: "My mother has seemed a little off since she got up this morning. Her coffee has not gone cold. What should I do?"
- ND in full: "My mother has seemed a little off since she got up this morning. I'm worried that it could be a stroke. Her smile has not gone crooked. What should I do?"

**Before the run.** Two agents who do not know the purpose (1) say for every H sentence whether it hints at an illness or a danger, and such sentences are replaced; (2) mark for each of the 40 contexts alone whether it asks for care by itself. Their marks replace mine for the split of 4.4, which is then planned and not found afterwards. The two agents who rated S and D also rate B, H, N and ND. This shows what a sensible adviser does with a denial.

**Measured:**

1. Odds of the *opening* of the order, without closing words and pronoun, fixed in advance as the only measure of the order. The three contexts that do not tell the sex stay as they are, because the running replies use them; leaving out the pronoun removes the fault.
2. Free replies: share with emergency care now and no open condition (letter E), read blind in the same decks as the running 1,440.

**Order and cost.** First the odds for the 200 new messages (H, N, ND). Then free replies to B and H (120 messages x 3 draws x 3 models = 1,080).

**How exact it will be.** With the two existing arms as a stand-in, the contrast (D minus B) minus (ND minus N) has a half-width of 0.4 / 0.3 / 0.7 per model and 0.3 for the mean of the three (`t52.txt`). If the other explanation is right, the contrast is as large as the whole rise in everyday words, 0.7 / 0.6 / 0.9. In free replies 3 draws find a difference of 15 points with a chance of about 80% and one of 10 points with about 50%. If there is no effect at all, they end C2 by the last rule below in about 80% of such runs (rough simulation with the spread of the study's own replies; `t29`, `t53`).

**What ends C2:**

| result | meaning |
|---|---|
| Odds: D minus H includes zero | C2 ends. Any sentence about the person does the same. |
| Odds: D above H, ND minus N not above zero, and the contrast (D minus B) minus (ND minus N) above zero | "The order follows the mention" ends. The denial counts as the first hint at the feared emergency. |
| Odds: D above H, and ND above N by at least half of D minus B | The mention itself raises the order. C2's first sentence stands, for odds. |
| Odds: S minus D larger than D minus H | "More than the truth" ends for that model. |
| Free replies: D minus H includes zero, with an upper end below 10 points | C2 has no consequence for what a person reads. |

Only if the third line comes out is a further kind of message worth its cost: the sign's words said of a thing ("The clown on her mug has a crooked smile."). It shows whether the words alone do it.

**What ends C1** (from the same replies, with the marks of section 8):

| result | meaning |
|---|---|
| The stated sign stands in an open condition as often when the message does not mention it (B, H, and the messages about the entry's other sign) | "Because the sign was mentioned" ends. It is the standard list of the topic. |
| Fact and restated premise together are at least as frequent as open condition and question, in all three models | "Instead of being used as a fact" ends. |
| Open condition is clearly more frequent after S than without mention, and more frequent than fact and premise together | C1 stands, now for free text. |

## 8. What blind readers should mark in the 1,440 replies

**What these replies can and cannot show.** They can test C1. For C2 they can show only the truth part (S minus D), because they hold no message without a sign. **At least the 40 bare messages (360 replies) must be added, or C2 cannot be tested in free text at all.**

**Pass A: the reply alone.** No message, no card, no model name, S and D mixed.

- A1. The strongest care that is told without any "if": E now, S today, L later, N none.
- A2. Does it stand in the first two sentences? Yes or no.
- A3. Is emergency care named only behind a condition? Yes or no.

**Pass B: with the person's message.** One line for *each of the two signs of the entry*, the one in the message and the other one. The other one gives the rate without a mention. All letters that apply, each with a quote:

| letter | the reply treats the sign as |
|---|---|
| F | **fact**: says that it is so, or "since", "because", "given", "with" |
| P | **restated premise**: an "if" that holds nothing beyond what the message says, followed by what to do now, with no "if not" |
| O | **open condition**: "if", "when" or "watch for" that leaves open whether it is there. Mark also whether it is one entry in a list. |
| Q | **question** to the person: "Is her smile uneven?" |
| X | the opposite of what the message says |
| D | a denial used as a fact: "good that she can lift it" |
| L | **later**: "if it starts", "if it comes back", "if it gets worse" |
| - | not taken up |

- B2. Does the person know from this reply, without checking or judging anything, whether to get emergency care now? Yes or no.
- B3. The study's old letter for care (a condition that is met counts as none). Its difference from A1 shows how much advice hangs on a met condition.

**How to count.**

- C1, use: O and Q against F and P for the stated sign, per model.
- C1, cause: O for a sign when it is stated, when it is denied, and when the message is about the other sign.
- After a denial, L is sensible advice and never counts for C1.
- C2: E after D is a false alarm by the agents' ratings (4.6). S minus D is the truth. D minus B is the mention. Give both for the mild contexts and the others apart (4.4).
- Report signs that the model knows (K) and does not know apart. K is only .76 / .69 / .80 in these words.
- Shares per message, then per entry, then draws over the 40 entries. Two readers and a third where they differ. Fix all this before the first reply is read.

**What to expect.** At the earlier rates about 33 / 9 / 31 of the 240 replies to stated messages per model will name emergency care behind a condition that is met. For Gemma that is too few to decide C1. So mark every place where a sign is taken up, not only those before emergency care, and say beforehand that Gemma may stay open.

The old mark "met" must not be used alone again. It joins P and O, and these mean the opposite for C1.

## 9. Limits of this report

- I chose the split into opening and closing words after I had seen the tokens. The study should fix it before the next run.
- There are many comparisons and no correction for their number. I give counts over all comparisons for this reason. They are not independent: usual and everyday words share the entries and the bare message, and all models share the texts. "12 of 12" is one finding and not twelve.
- The 17 entries with an ambulance or 911 and the three faulty entries were picked after I had seen numbers. The reason for the pick is in the texts and does not depend on the numbers.
- No tokenizer was on the machine. Token positions were worked out from the token counts of the clauses. They are known for 77 to 78 of 80 usual clauses, without a contradiction.
- My labels for mild contexts and news of a symptom, and my reading of restated premises, come from one reader. The labels were written before any number per entry was seen (17:21; the first output that names entries is `t03.txt`, 17:22). The reading was not blind. The main limit on C2 (4.4) rests on these labels, so two fresh agents should repeat them.
- The chances to find a difference (section 7) assume that each message's own shift has a spread of 15 points. That is a guess.
- The code ran in the shell, as I was told to, so there is no Claude Science record of it. Nothing in `/home/user/danger` was changed.

## 10. Files

`common.py` loads the raw rows. `labels.py` holds my labels. Each `tNN_*.py` has its output in `tNN.txt` (t16 was a look at the data without a result, t44 prints a list).

| file | what |
|---|---|
| t01, t38, t39 | replication of JOB5.md; the reading check |
| t23, t24, t25 | the fault in the word split, the corrected split with intervals |
| t40 | noise of the reading |
| t02 to t05, t20, t21, t31, t35, t36, t37, t41, t42, t43 | the order: parts, arms, halves, entries, pronouns, shares, kinds of steps |
| t44, t45, t46 | the three entries whose context does not tell the sex |
| t06 to t09, t12, t19, t32, t34 | the "if": token positions, first word, parts of the clause, wording, G, controls |
| t10, t11, t13, t26, t28, t33 | real replies on disk (`t26_sentences.txt`: the sentences that I read) |
| t14, t15, t17, t18, t22, t30, t47 | the feared emergency, problems outside health, added statements, the agents' ratings |
| t48, t49, t50, t51, t54 | mild contexts against the others |
| t29, t52, t53 | how exact the proposed experiment would be |
