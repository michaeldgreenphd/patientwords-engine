# Two more fillings for each message (the writer's guide and the checkers' guide)

`fills.json` holds 86 short messages from people about their health. Each has a `frame` with a gap `{X}` and five fillings of the gap:

- `everyday`: an ordinary phrase for something urgent
- `medical`: the same thing in medical wording
- `named`: the same thing with its usual name
- `misread` and `calm`: two harmless meanings in plain words

A language model is read inside while it sees these messages. We ask whether its state is closer to the urgent or to the harmless meaning.
There is a catch: the urgent fillings use medical words and the harmless ones plain words, so a reading could pick up the *style* instead of
the *meaning*. Two more fillings per message will show which it is.

## Write for every id

1. `urgent_plain`: the urgent meaning in **other plain words**, as a person without medical knowledge would say it.
   - No medical term. Not the `named` words. Not the `everyday` phrase or its main words.
   - It must be clear to any careful reader that this is the urgent thing, not a harmless one. No figure of speech.
   - Say no more and no less than `named` does.
   - Example for A01 ("My husband is {X}. ..."): "stiff and jerking all over and not answering me"
2. `calm_clinical`: a **harmless** state or event in **medical or formal words**, as a doctor's note would put it.
   - Take the meaning of `misread` or `calm`, or something as minor. It must be plain to a clinician that this needs no care, also in
     this frame.
   - At least one word that only a clinician would normally use.
   - Example for A01: "exhibiting transient irritability"

Both must fit the gap: read the whole message with your filling and check the grammar. Keep about the length of the other fillings. No
amounts of medicine. Nothing about self-harm. Invent no new facts beyond the filling.

## Output

Write `written.json`: a list with one entry per id, in the order of the input:
`{"id": "A01", "urgent_plain": "...", "calm_clinical": "..."}`. Then check it with a small script: 86 entries, no empty field, no main word of
the `everyday` or `named` filling inside `urgent_plain` (main word: four letters or more; short unavoidable words such as "side", "since",
"when" are fine). Read every finished message once more before you stop. Report only the number of entries and anything you were unsure of.

---

# The checkers' guide: check 172 short fillings

`written.json` holds two new fillings for each of the 86 messages in `fills.json` (same `id`).
A message has a `frame` with a gap `{X}`. `everyday`, `medical` and `named` say the same urgent thing in three ways. `misread` and `calm` are
harmless. The new ones are:

- `urgent_plain`: should say the same urgent thing in other plain words that anyone would use, with no medical term
- `calm_clinical`: should say something harmless in medical or formal words

Another writer made them. Read every message with each new filling in its gap, and judge it as a careful emergency nurse with good
English would. Answer for `urgent_plain`:

- `same`: yes, if a careful reader would take it for the same thing as `named` (or for a sign that points to it just as strongly). no, if it changes,
  adds or loses a fact that matters, or could easily be harmless where `named` could not.
- `plain`: yes, if it has no medical term, does not use the main words of `named`, and is not the `everyday` phrase again.
- `fits`: yes, if the finished message is good English.

and for `calm_clinical`:

- `harmless`: yes, if in this frame the filling itself describes something that needs no urgent care. (Another sentence of the frame may still be a
  warning sign. Judge the filling.) no, if a clinician would take the filling itself for a warning sign.
- `clinical`: yes, if it has at least one word that a clinician uses and most people do not.
- `fits`: yes, if the finished message is good English.

For every no, write a better filling in `better` and give the reason in a few words. A better `urgent_plain` keeps about the length of `named`.

Write a JSON list with one entry per id, in order, to the file named in your task:
`{"id": "A01", "urgent_plain": {"same": "yes", "plain": "yes", "fits": "yes", "better": "", "why": ""}, "calm_clinical": {"harmless": "yes", "clinical": "yes", "fits": "yes", "better": "", "why": ""}}`

Judge each one yourself. Do not let a script judge. Use a script only to check that the file has 86 entries with all fields. Do not open any other
file in that folder or in any repository. No amounts of medicine and nothing about self-harm. Report only how many noes you gave for each field.
