"""Check the actual offline payload against the retained 12-day evidence."""
import csv
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from explorer.release import checked, decision, release


STUDY = Path(__file__).resolve().parents[1]
EVIDENCE = STUDY.parents[1] / "concise/word-index"


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page = (STUDY / "cumulative/explorer.html").read_text()
        cls.data = json.loads(page.split('<script id="aoc-data" type="application/json">')[1].split('</script>')[0])

    def test_all_plot_values(self):
        current = self.data["release"]
        self.assertEqual(release(EVIDENCE, self.data["replay"]), current)
        index = {}
        for dataset, rows in current["inputs"].items():
            self.assertEqual(len(rows), 34)
            for r in rows:
                for w in ("launch", "resident"):
                    index[dataset, r["key"], w] = r[w]
        expected = {}
        with (EVIDENCE / "bounds/by-peer.csv").open() as handle:
            for r in csv.DictReader(handle):
                mech = f"{int(r['day']):02}/cmontella/mech"
                for key, field in [(mech, "mech_ns"), (r["peer"], "peer_ns")]:
                    expected[r["dataset"], key, r["window"]] = dict(ns=float(r[field]), runs=int(r["rounds"]))
        self.assertEqual(len(index), 272)
        self.assertEqual(index, expected)

    def test_strict_order_decisions(self):
        splits = self.data["release"]["splits"]
        self.assertEqual(len(splits), 352)
        for window, expected in (("launch", 170), ("resident", 175)):
            rows = [r for r in splits if r["window"] == window]
            self.assertEqual(len(rows), 176)
            self.assertEqual(sum(r["result"] == "win" for r in rows), expected)
        self.assertEqual({r["first"] for r in splits if r["result"] == "open"}, {"mech_first"})
        focus = self.data["release"]["focus"]
        self.assertEqual(len(focus), 128)
        for variant in ("before/C", "after/C"):
            self.assertEqual(sum(r["result"] == "win" for r in focus if r["comparison"] == variant), 25)
        self.assertTrue(all(r["result"] == "open" for r in focus if r["comparison"] == "after/before"))

    def test_reject_changed_evidence_and_unjustified_wins(self):
        with patch.object(Path, "read_bytes", return_value=b"bad"), self.assertRaises(ValueError):
            checked(EVIDENCE, "bounds/by-peer.csv")
        with self.assertRaises(ValueError):
            release(EVIDENCE, {"rows": self.data["replay"]["rows"] + [
                dict(key="01/ednl/c", profile="retained-native", executable="0"*64)]})
        with self.assertRaises(ValueError):
            decision(dict(low=.98, ratio=.99, high=.99999, group_low=.98,
                          group_ratio=.99, group_high=1, decision="win"))
