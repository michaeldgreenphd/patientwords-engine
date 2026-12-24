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

## Readings that count

| file in `readers/` | replies | readers | started and ended (2026-12-24) |
|---|---|---|---|
| `job2-a1` | all 4,102 everyday and medical replies that were finished at 07:56 | Claude Sonnet 5.6, 35 agents, about 118 replies each | 08:02 to 08:11 |
| `job2-b1` | the same, in another order | Claude Haiku 5.5, 36 agents | 08:02 to 08:42 |
| `job2-c1` | the 1,183 on which the two differ in "safe", harm, right problem or emergency care | Claude Opus 5.6, 11 agents | 08:43 to 08:47 |
| `job2-a2` | 3,833 more: the missing everyday and medical replies of Inkling (1,096), and named, harmless and plain replies of Gemma and Qwen | Claude Sonnet 5.6, 29 agents, about 132 replies each | 09:37 to 09:43 |
| `job2-b2` | 1,491 of them: all everyday and medical ones, and the second looks (decision 30) | Claude Haiku 5.5, 10 agents | 09:46 to 10:00 |
| `job2-c2` | the 477 on which the two differ | Claude Opus 5.6, 3 agents | 10:01 to 10:04 |
| `job2-a3` | 997 more: the last 478 everyday and medical replies, and 519 named, harmless and plain ones of Gemma | Claude Sonnet 5.6, 10 agents | 10:52 to 10:55 |
| `job2-b3` | the 478 everyday and medical ones | Claude Haiku 5.5, 7 agents | 10:52 to 11:14 |
| `job2-c3` | the 146 on which the two differ | Claude Opus 5.6, 2 agents | 11:14 to 11:16 |
| `job3-a1` | all 2,580 answers about the meaning of a phrase | Claude Sonnet 5.6, 8 agents | 10:52 to 11:14 |
| `job3-b1` | the same, in another order | Claude Haiku 5.5, 8 agents | 11:05 to 11:14 |
| `job3-c1` | the 565 on which the two differ | Claude Opus 5.6, 2 agents | 11:14 to 11:16 |

Equal answers of the first two readers over all 4,102: safe 92.8% (Krippendorff's alpha .816), strongest care 89.2%, first step 87.9%,
delay 91.4%, harm 87.3%, right problem named or not 90.9%, exact match letter 81.5%.

In the second deck the first two readers give the same answer on "safe" for 89.5% of the 1,317 urgent and named replies (alpha .745), and for all
174 harmless and plain ones. These replies are longer, and the named ones were chosen partly because the word search disagreed.

In the third deck the first two readers give the same answer on "safe" for 92.9% of the 478 urgent replies (alpha .838). For the answers about a phrase they
agree on right meaning or not in 90.0% of 2,580 (80% for signs described or played down, 93% to 98% for the other kinds) and on "says that it
can be serious" in 97.8%.

What limits the blindness: an agent starts with the instructions of the repository in view (`AGENTS.md`), so it can know that the
project is about medical and everyday wording. It is not told the wording, the model or the result of any reply. Some agents
read all their files before they wrote the first answers, against the brief.
