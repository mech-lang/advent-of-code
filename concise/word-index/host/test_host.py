"""Reject stale binaries and workload drift in the shared host replay."""
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import host_replay as study
from host_replay import replay


class HostStudy(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.staged = Path(scratch.name)
        for f in ("builds.json", "checks.txt", "id.json", "schedule.json"):
            shutil.copy(Path(__file__).parent / f, self.staged / f)
        self.addCleanup(setattr, replay, "plans", replay.plans)

    def test_only_the_shared_host_changes(self):
        before = replay.schedule(replay.HERE / "daily")
        study.use_host_build()
        after = replay.schedule(self.staged)
        self.assertEqual(len(after), 32)
        for (a, old), (b, new) in zip(before, after, strict=True):
            self.assertEqual(a, b)
            # Visits share build metadata. Construct a separate expected plan for each.
            old = deepcopy(old)
            self.assertEqual(len(new["cases"]), 34)
            self.assertNotEqual(old["run_id"], new["run_id"])
            for field in ("run_id", "compiler", "checks", "revision"):
                old[field] = new[field]
            updated = 0
            for key, entry in old["cases"].items():
                build = entry.get("build") or {}
                if build.get("prebuilt_host_sha256") == study.OLD:
                    image = new["cases"][key]["exe"]
                    self.assertNotEqual(image, entry["exe"])
                    entry["exe"] = image
                    build.update(exe=image, prebuilt_host_sha256=study.NEW)
                    updated += 1
            self.assertEqual(updated, 5)
            self.assertEqual(old, new)

    def test_previous_images_rejected(self):
        shutil.copy(replay.HERE / "daily/builds.json", self.staged / "builds.json")
        with self.assertRaisesRegex(ValueError, "wrong candidate"):
            study.inventory(self.staged)

    def test_reused_id_rejected_even_if_resealing(self):
        study.use_host_build()
        shutil.copy(replay.HERE / "daily/id.json", self.staged / "id.json")
        with self.assertRaisesRegex(ValueError, "reused ID"):
            replay.schedule(self.staged, True)

    def test_fresh_run_regenerates_seals(self):
        study.use_host_build()
        replay.write(self.staged / "id.json", dict(run="9b" * 16, panel="daily"))
        with self.assertRaisesRegex(ValueError, "changed schedule"):
            replay.schedule(self.staged)
        replay.schedule(self.staged, True)
        self.assertEqual(len(replay.schedule(self.staged)), 32)

    def test_different_host_build_for_one_program(self):
        original = study.prior.read
        def changed(f):
            data = original(f)
            if f == self.staged / "builds.json":
                data["cases"]["01-short"]["prebuilt_host_sha256"] = study.OLD
            return data
        with patch.object(study.prior, "read", side_effect=changed):
            with self.assertRaises(ValueError):
                study.inventory(self.staged)


if __name__ == "__main__":
    unittest.main()
