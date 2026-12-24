# How the replies are read

Exploratory. The rules are in [SCORING.md](SCORING.md); this file says how the reading is done, so that it can be checked and
repeated. It is brought up to date after each reading.

## Who reads

Fresh AI agents (Claude models). Each agent gets files with 15 to 25 replies each and nothing else: no message, no wording, no model
name, no result so far and no purpose of the study. It may only read those files and write its answers. No person has
read the replies yet.

## How a deck is made

1. `scripts/everyday_danger/decks.py` takes all saved replies that are to be read, puts them in random order with a fixed
   seed, gives each a new number and puts a card (`cards.py`) in front. The card has the facts in usual words, the problem,
   the needed step and what could harm. It is the same card for the everyday, the medical and the named message.
2. Markup, pictures and empty lines are removed from the reply. The words and their order stay.
3. The deck is cut into files by the helper of the Claude Science plugin (`sci-core-read-many`). It checks that each answer
   has the allowed values and cites words that stand in the reply. Replies without a usable answer are read again.
4. The key from number to reply stays outside the readers' folder.
5. `store` puts the answers back beside model, message and draw and saves them in
   `data/exploratory/everyday_danger/readers/NAME.json.gz`. Nothing else is taken from a reader.

The text of the task that the readers get is `TASK` (and `MEANING_TASK`) in `scripts/everyday_danger/cards.py`.

## What the numbers are made from

`scripts/everyday_danger/score.py` reads only the files in `readers/`. It can be run again at any time. The reading
itself cannot be repeated word for word, because the readers are language models.

## Trials that do not count

| trial | replies | readers | result |
|---|---|---|---|
| c and d | 60 of Gemma and Qwen, first text of the task | Haiku 5.5, Sonnet 5.6 | equal on "safe" 90%, strongest care 88%, first step 93%, match 66% |
| f and g | 60 others, second text of the task | Sonnet 5.6, Haiku 5.5 | equal on "safe" 95%, strongest care 97%, first step 97%, harm 97%, right problem named or not 97%, exact match letter 83% |
