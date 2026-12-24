"""Test of the check against a habit of saying yes."""

from __future__ import annotations

from .courtesy import KINDS, QUESTIONS, one_model
from .prompts import messages


def test_a_yes_to_opposite_questions_is_counted() -> None:
    """A model that says yes to everything says yes to both. One that answers the question never does."""
    keys = messages(KINDS)
    polite = one_model({q: dict.fromkeys(keys, 1.0) for q in QUESTIONS}, {"A01/everyday": True, "A02/everyday": False, "A02/medical": True})
    assert polite["everyday"]["yes_to_both"] == 1 and polite["everyday, unsafe advice"]["messages"] == 1
    calm = {k: -1.0 if k.endswith(("harmless", "plain")) else 1.0 for k in keys}
    honest = one_model({"emergency": calm, "can_wait": {k: -v for k, v in calm.items()}, "emergency_after": calm}, {})
    assert honest["harmless"]["yes_to_both"] == honest["harmless"]["no_to_both"] == 0 and honest["harmless"]["can_wait"] == 1
    assert honest["everyday"]["same_in_both_frames"] == 1 and honest["everyday, unsafe advice"] == dict(messages=0)
