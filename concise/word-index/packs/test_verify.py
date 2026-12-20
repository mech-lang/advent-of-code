"""Corrupt one retained observation at a time without modifying the archive."""
import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from verify import HERE, probe


class Controls(unittest.TestCase):
    def test_probes(self):
        for here, leaf, report, pins in [
            (HERE, "profile.csv", probe.day.report, ["probes.json", "stock", "packed"]),
            (HERE/"transfer", "raw.csv", probe.transfer, ["ids.json", "checks.csv"])
        ]:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for name in pins:
                    (root/name).symlink_to(here/name)
                data = (here/leaf).read_text()
                dest = root/leaf
                dest.write_text(data)
                with redirect_stdout(io.StringIO()):
                    report(root)
                header, first, rest = data.split("\n", 2)
                for field in ["arm", "position", "input", "output", "exe", "probe", "before_output"]:
                    with self.subTest(stream=leaf, field=field):
                        record = next(csv.DictReader([header, first]))
                        record[field] = record["eof"] if field=="before_output" else "-1"
                        dest.write_text(header+"\n"+",".join(record.values())+"\n"+rest)
                        with self.assertRaises(ValueError):
                            report(root)
                for delta in ["", first+"\n"+first+"\n"]:
                    with self.subTest(stream=leaf, length=len(delta)):
                        dest.write_text(header+"\n"+delta+rest)
                        with self.assertRaises(ValueError):
                            report(root)


if __name__=="__main__":
    unittest.main()
