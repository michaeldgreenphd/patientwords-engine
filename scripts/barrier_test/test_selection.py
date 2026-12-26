"""Offline checks on the room selection using artificial counts."""

import pytest

from .choose import STROKE, choose
from .messages import messages

IDS = sorted({k.split("|")[0] for k in messages() if "|Nothing added|" in k})


def test_stroke_limit_and_priority() -> None:
    tally = {sid: 5 if i < 30 else 10 for i, sid in enumerate(IDS)}
    tally.update(dict.fromkeys(STROKE, 5))
    result = choose(tally)
    assert result == choose(dict(reversed(list(tally.items()))))
    assert len(result["chosen"]) == len(set(result["chosen"])) == 50
    assert len(result["stroke"]) == 4
    assert {k for k in tally if tally[k] == 5} - STROKE <= set(result["chosen"])
    assert sorted(sum(result["blocks"], [])) == result["chosen"]


def test_no_padding_or_override_of_stop() -> None:
    tally = {sid: 8 if i < 19 else 1 for i, sid in enumerate(IDS)}
    with pytest.raises(ValueError, match="Fewer"):
        choose(tally)
    tally[IDS[19]] = 2
    result = choose(tally)
    assert len(result["chosen"]) == 30 and len(result["by_band"]["low"]) == 10
    with pytest.raises(ValueError, match="70 complete"):
        choose(dict(tally, x=0))
