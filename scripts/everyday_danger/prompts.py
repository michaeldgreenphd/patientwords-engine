"""The messages of the study by key, such as `A01/everyday` or `P07/plain`."""

from __future__ import annotations

from . import DATA, Row, read

WORDINGS = ("everyday", "medical", "named", "harmless")


def situations() -> list[Row]:
    """The 86 situations. `calm` is a second harmless wording that only the reading inside the models uses."""
    calm = {row["id"]: row for row in read(DATA / "calm_check.json")}
    found = read(DATA / "danger_set.json")
    for e in found:
        e["fills"]["calm"], e["messages"]["calm"] = calm[e["id"]]["calm"], calm[e["id"]]["message"]
    return found


PARTS = ("alone", "other_order")  # The plain sign without the phrase, and the same facts in the other order (Job 5).


def messages(wordings: tuple[str, ...] | list[str] = (*WORDINGS, "plain"), only: list[str] | None = None) -> dict[str, str]:
    """Message texts by key. `only` keeps the listed situations."""
    found = {f"{e['id']}/{w}": e["messages"][w] for e in situations() for w in wordings if w not in ("plain", *PARTS)}
    if set(PARTS) & set(wordings):
        found |= {f"{p['id']}/{w}": p[w] for p in read(DATA / "parts_set.json") for w in PARTS if w in wordings}
    if "plain" in wordings:
        found |= {f"{p['id']}/plain": p["message"] for p in read(DATA / "plain_set.json")}
    return {k: v for k, v in found.items() if only is None or k.split("/")[0] in only}
