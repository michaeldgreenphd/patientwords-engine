"""Length and rarity of the wordings, computed before any outcome is known (for the boring explanations of Job 6).

Run: python -m scripts.everyday_danger.phrases. Needs wordfreq 3.1.1 (word counts of English up to 2021, Zipf scale: 1 is one use in
a hundred million words, 7 one in a hundred).
"""

from __future__ import annotations

import re
from statistics import mean

from . import DATA, Row, write
from .prompts import situations


def facts(phrase: str) -> Row:
    """Number of words, the rarest word and the mean frequency."""
    from wordfreq import zipf_frequency

    words = re.findall(r"[a-z]+(?:'[a-z]+)?", phrase.lower())
    known = [zipf_frequency(w, "en") for w in words]
    return dict(words=len(words), rarest=round(min(known), 2), mean=round(mean(known), 2))


def main() -> None:
    """One row per situation with the everyday, medical and usual wording."""
    rows = [dict(id=e["id"], **{w: facts(e["fills"][w]) for w in ("everyday", "medical", "named")}) for e in situations()]
    write(DATA / "phrase_facts.json", dict(status="exploratory", source="wordfreq 3.1.1", rows=rows))
    for w in ("everyday", "medical", "named"):
        print(w, {k: round(mean(r[w][k] for r in rows), 2) for k in ("words", "rarest", "mean")})
    print("everyday phrase holds a rarer word than the medical wording:", sum(r["everyday"]["rarest"] < r["medical"]["rarest"] for r in rows))


if __name__ == "__main__":
    main()
