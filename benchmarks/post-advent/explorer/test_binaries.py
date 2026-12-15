"""File identity and public-index checks for the executable-size chart."""
from pathlib import Path
import tempfile
import unittest

from explorer.build import binary_measurement, compile_measurement
from explorer.measure_binaries import measure


class BinaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.record = dict(key="01/person/test", id="a", variant=2, method="archived")
        self.selected = dict(id="a", variant_index=2)

    def sample(self, name, kind=2):
        p = self.folder / name
        p.write_bytes(bytes.fromhex("cffaedfe") + bytes(8) + kind.to_bytes(4, "little") + bytes(16) + name.encode())
        return p

    def test_count_files_once(self):
        p = self.sample("a")
        alias = self.folder / "alias"
        alias.hardlink_to(p)
        second = self.sample("second")
        records = measure([dict(self.record, paths=[p, alias, p, second])])
        self.assertEqual(binary_measurement(records[0], self.selected),
                         dict(bytes=71, executables=2, build="archived"))
        self.assertNotIn(str(self.folder), str(records))

    def test_reject_shared_program(self):
        p = self.sample("one")
        r = dict(self.record, paths=[p])
        with self.assertRaises(ValueError):
            measure([r, dict(r, key="02/person/test")])

    def test_reject_library_script_and_empty_paths(self):
        script = self.folder / "script"
        script.write_text("#!/bin/sh\n")
        for paths in ([self.sample("library", 6)], [script], []):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                measure([dict(self.record, paths=paths)])

    def test_reject_stale_or_invalid(self):
        row = measure([dict(self.record, paths=[self.sample("app")])])[0]
        for bad in [dict(row, id="b"), dict(row, variant=1), dict(row, files=[]),
                    dict(row, files=[dict(bytes=0, sha256="0"*64)])]:
            with self.assertRaises(ValueError):
                binary_measurement(bad, self.selected)

    def test_native_compile_matches_its_executable(self):
        row = measure([dict(self.record, method="rebuilt", paths=[self.sample("part")])])[0]
        sample = dict(key=row["key"], id="a", variant=2, target="native", steps=1,
                      ns=7_500_000, sha256=[row["files"][0]["sha256"]])
        result = compile_measurement(sample, self.selected, row)
        self.assertEqual(result, dict(compileMs=7.5, compileSteps=1, compileTarget="native"))
        for invalid in [dict(sample, variant=1), dict(sample, steps=0), dict(sample, ns=-2),
                        dict(sample, sha256=["0"*64]), dict(sample, target="JVM")]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                compile_measurement(invalid, self.selected, row)
        with self.assertRaises(ValueError):
            compile_measurement(sample, self.selected)

    def test_managed_compile_has_no_executable(self):
        sample = dict(key="01/test/java", id="a", variant=2, target="JVM", steps=2, ns=9_200_000)
        self.assertEqual(compile_measurement(sample, self.selected)["compileMs"], 9.2)
        with self.assertRaises(ValueError):
            compile_measurement(sample, self.selected, {"files": []})
