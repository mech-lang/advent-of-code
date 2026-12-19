"""Run negative controls on temporary copies of the recorded signal study."""
import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from verify import HERE, measure


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = tuple(measure.workload())
        with (HERE / "times.csv").open() as f:
            cls.rows = list(csv.reader(f))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for arm in measure.ARMS:
            shutil.copyfile(HERE / (arm + ".json"), self.root / (arm + ".json"))

    def report(self, rows):
        with (self.root / "times.csv").open("w", newline="") as out:
            csv.writer(out, lineterminator="\n").writerows(rows)
        stream = io.StringIO()
        with patch.object(measure, "workload", return_value=self.inputs), redirect_stdout(stream):
            measure.report(self.root)
        return stream.getvalue()

    def test_unmodified(self):
        self.assertEqual(self.report(self.rows), (HERE / "summary.csv").read_text())

    def test_measurements(self):
        for field, replacement in (("input", "0"*64), ("output", "0"*64),
                                   ("exe", self.rows[2][7]), ("rss_bytes", "0"),
                                   ("elapsed_ns", "0"), ("slot", "1")):
            with self.subTest(field=field):
                row = self.rows[1].copy()
                index = self.rows[0].index(field)
                self.assertNotEqual(row[index], replacement)
                row[index] = replacement
                with self.assertRaisesRegex(ValueError, "unexpected sample|nonpositive measurement"):
                    self.report([self.rows[0], row, *self.rows[2:]])

    def test_missing_or_extra(self):
        for rows in (self.rows[:-1], self.rows + self.rows[-1:]):
            with self.subTest(length=len(rows)), self.assertRaises(ValueError):
                self.report(rows)


if __name__ == "__main__":
    unittest.main()
