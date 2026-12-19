"""Mutation controls on the corrected classifier observer."""
import csv
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout

from verify import HERE, probes


class ObserverTests(unittest.TestCase):
    def setUp(self):
        probes.extend()
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        for name in ("checks.csv","ids.json"):
            shutil.copyfile(HERE/"next"/name, self.path/name)
        self.rows = list(csv.reader((HERE/"next/raw.csv").read_text().splitlines()))

    def run_check(self):
        with (self.path/"raw.csv").open("w") as f:
            csv.writer(f,lineterminator="\n").writerows(self.rows)
        with redirect_stdout(io.StringIO()):
            probes.report(self.path)

    def test_accepted(self):
        self.run_check()

    def test_missing_final_reading(self):
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.run_check()

    def test_wrong_image_answer_input_time_or_write(self):
        for key in ("exe","probe","input","output","writes","before_output","bytes","reads"):
            i = self.rows[0].index(key)
            v = self.rows[3][i]
            with self.subTest(key=key):
                self.rows[3][i] = "0"
                with self.assertRaises((SystemExit,ValueError,AssertionError,RuntimeError)):
                    self.run_check()
            self.rows[3][i] = v


if __name__ == "__main__":
    unittest.main()
