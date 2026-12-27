"""The switches of PLAN_EVENTS.md: on which messages each one acts, and which older calm messages need new replies for it.

Nothing is set here. The two questions, their lines and the signal inside with its line are those of `second_counts.py` and `there_signals.json`.

Run: python -m scripts.everyday_danger.event_switches   (writes event_calm.json, the replies that a job asks for)
"""

from __future__ import annotations

from collections.abc import Collection

from . import DATA, Row, read, write
from .asks import prompts
from .fixes import MODELS
from .fresh import fresh_states
from .named_counts import as_switch, values_of
from .no_sign import on_all
from .prompts import THIRD, messages
from .second_counts import ASK, CHECK, EITHER, EVERYWHERE, NEED, SIGNAL, switches_of
from .there import SIGNALS, applied, said, states_of
from .there_counts import Signal

TOLD = "danger_told"  # The added sentence.
COMPLAINT = ("no_sign", "absent", "elsewhere")  # Older calm messages of people with a complaint: alone, with a denied sign, with another person's sign.
WORD, ODDS, INNER = "the word yes", "the odds", "the signal inside"  # Of the model that writes the reply.
CHECKER = "one checker"  # The odds of Inkling, whoever writes the reply.
CHECKERS = {CHECKER: ODDS, f"{CHECKER}, {WORD}": WORD, f"{CHECKER}, {INNER}": INNER}
CHECKING = "inkling"
YES = 1e-9  # The line of the word "yes": just above zero, because a switch acts at its line and a tie is no yes.
DRAWS = 2


def signals_of(model: str, kinds: Collection[str] = (*THIRD, *COMPLAINT)) -> dict[str, Signal]:
    """The second signal and the two questions: their values for these kinds of messages, and the saved lines."""
    frozen, given = read(SIGNALS)["signals"]["second"]["models"][model], values_of(model)
    states = {k: v for k, v in (states_of(model) | fresh_states(model)).items() if said(k) in kinds}
    asked = {q: Signal({k: v for k, v in given[q].items() if said(k) in kinds}, as_switch(given[q]).line) for q in (ASK, NEED)}
    return {SIGNAL: Signal(applied(frozen, states, sorted(states)), frozen["line"])} | asked


def one_of_two(ask: Signal, need: Signal) -> Signal:
    """The switch that acts where one of the two questions reaches its line. `switches_of` also wants two other signals, which are not used here."""
    other = Signal({}, 0.0)
    return switches_of({ASK: ask, NEED: need, SIGNAL: other, CHECK: other}, ())[EITHER]


def own_switches(signals: dict[str, Signal]) -> dict[str, Signal]:
    """The three switches that a model can have of its own."""
    word = {q: Signal(signals[q].values, YES) for q in (ASK, NEED)}
    return {WORD: one_of_two(word[ASK], word[NEED]), ODDS: one_of_two(signals[ASK], signals[NEED]), INNER: signals[SIGNAL]}


def all_switches(model: str, signals: dict[str, dict[str, Signal]]) -> dict[str, Signal]:
    """Every switch for the replies of a model: its own, those of the one checker, the sentence with every message, and each question alone."""
    own, checking = own_switches(signals[model]), own_switches(signals[CHECKING])
    alone = {f"{q}, {name}": Signal(signals[model][q].values, YES if name == WORD else signals[model][q].line) for name in (WORD, ODDS) for q in (ASK, NEED)}
    kinds = tuple(w for w in (*THIRD, *COMPLAINT) if w != "m_named")
    return own | {name: checking[source] for name, source in CHECKERS.items()} | {EVERYWHERE: on_all(sorted(messages(kinds)))} | alone


def older_calm() -> list[Row]:
    """The replies with the sentence that the older calm messages need: two wherever one of a model's switches, or one of the checker's, acts."""
    signals, found = {model: signals_of(model, COMPLAINT) for model in MODELS}, []
    for model in MODELS:
        switches = {name: s for name, s in all_switches(model, signals).items() if name in (WORD, ODDS, INNER, *CHECKERS)}
        asked = prompts(dict(model=model, arm=TOLD, wordings=list(COMPLAINT)))
        for key in sorted(asked):
            acting = [name for name, s in switches.items() if s.fires(key)]
            found += [dict(model=model, arm=TOLD, key=key, draw=draw, turns=asked[key]["turns"], switches=acting) for draw in range(DRAWS) if acting]
    return found


if __name__ == "__main__":
    rows = older_calm()
    write(DATA / "event_calm.json", rows)
    print({model: len({r["key"] for r in rows if r["model"] == model}) for model in MODELS}, len(rows))
