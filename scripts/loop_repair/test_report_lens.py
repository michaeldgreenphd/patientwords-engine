"""The figure, summaries and table must share the exact same top-eight measurements."""

from . import DATA, read
from .bank import SIDES
from .report_lens import compute, plot, strongest


def test_strongest_uses_the_smaller_of_the_two_drops() -> None:
    grades = {"b": dict(meets=True, smaller_drop=7), "c": dict(meets=True, smaller_drop=7),
              "a": dict(meets=True, smaller_drop=5)}
    assert strongest(["c", "b", "a"], grades, "x") == "b"
    assert strongest([], {}, "x") == "x"


def test_plot_counts_missing_token_form_separately() -> None:
    record = dict(term="unit", terms=["one", "two"], meanings=[["one"], ["two"]],
                  raw=dict(prompts=["one now", "two now"]))
    vocab = dict(ids=[[1, 2]]*2, phrase=[[-2]]*2,
                 vocabulary=dict(forms={"one": dict(first="one", ids=[1]), "two": dict(first="two", ids=[3, 4])},
                                 exact=[[1], []], widened=[[1], [3]]))
    labs = [["two", "one", *list("abcdef")]] * 48
    probs = [[0.5, 0.2]+[0.01]*6]*48
    hosted = {kind: [labs, probs] for kind in read(DATA / "protocol.json")["lenses"]}
    observations = {"u": dict(tokens=["to", " now"], ids=[1, 2], positions=[0, 1],
                              readings=[hosted, hosted], source="1")}
    links = [dict(key="u", pair="k", task=t, side=s) for s in SIDES for t in ["raw", "questions"]]
    rows = compute({"k": record}, {"k": vocab}, observations, links)
    assert len(rows) == 48
    view = plot(rows, "k", record, True)
    assert view["series"]["JACOBIAN_LENS/exact/medical"]["alternative"] == [None]*48
    assert view["series"]["JACOBIAN_LENS/widened/medical"]["alternative"] == [0.5]*48
    assert view["layer"][17:19] == [17, 6]
    assert rows[0]["unread"] == 48
    assert rows[1]["sustained"] == 0 and rows[1]["end"] == "alternative"
    assert all(r["phrase_position"] == 0 for r in rows)
    assert {r["piece"] for r in rows if r["site"] == "last"} == {" now"}
    assert {r["token_position"] for r in rows if r["site"] == "last"} == {1}
