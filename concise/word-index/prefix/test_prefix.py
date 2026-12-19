"""Run the shared signal faults and perturb the host and application identities."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from verify import HERE, admit
from test_evidence import EvidenceTests


class IdentityTests(unittest.TestCase):
    def test_reject(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("private.csv", "cases.csv", "faults.csv", "base.json", "buffer.json"):
                shutil.copyfile(HERE / name, root / name)
            for arm, field in (("base", "exe"), ("buffer", "obj"), ("buffer", "exe"), ("buffer", "host")):
                with self.subTest(arm=arm, field=field):
                    images = json.loads((HERE / "images.json").read_text())
                    images[arm]["02-short"][field] = images[arm]["01-short"][field]
                    (root / "images.json").write_text(json.dumps(images))
                    with self.assertRaises(ValueError):
                        admit(root)


if __name__ == "__main__":
    unittest.main()
