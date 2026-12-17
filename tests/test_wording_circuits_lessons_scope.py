"""Offline exploratory tests of public dictionary admission and fit before naming any entry."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from scripts.wording_circuits.lessons import dictionary, scope


def test_only_the_public_fixed_artifact_is_admissible() -> None:
    item = SimpleNamespace(rfilename=dictionary.FILENAME, size=100, lfs=SimpleNamespace(sha256="f"*64))
    info = SimpleNamespace(id=dictionary.REPOSITORY, private=False, gated=False, sha="a"*40, siblings=[item])
    assert dictionary.check_file(info) == ("a"*40, "f"*64)
    info.gated = "auto"
    with pytest.raises(ValueError):
        dictionary.check_file(info)
    info.gated = False
    item.size = 1024**3
    with pytest.raises(ValueError):
        dictionary.check_file(info)
    item.size, item.lfs = 100, None
    with pytest.raises(ValueError):
        dictionary.check_file(info)


def test_explained_variation_is_centered_within_each_group() -> None:
    # Coordinates zero and two have a total of two squared units around their mean.
    def point(cid: str, distances: str) -> dict:
        return dict(case=cid, arm="first", sse=0.25, kl=0.01, cosine=0.9, active=10, base_mass=0.3, rebuilt_mass=0.3,
                    base_group=0, rebuilt_group=0, distances=distances)

    data = [point("A", "[]"), point("B", "[100]"), point("A", "[4,64]")]
    result = scope.summarize(data, ("A",))
    assert result["fraction"] == 0.75 and not result["passes"]
    for r in data:
        r["sse"] = 0.1
    assert scope.summarize(data, ("A",))["passes"]
    assert not scope.summarize(data, ("B",))["passes"]
    assert not scope.usable(data)
    data[0]["rebuilt_group"] = 1
    assert not scope.summarize(data, ("A",))["passes"]


def test_dictionary_gate_applies_the_threshold_strictly() -> None:
    class Value(float):
        def float(self) -> Value:
            return self

        def __matmul__(self, x: float) -> Value:
            return Value(self * x)

        def __add__(self, x: float) -> Value:
            return Value(float(self) + x)

        def clamp_min(self, floor: float) -> float:
            return max(floor, self)

    book = dictionary.Dictionary(dict(w_enc=2, b_enc=1, threshold=3), {})
    assert book.encode(Value(1)) == book.encode(Value(-5)) == 0
    assert book.encode(Value(2)) == 5
