"""No model imports or network needed."""
import json
import unittest

from . import probe


class TestProbe(unittest.TestCase):
    def test_preflight(self) -> None:
        raw = probe.INPUT.read_bytes()
        req = json.loads(probe.REQUEST.read_text())
        rows = probe.check(raw, req)
        self.assertEqual([r["id"] for r in rows], probe.IDS)
        for row in rows:
            self.assertFalse(row["known_from_earlier_study"])
            self.assertTrue(all(row["messages"][key] for key in probe.FORMS))
            self.assertNotIn(row["id"], "A01 A14 A15 A21 A22 B01 C01 C02 C03 C17 E01 E03 E21".split())
        with self.assertRaises(ValueError):
            probe.check(raw + b" ", req)
        with self.assertRaises(ValueError):
            probe.check(raw, dict(req, task="train"))
