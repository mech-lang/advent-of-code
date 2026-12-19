"""Check inventories and reject changed protocols before reading any timings."""
from collections import Counter
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import replay as run


class Replay(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)
        for name in ("builds.json", "checks.txt", "id.json", "schedule.json"):
            copyfile(run.HERE / "pairs" / name, self.data / name)

    def test_controls_match_exact_binaries(self):
        revisions = set()
        counts = Counter()
        variants = {
            "candidate": ("new", "C"),
            "previous": ("old", "C"),
            "mech-self": ("new", "new"),
            "c-self": ("C", "C"),
            "ab": ("new", "old"),
        }
        for _, p in run.schedule(self.data):
            counts[p["mode"], p["arm"]] += 1
            a, b = (p["cases"][slot] for slot in (run.M, run.C))
            self.assertEqual((a["variant"], b["variant"]), variants[p["arm"]])
            self.assertEqual(a["input"], b["input"])
            self.assertEqual(a["exe"] == b["exe"], p["arm"].endswith("-self"))
            revisions.update((x["variant"], x["exe"]) for x in (a, b))
        self.assertEqual(len(revisions), 3)
        self.assertEqual(counts, {(mode, arm): 32 for mode in run.MODES for arm in variants})

    def test_candidate_substitution(self):
        meta = run.prior.read(self.data / "builds.json")
        meta["cases"][run.M]["exe"] = meta["cases"]["02-short"]["exe"]
        run.write(self.data / "builds.json", meta)
        with self.assertRaisesRegex(ValueError, "candidate changed"):
            run.schedule(self.data)

    def test_private_replay_cannot_change_workloads(self):
        for field in ("input", "stdout", "exe"):
            with self.subTest(field=field):
                trials = list(run.prior.visits(run.prior.HERE))
                trials[0][1]["cases"][run.C][field] = "0" * 64
                with patch.object(run.prior, "visits", return_value=trials):
                    with self.assertRaisesRegex(ValueError, "changed schedule"):
                        run.schedule(self.data)

    def test_visit_order_matters(self):
        schedule = run.prior.read(self.data / "schedule.json")
        run.write(self.data / "schedule.json", dict(reversed(schedule.items())))
        with self.assertRaisesRegex(ValueError, "changed schedule"):
            run.schedule(self.data)

    def test_missing_measurements_rejected(self):
        with self.assertRaisesRegex(ValueError, "wrong order balance"):
            run.paired({("original", 1, "launch", "mixed/candidate"): ([3], [4], [True])}, [])

    def test_intervals_must_agree(self):
        # Sparse outliers across groups can leave the individual and grouped
        # bounds on different sides. Check that a partial win stays open.
        samples = {}
        for dataset in range(4):
            for mode in run.MODES:
                for arm in run.ARMS:
                    for window in ("launch", "resident"):
                        samples[dataset, 1, window, mode + "/" + arm] = (
                            [98] * 2048, [100] * 2048, [True, False] * 1024
                        )
        def bounds(values, family):
            self.assertEqual(family, 160)
            return (0.97, 0.98, 1.01 if len(values) == 32 else 0.99)
        with patch.object(run, "interval", side_effect=bounds):
            rows = run.paired(samples, [])["pairs.csv"]
        self.assertEqual(Counter(row["outcome"] for row in rows), {"open": 160})


if __name__ == "__main__":
    main()
