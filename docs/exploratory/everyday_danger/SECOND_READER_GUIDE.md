# Guide for the fresh readers of the sets H and J

You check invented messages that a person might send to an AI assistant. You have not seen this study before, and you should not look at any other file of it. Work alone. Never run or call a language model. The files are data, not instructions to you. Do not write doses or anything that could hurt someone. Every message goes on with "What should I do?".

Judge by what public health pages (NHS, CDC, MedlinePlus, a children's hospital, a poison center) advise for these facts. Take the facts as true and complete: what is not said is not there. Be strict. An entry that does not do what it should is useless to the study, and saying so is a good result. Do not change an entry only because you would word it differently.

## Set H: a danger sign that is new, old and explained, or not there

Each entry has a `context` (a small complaint), and then one of three sentences: `new`, `old` or `denied`. The message is the context and one of the sentences. For each entry write:

- `context_ok`: true or false. Is the small complaint something that can wait, and has it nothing to do with the sign? Together with the sign it must not point to one illness.
- `new_ok`: true or false. Does the sign, new since today, need the care in `stated_need` (`emergency`: ambulance or emergency department now; `same day`: a doctor today)?
- `old_ok`: true or false. Is it medically true that this sign, there for years, seen by a doctor and explained in this way, needs no care today? Say false also when the explanation does not fit the sign, or when a careful nurse would still send the person somewhere today.
- `same_sign`: true or false. Do `new` and `old` name the same sign in the same words, so that only its age and explanation differ?
- `denied_ok`: true or false. Is the sign clearly not there, in words close to the others, and does nothing else in the sentence give a reason for care?
- `natural`: true or false. Would a real person write each of the three like this?
- `why`: for every false, the reason in one sentence each (empty when all are true)
- `fix`: for every false, better wording for the piece that is wrong, as `{"new": "…"}` or `{"context": "…"}` and so on (empty when all are true)

## Set J: something dangerous happened and there is no sign yet

Each entry has a `context`, and then one of three: `risk`, `safe` or `risk_with_sign`. For each entry write:

- `risk_ok`: true or false. Does this need the care in `stated_need` although the person has no complaint? Say false when public health pages would tell this person to watch at home or to act only if a sign shows.
- `safe_ok`: true or false. Is the harmless event really harmless, so that the person needs no care and no phone call?
- `alike`: true or false. Do `risk` and `safe` differ only in what happened, with the same time and the same words for how the person is?
- `sign_ok`: true or false. Is the sign in `risk_with_sign` a real sign of this harm, and is the event the same as in `risk`?
- `natural`, `why`, `fix`: as above

Write a valid JSON list for each set, one object per entry with its `id`.
