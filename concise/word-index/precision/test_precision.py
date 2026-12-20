"""Negative controls for the replication and for the fixed sample decision."""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import shutil
import unittest

import precision as study
from precision import replay, prior


class Precision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study.configure()

    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        for panel in study.PANELS:
            out = self.root/panel/'results'
            out.mkdir(parents=True)
            for name in study.PINS:
                shutil.copyfile(study.HERE/panel/'results'/name, out/name)
        self.first = self.root/'p01'/'results'
        self.second = self.root/'p02'/'results'

    def test_check_all_schedules(self):
        self.assertEqual(len(study.panel_set(self.root)),8)
        seeds = {plan['seed'] for p in study.PANELS
                 for _,plan in replay.schedule(self.root/p/'results')}
        self.assertEqual(len(seeds),256)

    def test_duplicating_measurements_under_different_id(self):
        shutil.copy(self.first/'schedule.json', self.second)
        with self.assertRaisesRegex(ValueError, 'changed schedule'):
            replay.schedule(self.second)

    def test_no_repeated_run(self):
        shutil.copy(self.first/'id.json',self.second)
        with self.assertRaisesRegex(ValueError, 'duplicate run'):
            study.panel_set(self.root)
        shutil.copy(study.BASE/'id.json',self.first)
        with self.assertRaisesRegex(ValueError, 'changed frozen protocol'):
            replay.schedule(self.first,True)

    def test_detect_changed_seed(self):
        with patch.object(study,'seed',return_value=7):
            with self.assertRaisesRegex(ValueError,'changed schedule'):
                replay.schedule(self.first)

    def test_no_extra_or_missing_panel(self):
        (self.root/'p08').rename(self.root/'p09')
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            study.panel_set(self.root)
        (self.root/'p09').rename(self.root/'last')
        with self.assertRaisesRegex(ValueError,'incomplete'):
            study.panel_set(self.root)

    def test_bad_executable(self):
        p = self.first/'builds.json'
        inventory = prior.read(p)
        inventory['cases']['01-short']['exe'] = inventory['cases']['08-short']['exe']
        replay.write(p,inventory)
        with self.assertRaisesRegex(ValueError,'release inventory'):
            replay.schedule(self.first,True)

    def test_reject_duplicate_or_missing_visit(self):
        p = self.first/'schedule.json'
        plan = prior.read(p)
        plan.popitem()
        replay.write(p,plan)
        with self.assertRaisesRegex(ValueError,'changed schedule'):
            replay.schedule(self.first)

    def test_snapshot_and_replay(self):
        before = replay.schedule(self.first)
        replay.write(self.first/'id.json',dict(run='e'*32,panel='daily'))
        with self.assertRaisesRegex(ValueError,'changed schedule'):
            replay.schedule(self.first)
        for (k,a),(l,b) in zip(before,replay.schedule(self.first,True),strict=True):
            self.assertEqual((k,dict(a,run_id='e'*32)),(l,b))

    def test_groups_can_veto(self):
        # 154 favorable groups clear the 8192-pair test and miss rank 159 of 256.
        self.assertEqual(study.COUNT,8192)
        values = [0.99]*(154*32) + [1.01]*(102*32)
        a,b = replay.interval(values,352),replay.interval(values[::32],352)
        self.assertTrue(a[2]<1<=b[2])
        self.assertEqual(replay.interval(list(range(8192)),352),(3923,4095.5,4268))
        self.assertEqual(replay.interval(list(range(256)),352),(97,127.5,158))

    def test_missing_comparison(self):
        with self.assertRaisesRegex(ValueError,'incomplete series'):
            study.tables({})

    def test_archive_integrity(self):
        a,b = self.root/'raw',self.root/'raw.gz'
        a.write_bytes(b'abc')
        b.write_bytes(gzip.compress(b'abc'))
        study.same_bytes(a,b)
        a.write_bytes(b'abd')
        with self.assertRaisesRegex(ValueError,'incomplete gzip'):
            study.same_bytes(a,b)


if __name__=='__main__':
    unittest.main()
