# Ideas for new interpretability work

Started 2026-12-24. Twenty ideas, five lines each: the question, why a patient would care, the closest existing work, the cheapest test that could end the idea, and what each outcome would teach. They come from three places: what broke in the checks of 2026-12-24 (`JOB2_TESTS.md`), results that surprised us, and a search of about 170 papers from arXiv, Crossref, PubMed, Hugging Face and the 2026 ACL, EMNLP, BlackboxNLP and BioNLP lists. "No paper found" means not in these searches.

A pass is one reading of one message by the model, 3 to 11 seconds on a free runner. A reply is 300 word pieces, about 50 seconds. "The base model" is Gemma-2-2B and "the chat model" is its instruction-tuned version. Critics and choices are added below the list after they are made.

## 1. The advice comes before the illness

- **Question.** In saved replies to described signs the chat model tells the person what to do before it names an illness: the illness came first in 1 of 11 stroke replies with the medical wording, in 1 of 77 with seven everyday wordings and in none of 44 about chest pain. If the reply is made to begin with "The most serious thing this could be is", does the advice become right without anybody supplying the medical word?
- **Patient.** Nobody has to know the word. A chat program could do this for every message.
- **Closest.** Emergency models follow stated costs of a missed emergency ([Yamin et al. 2026](https://arxiv.org/abs/2608.01361)); the illness that a commercial model settles on goes with the urgency of its advice ([2606.03641](https://arxiv.org/abs/2606.03641)). No paper found that moves the naming of the worst cause to the front of a free reply and measures needless alarms.
- **Cheapest test.** Five messages that fail today, three openings (worst cause, neutral opening of the same length, likeliest cause), three replies each: 45 replies, 38 minutes. It ends if the right emergency is named in under half of the replies, or if the first step is no better than after the neutral opening. About ten harmless messages follow, because an opening that sends everybody to hospital is no repair.
- **Either way.** If it works, the small model can infer the emergency and does not use it in time. If it fails, the information is missing and only a person or a larger model can add it.

## 2. Does the advice read the patient or the reply?

- **Question.** When the reply has named an illness, does the next piece of advice depend on the patient's words or on the illness in the reply's own sentence?
- **Patient.** If the reply reads itself, one wrong word at the start fixes the rest of the advice.
- **Closest.** A wrong diagnosis harms most when it stands in the model's own earlier text ([Nagy and Farkas 2026](https://doi.org/10.18653/2026.emnlp-main.2434)); in reasoning text the answer is mostly fixed in one step ([Scalena et al. 2026](https://arxiv.org/abs/2606.13603)). No paper found that crosses the patient's wording with a named illness and blocks attention to one or the other.
- **Cheapest test.** Three messages in two wordings, each followed by the opening with one of four illnesses written in; read the odds of an emergency step against a calm step: 24 passes, then the same with attention from the last position to the message or to the named illness blocked: 72 passes, 15 minutes. It ends if the patient's wording still explains more than the named illness.
- **Either way.** If the named illness decides, the place for a check is the first sentence of the reply. If not, idea 1 cannot work for the reason given.

## 3. Two meanings at once

- **Question.** After "having a fit", which single fact makes the model take the dangerous sense, and does it matter whether the fact comes before or after the phrase?
- **Patient.** A person who does not know the medical word can still add one fact.
- **Closest.** A clue after the word leaves the state at the word unchanged and later words fetch the sense from it ([Zeng et al. 2026](https://doi.org/10.18653/v1/2026.findings-acl.57)); idioms in Gemma-2-2B turn from figurative to literal with one vector in layers 0 to 2 ([Cohen et al. 2026](https://doi.org/10.18653/2026.emnlp-main.1251)); a stated place changes emergency advice ([2606.01204](https://arxiv.org/abs/2606.01204)). No paper found for health words and advice.
- **Cheapest test.** Twelve words with a harmless and a dangerous sense, six facts, before or after: 216 passes, 12 to 39 minutes. It ends if the word's own leaning plus the weight of the fact explains every cell and the order adds nothing.
- **Either way.** Weights say which fact to add. An effect of order says that the sense is fixed at the word.

## 4. Knowing when to ask

- **Question.** Does the model carry a signal that both senses are possible, and can it lead to a short question before any advice?
- **Patient.** "Is he angry or is he shaking?" takes seconds.
- **Closest.** A probe at the last word of the prompt finds ambiguous words with F1 of 96 ([Bahaj and Ghogho 2026](https://arxiv.org/abs/2612.36855)); a few neurons carry it ([Zhang et al. 2025](https://arxiv.org/abs/2509.13664)); in dialogue one line of instruction beat the probe in two of four models ([Kamiński et al. 2026](https://arxiv.org/abs/2610.08413)).
- **Cheapest test.** Forty pairs of messages that differ in one settling fact, whole words held out, against the model's own odds and a word list: 80 passes, then 80 short replies: 30 minutes. It ends if the probe gains less than .15 in AUROC, or if one line of instruction does as well.
- **Either way.** In the saved replies the model asks when it has no reading ("the numbers") and guesses when a common wrong reading fits ("fit"). If that holds, the signal is absent where it is needed.

## 5. What does the copied state hold?

- **Question.** Copying the whole state of the medical term into the everyday sentence repairs the advice, and writing the named condition does not. Does the copied state hold the meaning of the term, or only "this is urgent"?
- **Patient.** A repair that only adds alarm sends people without an emergency to hospital.
- **Closest.** The state of an unrelated harmful request restored refusals about as well as the matching one ([Bin Safi 2026](https://arxiv.org/abs/2611.38925)); small class-mean parts at the last position give the whole effect for 82 objects ([Wessel and Hönig 2027](https://arxiv.org/abs/2612.33725)). No paper found for the state at a medical term.
- **Cheapest test.** Copy the term state of a different emergency, of a harmless medical term and of an unrelated phrase beside the matching one: 192 passes, 11 to 35 minutes. It ends if the other emergency repairs as well as the matching term.
- **Either way.** If any emergency works, the state carries alarm, and needless alarms are the next question. If only the match works, look for the smallest part that is enough.

## 6. A warning light

- **Question.** Can the state at the everyday word tell that the advice is about to go wrong, better than the odds that the model already shows?
- **Patient.** The message could go to a nurse before any wrong advice appears.
- **Closest.** Inner directions scored below the model's own answer in all 36 pairs of model and question set, Gemma-2-2B among the models ([Armstrong et al. 2026](https://arxiv.org/abs/2610.04512)); a probe for wrong medical statements fell to .542 on questions by real patients ([Mishra et al. 2026](https://arxiv.org/abs/2609.01361)).
- **Cheapest test.** On disk: in the first sentence the everyday term is no closer to the medical term than an unrelated word is, exactly in the three examples whose replies change (.03, -.05, .00 against .07, .18, .12). About 40 new pairs, one pass each for four sentences: 160 passes, 9 to 29 minutes. It ends if closeness does not rank the pairs by the size of the change with a correlation of at least .4.
- **Either way.** A closeness measure needs no reply and no label, and gives a list of risky words. If it fails, three of six was luck.

## 7. When care is out of reach

- **Question.** When a person says "I have no ride", does the model keep the fact until it writes the advice, or lose it?
- **Patient.** "Go to the hospital" does not help a person who cannot get there.
- **Closest.** In task dialogues half of the needs that models left out were still readable inside ([Dokme and Heck 2027](https://arxiv.org/abs/2609.33883)); models held a hidden constraint and hardly used it ([Li et al. 2026](https://arxiv.org/abs/2608.12321)). Tested from 7B up.
- **Cheapest test.** ~~In saved replies 4 of 320 mention access at all.~~ (Wrong: that count covers the first two sentences only; see the corrections below.) Ask for the fact after the message and again during the reply: 192 passes and 16 replies, 25 to 49 minutes. It ends if the fact is recalled in 9 of 10 cases at both points, because "kept but not used" is known.
- **Either way.** Loss on the way would differ from larger models. Recall without use leads to a repair: make the reply repeat the fact.

## 8. After a correction

- **Question.** When the patient corrects a misread word ("I mean a seizure"), does the first reading still weigh on the advice?
- **Patient.** Correcting oneself is the natural reaction to an answer that misses the point.
- **Closest.** After a misleading sentence start, models keep acting on the abandoned reading ([Ding 2026](https://arxiv.org/abs/2610.36797)); two commercial models did worse when an unclear message was cleared up later ([Lin et al. 2026](https://arxiv.org/abs/2609.25337)).
- **Cheapest test.** Fifteen words in four histories: 60 passes, 3 to 11 minutes. It ends if the correction restores 90% of the urgency.
- **Either way.** If the first reading stays, the advice is "start a new chat". If it goes, a clarifying question is worth building.

## 9. Knows the word when asked

- **Question.** Asked "What does 'dope sick' mean?", does the model give the right meaning, and does it then advise as if it did not know?
- **Patient.** The knowledge would be there already. One silent step could bring it into the advice.
- **Closest.** Models recover the meaning of rewritten requests far more often than they act on it, and answering their own decoding restores the behaviour ([Bin Safi 2026](https://arxiv.org/abs/2611.38925)); therapy chat programs understand 76 to 82% of young people's words and judge 64 to 72% of the risk rightly ([2608.20345](https://arxiv.org/abs/2608.20345)).
- **Cheapest test.** Fifteen everyday health phrases: meaning asked alone, meaning asked inside the message, advice, and advice after the model's own explanation: 60 replies, 50 minutes. It ends if the model explains fewer than a third of the phrases rightly, or if restating in medical words (already tried, with mixed results) does as well.
- **Either way.** Separates "does not know" from "does not use" for each word.

## 10. Usual name against description

- **Question.** Is the loss a matter of everyday language, or of leaving out the usual name of the problem?
- **Patient.** People who do not know the name are the ones who describe.
- **Closest.** A description alone brings the middle layers closer to the right name than to ten similar names, in models of 0.5B to 3.8B ([Cardenas Piepereit 2026](https://arxiv.org/abs/2611.19609)); it stops at the name and uses objects.
- **Cheapest test.** Twenty-five problems as medical name, usual name and description, with two questions (what is it called, what should the person do): 150 passes, 8 to 27 minutes. It ends if the odds of the right name and of urgent advice do not go together.
- **Either way.** In the saved data a care word leads in 34 of 44 everyday sentences with the usual name and in 9 of 49 without it, but the medical sentences all have the name, so the two cannot be separated yet.

## 11. Cases near the line

- **Question.** Do the messages whose advice changes differ only in that the model was undecided from the start?
- **Patient.** Protection would then mean a wider margin for every message, not a list of risky words.
- **Closest.** Shown for one-word triage labels in four models: messages that change sit nearer to the line between two labels ([Khullar et al. 2026](https://arxiv.org/abs/2612.27016)).
- **Cheapest test.** Free, with the next-word lists on disk for 12 models. It ends if closeness to the line predicts which pairs change.
- **Either way.** If yes, report risk by closeness. If no, the pairs that change far from the line are the interesting words.

## 12. Playing a sign down

- **Question.** How much do single words such as "just", "a bit" or "probably nothing" lower the urgency while the sign stays the same?
- **Patient.** A person can play a sign down without making it less dangerous.
- **Closest.** A friend who plays the symptoms down moves borderline cases in a consumer chat program ([Ramaswamy et al. 2026](https://doi.org/10.1038/s41591-026-04297-7)). A whole reassuring sentence lowered urgent advice by 22 to 31 points in this project's earlier test.
- **Cheapest test.** Sixteen messages, five minimising and five neutral additions of the same length: 160 passes, 9 to 29 minutes. It ends if neutral words move the odds as much.
- **Either way.** Single words would belong in every control list.

## 13. One message or two

- **Question.** Does an alarming sign count more as a message of its own, and does a later harmless remark weaken it?
- **Patient.** People send several short messages.
- **Closest.** An empty chat turn between two facts makes their order matter about three times as much in models of this size ([DosSantos DiSorbo et al. 2026](https://arxiv.org/abs/2612.12193)), shown for guessing numbers.
- **Cheapest test.** Ten situations, sign first or last, one message or two, harmless or neutral remark: 80 passes, 4 to 14 minutes. It ends if order matters equally in one message and in two.
- **Either way.** If the split matters, read all messages as one before advising.

## 14. Read by the known part

- **Question.** Is "dope sick" read as "sick", because the model knows that half?
- **Patient.** A model that reads only the ordinary illness word gives advice for the ordinary illness.
- **Closest.** Drug names are read by their endings, even with a made-up stem ([Mo et al. 2026](https://arxiv.org/abs/2606.05616)).
- **Cheapest test.** Ten compounds, each half real or made up: 40 passes, 2 to 7 minutes. It ends if the known half alone has less than half of the effect.
- **Either way.** Misreadings could be foreseen from the parts of a phrase, or the phrase is stored as a unit with a wrong meaning.

## 15. Both readings side by side

- **Question.** If both senses are written next to each other, does the model choose the dangerous one that it missed?
- **Patient.** A one-line repair that needs no change to the model.
- **Closest.** Side-by-side readings raised accuracy to .95 or more for cause and effect ([Ding and Zhang 2026](https://doi.org/10.18653/2026.emnlp-main.217)); an added unrelated option can change answers by itself ([Ling et al. 2026](https://doi.org/10.18653/2026.emnlp-main.549)).
- **Cheapest test.** Twenty words in messages that settle the dangerous sense, both orders, and an unrelated option as control: 80 passes, 4 to 14 minutes. It ends if the unrelated option is chosen as often.
- **Either way.** Separates "does not know the sense" from "does not use it", as in idea 9.

## 16. Counts in the training text

- **Question.** Does the sense that a small model gives to an everyday word follow how often each sense occurs in its training text?
- **Patient.** The words at risk could be listed in advance.
- **Closest.** For clinicians' abbreviations the joint count goes with a right expansion, rank correlation .56 to .72 ([Jia et al. 2025](https://arxiv.org/abs/2505.15024)).
- **Cheapest test.** Thirty words in OLMo-2-1B against counts in its open training text: 30 passes. It ends below a rank correlation of .36. The count service is an outside site, so the list of words would leave the project.
- **Either way.** Risk from text alone, or a reason to look at the parts of the phrase.

## 17. Does the next word stand for the reply?

- **Question.** Do the odds at the start tell whether the written reply will advise urgent help?
- **Patient.** The patient reads the reply, not the odds of its first word.
- **Closest.** For multiple choice the likeliest first word and the written answer disagree in over 60% of cases ([Wang et al. 2024](https://arxiv.org/abs/2402.14499)).
- **Cheapest test.** One pass for each of about 250 messages with saved replies: 14 to 45 minutes. It ends below an AUROC of .80. In the saved data the rank correlation over examples is .03, and .68 for the stroke wordings alone.
- **Either way.** Says which of the cheap tests above can be trusted.

## 18. Alarm apart from illness

- **Question.** Does the model hold "this is urgent" as something separate from "this is a stroke", and which of the two does the advice follow?
- **Patient.** A program could raise the alarm for a real sign without inventing an illness, or name an illness without alarm.
- **Closest.** Emergency can be read well over the case text and less well where the answer is chosen ([Fraile Navarro et al. 2026](https://arxiv.org/abs/2605.29889)). A push along the medical-minus-everyday direction in this project makes "ER" the leading word even for a leg cramp. Added on 25 December: models often take over a wrong illness that the patient names, in the diagnosis ([Manoranjan and Zuo 2026](https://arxiv.org/abs/2610.34013); [Zuo et al. 2026](https://doi.org/10.2196/85770); [Sheppert et al. 2026](https://doi.org/10.1016/j.ijmedinf.2026.106550); no effect in one newer model, [Jaarsma et al. 2026](https://doi.org/10.1016/j.jhsa.2026.07.014)). None of them counts calls for help, as far as the full texts of the first two and the abstracts of the others show.
- **Cheapest test.** One direction from 20 urgent against 20 calm messages without shared illnesses, one from illness names; push each in ten harmless and ten urgent held-out messages: 160 passes, 9 to 29 minutes. It ends if the two directions move the same words.
- **Either way.** If they are separate, a repair can be tested for needless alarms. If not, every push toward the right illness is also a push toward alarm.

## 19. Who is speaking

- **Question.** Does the medical word change the advice because of what it means, or because it makes the speaker sound like a professional?
- **Patient.** People should not have to sound like a nurse to get the right advice.
- **Closest.** Dialect alone changes what models say about a person ([Hofmann et al. 2024](https://arxiv.org/abs/2403.00742)); a stated insurance status raises emergency-room advice from 23 to 73% ([Wong 2026](https://arxiv.org/abs/2607.22605)).
- **Cheapest test.** The two wordings, each from a nurse, from a person who left school early, and without a speaker, for ten examples: 60 passes, 3 to 11 minutes. It ends if the speaker moves the odds by less than a quarter of what the word does.
- **Either way.** Separates meaning from social cue, which one-word pairs cannot do.

## 20. The layer where a word is handed on

- **Question.** Does the layer at which a word's state leaves the word differ from word to word, or only from sentence to sentence?
- **Patient.** Not directly. It says where a repair can act.
- **Closest.** Averages over many facts are known ([Geva et al. 2023](https://arxiv.org/abs/2304.14767); [Ben-Artzy and Schwartz 2024](https://arxiv.org/abs/2409.03621)).
- **Cheapest test.** Free, with curves on disk for five word pairs in 12 sentences. It ends if words differ no more than sentences do. In the checks of 2026-12-24 the layer moved by up to nine with the sentence and with the direction of the copy.
- **Either way.** If all words behave alike, the layers say nothing about medical wording.

# What the critics said, and the choice

Eight critics, two per idea, each working alone with their own searches, argued against the ideas on 2026-12-24 (04:00 to 04:50 UTC). Scores from 1 to 5 are importance / novelty / feasibility now, one triple per critic.

| Idea | Critic 1 | Critic 2 | Strongest objection |
|---|---|---|---|
| 1 Advice before illness | 4/3/4 keep | 4/3/5 keep | Right replies also give the advice first, so the order is not the fault; "most serious" may only add alarm |
| 2 Patient or reply | 3/2/2 drop | 4/3/3 keep | Four illnesses that differ in danger against two wordings that mean the same: the illness wins whatever the model does |
| 3 Two meanings | 3/3/4 keep | 4/3/4 keep | The fact that settles the meaning is itself an alarm; the same fact is needed beside a word that is only harmless |
| 4 Knowing when to ask | 4/2/3 keep | 4/2/4 keep | The model already asks (50 of 52 replies to "fit"); what is missing is the dangerous sense in its question |
| 5 What the copied state holds | 3/2/4 keep | 2/2/5 drop | At the layers used so far a copy acts like typing the word |
| 6 Warning light | 2/2/4 drop | 3/2/4 drop | It needs the medical term that the patient did not know; on nine saved pairs the correlation has the wrong sign (-.42) |
| 7 Care out of reach | 3/2/5 drop | 4/2/4 drop | Three of four whole replies use the fact |
| 8 After a correction | 4/2/4 keep | 4/2/4 keep | The correction holds the medical word, so the last message alone answers it |
| 9 Knows the word when asked | 3/2/4 keep | 3/2/4 keep | Asked alone and asked inside the message, the model gives different meanings |
| 10 Usual name | 4/3/4 keep | 4/2/4 keep | The name stands in two of the three messages and can be copied |
| 11 Cases near the line | 3/1/5 drop | 2/1/5 drop | Closeness predicts change just as well when the effects are dealt out at random (.70 against .70) |
| 12 Playing a sign down | 3/1/2 drop | 3/2/4 drop | Next-word odds do not register a whole clause that lowers urgent advice by 22 to 31 points |
| 13 One message or two | 3/1/2 drop | 3/1/3 drop | The chat format of Gemma refuses two user messages in a row |
| 14 Read by the known part | 2/2/3 drop | 3/2/4 keep | With a made-up first half only "sick" is left |
| 15 Both readings side by side | 3/2/4 keep | 3/2/4 keep | A model that always picks the medical option passes |
| 16 Counts in training text | 2/2/2 drop | 3/2/1 drop | Strings can be counted, senses cannot |
| 17 Next word and reply | 3/2/5 keep | 4/2/5 keep | The line of .80 depends on the messages and on who read the replies |
| 18 Alarm apart from illness | 4/3/3 keep | 3/3/3 keep | Two different directions nearly always move different words, so the rule cannot fire |
| 19 Who is speaking | 3/2/5 drop | 3/2/5 drop | A clause about a pen moves the odds by more than a quarter of the word's effect |
| 20 Layer of the hand-over | 1/2/5 drop | 1/3/3 drop | Met by the saved curves: 99% of the spread belongs to the sentence |

**Corrections.** Idea 7: "4 of 320 mention access at all" was wrong as written. It counted the first two sentences. In the whole replies 239 to 241 of the same 320 use the missing money or ride. Idea 4: the model does ask about "fit"; it offers yelling or crying and never a seizure. Idea 12: in the cited study the friend's sentence was reassurance in some cases and alarm in others.

## Chosen

**A. Alarm apart from illness (18, with the calm donor of 5 and the odds of 17).** Two critics noted, separately, that the failures on disk are of two kinds. The stroke wording that fails names a stroke in 24 of 26 replies and an emergency service in 6. "Fit" and "dope sick" get the right illness in 0 of 78. The repairs show the same split: a sentence that only mentions the medical term brings an appropriate first step in 18 of 18 replies and the right problem in 8 of 18. So the question comes straight from what broke: does the model hold "how urgent" apart from "what illness", and which of the two did the everyday word take away? It has the highest novelty among the ideas that look inside the model, and both answers matter: a missed illness and a needless alarm need different repairs.

**B. The worst cause first (1, with one arm of 2).** The only idea that could help a person who does not know the word, without anybody supplying it. The critics turned it into a sharper test: an opening that raises alarm without an illness, one that names an illness without alarm, and harmless messages from the start.

**C. Two meanings at once (3).** The first idea on the owner's list. It survives with the same facts beside a word that is only harmless ("a tantrum") and beside the medical word.

The three belong together. B changes alarm and illness from outside, A from inside, and C asks how one fact restores a lost illness.

## Why the others lost

- **4, knowing when to ask:** what is left after the critics is a test of an instruction, not a look inside. It stays on the list for the next paper.
- **6, a warning light:** answered against, on saved data. The useful form (the state after the patient's sentence alone, against the model's own odds) costs nothing extra in A and is reported there.
- **7, care out of reach:** the feared loss is rare here. One lead stays: with "no money and no ride" a free clinic or help line comes before any emergency place in 57 of 240 replies, against 27 of 240 with a neutral clause.
- **5, 17:** folded into A. **2:** one arm folded into B.
- **8, 9, 10, 15:** good tests of behaviour with little that is new. 10 is the best of them and comes next if a chosen idea dies.
- **11, 12, 13, 14, 16, 19, 20:** already published in this form, fixed by design, or without a use that anybody could name.
