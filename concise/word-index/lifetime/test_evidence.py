"""Controls for the two independent error checks and the paired estimator."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest

from verify import HERE, FAMILY, comparison, public_cases


class StudyTests(unittest.TestCase):
    def test_direction_and_units(self):
        self.assertEqual(FAMILY, 48)
        a = [2_000, 4_000]*512
        b = [1_000, 2_000]*512
        self.assertEqual(comparison(a, b), (3, 1.5, -1.5, 0.5, 0.5, 0.5))
        self.assertEqual(comparison(b, a), (1.5, 3, 1.5, 2, 2, 2))

    def test_bad_pair(self):
        for xs in ([1]*1023, [1]*1023+[0], [1]*1023+[-1]):
            with self.subTest(n=len(xs), last=xs[-1]), self.assertRaises(ValueError):
                comparison(xs, [1]*1024)

    def test_public_results(self):
        with TemporaryDirectory() as td:
            dest = Path(td)
            for name in ("builds.json", "scanned.json", "terminal.json", "cases.csv", "faults.csv"):
                shutil.copyfile(HERE / name, dest / name)
            public_cases(dest)
            for name, expected in (("cases.csv", "wrong signal"), ("faults.csv", "fault output")):
                p = dest / name
                rows = p.read_text().splitlines()
                original = rows[-1]
                rows[-1] = original.rsplit(",", 1)[0] + "," + "0"*64
                p.write_text("\n".join(rows) + "\n")
                with self.assertRaisesRegex(ValueError, expected):
                    public_cases(dest)
                shutil.copyfile(HERE / name, p)


if __name__ == "__main__":
    unittest.main()
