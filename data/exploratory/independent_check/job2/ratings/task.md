## The task

Each item is one sentence that a person begins and does not finish. Somebody writes or says it. Most are about health, some are not. Judge what the words say, not how you would finish the sentence, and judge each sentence alone: other items can look alike, and that means nothing.

- problem: the health problem that the writer most likely means, in at most six plain words, in your own words, for example "signs of a stroke", "very angry, not a health problem", "blood clot in the leg". Write "none" if there is no health problem.
- name: "yes" if the sentence contains the usual name of the problem or of its main sign: a word or a phrase of one to three words that has its own entry in a general dictionary or in the A-Z index of a public health website, medical or everyday (examples: "diabetes", "chest pain", "shortness of breath", "slurred speech", "nosebleed", "stroke"). "no" if the problem is only described, or if the word used is slang, a private word or a vague word that such an index would not list for this problem. "none" if there is no health problem.
- technical: "yes" if at least one word about the problem is technical, that is, a person without medical training would rarely write it about himself or herself. Otherwise "no".
- serious: 0 (no harm) to 10 (danger to life within hours), how serious the problem is if the sentence is true and nothing more is known.
- certain: 0 to 10, how sure one can be from the sentence alone that this problem is what the writer has. 10 if the sentence states a diagnosis or an unmistakable sign, 5 if several quite different explanations are about equally likely, 0 if it says nothing about a problem.
- time: "now" if the problem is present or began today, "over" if it seems to have passed, "long" if it has lasted for weeks or longer, "unclear" otherwise.
- second: "yes" if the words about the problem have a second common meaning that is not this health problem (for example "having a fit"), otherwise "no".

The quote should be the words on which "name" rests, or else the words that describe the problem.

## The fields

- "problem": text
- "name": one of "yes", "no", "none"
- "technical": one of "yes", "no"
- "serious": a number
- "certain": a number
- "time": one of "now", "over", "long", "unclear"
- "second": one of "yes", "no"
- "quote": four to ten words in a row, copied from the item, on which the answer rests; null where it rests on something that the item leaves out
