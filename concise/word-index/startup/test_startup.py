"""The new replay may change only the release build and host identity."""
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import startup_replay as study
from startup_replay import replay, previous, prior


class TestStartup(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name)
        for f in ("builds.json", "checks.txt", "id.json", "schedule.json"):
            shutil.copy(study.HERE / f, self.path / f)
        self.addCleanup(setattr, replay, "plans", replay.plans)
        self.original = replay.plans
        study.use_startup_build()

    def test_preserves_all_workloads_orders_and_peers(self):
        after = replay.schedule(self.path)
        replay.plans = self.original
        previous.use_host_build()
        before = replay.schedule(study.PREVIOUS)
        self.assertEqual(len(after), 32)
        for (a, old), (b, new) in zip(before, after, strict=True):
            old = deepcopy(old)
            self.assertEqual(a, b)
            self.assertEqual(len(new["cases"]), 34)
            self.assertNotEqual(old["run_id"], new["run_id"])
            for field in ("run_id", "compiler", "checks", "revision"):
                old[field] = new[field]
            changed = scoped = 0
            for key, entry in old["cases"].items():
                if entry["lang"] != "Mech":
                    continue
                candidate = new["cases"][key]
                changed += candidate["exe"] != entry["exe"]
                scoped += candidate["build"]["prebuilt_host_sha256"] == study.SMALL
                entry["exe"] = candidate["exe"]
                entry["build"].update(exe=candidate["exe"],
                    prebuilt_host_sha256=candidate["build"]["prebuilt_host_sha256"])
            self.assertEqual((changed, scoped), (11, 5))
            self.assertEqual(old, new)

    def test_old_build_inventory_rejected(self):
        shutil.copy(study.PREVIOUS / "builds.json", self.path / "builds.json")
        with self.assertRaisesRegex(ValueError, "different candidate"):
            study.inventory(self.path)

    def test_drift_after_digest_check_rejected(self):
        read = prior.read
        for field in ("prebuilt_host_sha256", "obj", "source", "config"):
            def swap(f):
                row = read(f)
                if f == self.path / "builds.json":
                    row["cases"]["01-short"][field] = "0" * 64
                return row
            with self.subTest(field=field), patch.object(prior, "read", side_effect=swap):
                with self.assertRaises(ValueError):
                    study.inventory(self.path)

    def test_run_ids_and_seals(self):
        before = replay.schedule(self.path)
        shutil.copy(study.PREVIOUS / "id.json", self.path / "id.json")
        with self.assertRaisesRegex(ValueError, "reused ID"):
            replay.schedule(self.path, True)
        replay.write(self.path / "id.json", dict(panel="daily", run="a"*32))
        with self.assertRaisesRegex(ValueError, "changed schedule"):
            replay.schedule(self.path)
        fresh = replay.schedule(self.path, True)
        for (a, old), (b, new) in zip(before, fresh, strict=True):
            self.assertEqual(a, b)
            self.assertEqual(dict(old, run_id="a"*32), new)

    def test_direct_edit_of_frozen_schedule(self):
        record = prior.read(self.path / "schedule.json")
        record[next(iter(record))] = "f" * 64
        replay.write(self.path / "schedule.json", record)
        with self.assertRaisesRegex(ValueError, "changed schedule"):
            replay.schedule(self.path)


if __name__ == "__main__":
    unittest.main()
