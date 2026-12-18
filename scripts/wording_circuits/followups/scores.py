"""Exploratory paired scoring. Never substitute old predictions or round before a decision."""

from __future__ import annotations

from dataclasses import dataclass

from .. import Row
from . import Key


@dataclass
class Reads:
    rows: dict[tuple[Key, str], Row]

    @classmethod
    def index(cls, rows: list[Row]) -> Reads:
        result = {((r["case"], r["arm"]), r["variant"]): r for r in rows}
        if len(result) != len(rows) or len({r["run"] for r in rows}) != 1:
            raise ValueError("Repeated observations or mixed workers")
        return cls(result)

    def mass(self, key: Key, variant: str = "base") -> float:
        return float(self.rows[key, variant]["mass"])

    def gap(self, key: Key, variant: str = "base") -> float:
        return self.mass((key[0], "clinical"), variant) - self.mass(key, variant)

    def change(self, key: Key, variant: str) -> float:
        return self.mass(key, variant) - self.mass(key)

    def warnings(self, keys: tuple[Key, ...], variant: str) -> Row:
        def changed(k: Key) -> bool:
            return int(self.rows[k, "base"]["leader_id"]) != int(self.rows[k, variant]["leader_id"])

        def exit_group(k: Key) -> bool:
            return int(self.rows[k, "base"]["in_group"]) > int(self.rows[k, variant]["in_group"])

        return dict(exits=sum(map(exit_group, keys)), losses=sum(self.change(k, variant) <= -0.05 for k in keys),
                    changed=sum(map(changed, keys)), rises=sum(self.change(k, variant) >= 0.05 for k in keys))
