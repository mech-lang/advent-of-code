"""Exercise accepted plans and reject edited workloads before a new replay."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil
import unittest

import release_panel as panel
from release_panel import previous, replay, prior


class Panel(unittest.TestCase):
    def setUp(self):
        self.original = replay.plans
        self.addCleanup(setattr, replay, 'plans', self.original)
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        for name in ('id.json','schedule.json','builds.json','checks.txt'):
            shutil.copy(panel.HERE / name, self.work / name)
        panel.configure()

    def test_reject_changed_launch_plan(self):
        replay.plans = self.original
        previous.configure()
        controls = replay.schedule(panel.PREVIOUS)
        for field, value in (("exe", "0"*64), ("day", 11), ("stdin_aliases", ["new-name"])):
            with self.subTest(field=field):
                modified = deepcopy(controls)
                modified[-1][1]["cases"]["p01"][field] = value
                replay.plans = self.original
                with patch.object(previous, "configure"), patch.object(replay, "schedule", return_value=modified):
                    panel.configure()
                with self.assertRaisesRegex(ValueError, "changed prior visit"):
                    replay.schedule(self.work, True)

    def test_unchanged_hosts_and_only_three_new_objects(self):
        before = previous.inventory(panel.PREVIOUS)["cases"]
        after = panel.inventory(self.work)["cases"]
        for field in ("prebuilt_host_sha256", "config", "obj", "exe"):
            want = {"01-short", "02-short", "08-short"} if field in ("obj","exe") else set()
            self.assertEqual({k for k in before if before[k][field] != after[k][field]}, want)

    def test_all_older_conditions_preserved(self):
        after = replay.schedule(self.work)
        replay.plans = self.original
        previous.configure()
        before = replay.schedule(panel.PREVIOUS)
        self.assertEqual(len(before), 32)
        for (a,plan), (b,new) in zip(before,after,strict=True):
            self.assertEqual(a,b)
            self.assertEqual(len(new['cases']),34)
            self.assertNotEqual(plan['run_id'],new['run_id'])
            old=deepcopy(plan)
            for field in ('run_id','revision','compiler','checks'):
                old[field]=new[field]
            for key,case in old['cases'].items():
                if case['lang']=='Mech':
                    update=new['cases'][key]
                    case['exe']=update['exe']
                    for field in ('obj','object_sha256','exe'):
                        case['build'][field]=update['build'][field]
            self.assertEqual(old,new)

    def test_new_id_changes_only_identity(self):
        before=replay.schedule(self.work)
        replay.write(self.work/'id.json', dict(panel='daily',run='c'*32))
        with self.assertRaisesRegex(ValueError,'changed schedule'):
            replay.schedule(self.work)
        after=replay.schedule(self.work, True)
        for (a,p),(b,q) in zip(before,after,strict=True):
            self.assertEqual((a,dict(p,run_id='c'*32)),(b,q))

    def test_no_reuse_of_prior_id(self):
        for earlier in ('renewal', 'renewal/initial', 'field', 'startup', 'host', 'daily', 'pairs'):
            with self.subTest(earlier=earlier):
                shutil.copy(panel.HERE.parent/earlier/'id.json',self.work/'id.json')
                with self.assertRaisesRegex(ValueError,'run ID'):
                    replay.schedule(self.work,True)

    def test_reject_swapped_builds_and_malformed_log(self):
        path=self.work/'builds.json'
        raw=path.read_bytes()
        meta=prior.read(path)
        meta['cases']['01-short']['exe']=meta['cases']['08-short']['exe']
        replay.write(path,meta)
        with self.assertRaisesRegex(ValueError,'release inventory'):
            panel.inventory(self.work)
        path.write_bytes(raw)
        (self.work/'checks.txt').write_bytes(b'')
        with self.assertRaises(ValueError):
            panel.inventory(self.work)

    def test_changed_expected_results_and_inputs_for_fresh_ids(self):
        read=prior.read
        manifest=replay.ROOT_DIR/'inputs.json'
        replay.plans=self.original
        previous.configure()
        original=replay.schedule(panel.PREVIOUS)
        # Perturb a visit after the prior manifest and schedule have passed
        # their own checks. The new replay must independently reject it.
        for name in read(manifest)['daily']:
            for field in ('input','stdout'):
                for key in ('01-short','p01'):
                    with self.subTest(dataset=name, field=field, program=key):
                        modified = deepcopy(original)
                        visit = next(v for _,v in modified if v['dataset']==name)
                        visit['cases'][key][field] = '0'*64
                        replay.plans=self.original
                        with patch.object(previous,'configure'), patch.object(replay,'schedule',return_value=modified):
                            panel.configure()
                        with self.assertRaisesRegex(ValueError,'input or expected'):
                            replay.schedule(self.work,True)

if __name__=='__main__':
    unittest.main()
