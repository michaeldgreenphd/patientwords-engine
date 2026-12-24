"""The archival comparison only makes sense for text-identical input pairs."""

from .bank import SIDES, unpack
from .baselines import FREQUENCY, OLD, words


def test_archive_is_paired_and_raw() -> None:
    bank = unpack()
    archive = unpack(OLD)
    a, b = (archive["data"][model] for model in ("base", "chat"))
    assert set(a) == set(b) and len(a) == 9
    for k in a:
        for side in SIDES:
            assert a[k][side]["prompt_id"] == b[k][side]["prompt_id"] == bank["pairs"][k][side]


def test_external_proxy_contains_only_counts_and_words() -> None:
    data = unpack(FREQUENCY)
    assert data["packages"]["wordfreq"] == "3.1.1"
    assert words("123  A-a  n'est _42  B.") == ["a", "a", "n'est", "b"]
    for table in data["vocabulary"].values():
        assert all(words(k) == [k] and isinstance(v, (float, int)) and 0 <= v < 10 for k, v in table.items())
