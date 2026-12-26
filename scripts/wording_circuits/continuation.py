"""Protect the partial exploratory B1 table when measuring its remaining layers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from . import CONTROL, COUNT, Row
from .readout import compact
from .transfer import planned

BASE_KEYS = ("frame", "donor", "metric", "gap", "ref_mass", "changed_mass",
             "ref_length", "changed_length", "ref_span", "changed_span", "ref_starts", "changed_starts")


def fingerprint(bases: list[Row]) -> str:
    """Compare unrounded numbers, token spans and both answer records across all frames."""
    ordered = sorted(bases, key=lambda row: int(row["frame"]))
    if [int(r["frame"]) for r in ordered] != list(range(1, COUNT + 1)):
        raise ValueError("Expected the full baseline set")
    payload = compact([[str(row[k]) for k in BASE_KEYS] for row in ordered])
    return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class Remaining:
    source: str
    digest: str
    cells: set[tuple[int, int]]

    @classmethod
    def from_rows(cls, rows: list[Row], source: str) -> Remaining:
        """Allow one continuation only, after all controls and before the last case."""
        earlier = [r for r in rows if r["case"] == "B1"]
        if (not isinstance(source, str) or not source.isdigit() or {r["run"] for r in earlier} != {source}
                or any(r["case"] == CONTROL for r in rows)):
            raise ValueError("Unexpected source for unfinished B1 layers")
        available = {(int(r["frame"]), r["site"], str(r["layer"])) for r in earlier}
        missing = {(f, site, layer) for f in range(1, COUNT + 1) for site, layer in planned("B1")} - available
        if not missing or any(site != "final" for _, site, _ in missing):
            raise ValueError("Expected only missing final-position tests")
        digest = fingerprint([r for r in earlier if r["site"] == "base"])
        return cls(source, digest, {(f, int(layer)) for f, _, layer in missing})

    def verify(self, rows: list[Row], status: Row) -> None:
        """Do not accept any new cell without evidence that all baselines matched."""
        check = status.get("baseline_check", {})
        if rows and (check.get("original") != self.digest or check.get("repeated") != self.digest):
            raise ValueError("Missing proof of identical baselines")
        observed = {(int(r["frame"]), int(r["layer"])) for r in rows}
        if (not observed <= self.cells or len(observed) != len(rows)
                or any(r["case"] != "B1" or r["site"] != "final" or r["run"] == self.source for r in rows)):
            raise ValueError("Only previously missing B1 cells may be appended")
