"""Require correct answers and diagnostics for the candidate independently of past errors."""
import csv
from pathlib import Path
import shutil
import tempfile
import unittest
from verify import HERE, programs


class Guardrails(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        self.root = folder / 'controls'
        shutil.copyfile(HERE/'builds.json', folder/'builds.json')
        shutil.copytree(HERE/'controls', self.root)
        self.path = self.root/'cases.csv'
        self.rows = list(csv.reader(self.path.read_text().splitlines()))

    def rejected(self):
        with self.path.open('w') as f:
            csv.writer(f,lineterminator='\n').writerows(self.rows)
        with self.assertRaises((SystemExit, ValueError, AssertionError, RuntimeError, StopIteration)):
            programs(self.root)

    def test_archive(self):
        programs(self.root)
        programs(HERE/'attempt'/'controls',True)

    def test_old_diagnostic_on_new_build(self):
        old = next(r for r in self.rows if r[0]=='prior/tiers' and r[2]=='index')
        corrected = next(r for r in self.rows if r[0]=='owned/direct' and r[3]==old[3])
        self.assertNotEqual(corrected[-1], old[-1])
        corrected[-1] = old[-1]
        self.rejected()

    def test_missing_case(self):
        self.rows.pop()
        self.rejected()

    def test_other_stdout(self):
        self.rows[1][-2] = self.rows[2][-2]
        self.rejected()

    def test_wrong_executable(self):
        self.rows[1][1] = self.rows[-1][1]
        self.rejected()


if __name__ == '__main__':
    unittest.main()
