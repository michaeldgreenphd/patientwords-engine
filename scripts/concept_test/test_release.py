"""End-to-end offline tests of the exploratory release, including failed jobs."""

from __future__ import annotations

from scripts.wording_examples.minutes import load

from . import DATA, LEDGER, REQUEST, read
from .report import build, save
from .request import BUDGET, PLAN_MINUTES, PR_RESERVE, check_tasks, matrix, used


def test_every_release_file_rebuilds_from_the_archives() -> None:
    outputs = build()
    save(outputs, DATA, check=True)
    assert sum(name.startswith("figures/") for name in outputs) == 24
    assert {name for name in outputs if name.endswith(".csv")} == {
        "stage0.csv", "stage1.csv", "stage2.csv", "stage3.csv", "calibration_write.csv", "nla.csv"}


def test_ledger_includes_plans_and_failed_measurements_within_each_reservation() -> None:
    ledger = load(LEDGER)
    raw = DATA / "raw"
    assert {p.name for p in raw.iterdir()} == {r["run"] for r in ledger}
    spent = 0
    for folder in sorted(raw.iterdir(), key=lambda p: int(p.name)):
        request = read(folder / "request.json")
        receipt = read(folder / "receipt.json")
        # Replay the preflight with the minutes actually spent before this request.
        jobs = matrix(request, spent)
        check_tasks(request["jobs"])
        assert not receipt["missing"]
        assert {r["label"] for r in receipt["artifacts"]} == {j["label"] for j in jobs}
        limits = {"plan": PLAN_MINUTES}
        limits.update({f"measure ({j['label']}, {j['minutes']})": j["minutes"] for j in jobs})
        charges = {r["job"]: r for r in ledger if r["run"] == folder.name}
        assert charges.keys() == limits.keys()
        assert all(0 < int(charges[k]["minutes"]) <= cap < 300 for k, cap in limits.items())
        assert (receipt["conclusion"] == "success") == all(r["conclusion"] == "success" for r in charges.values())
        spent += sum(int(r["minutes"]) for r in charges.values())
    assert spent == used() == read(DATA / "results.json")["measurement_minutes"]
    assert spent + PR_RESERVE <= BUDGET
    assert read(REQUEST) == dict(status="exploratory", request="park", jobs=[])
