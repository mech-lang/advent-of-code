"""Run without any private puzzle inputs, peer sources or executables."""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from balanced_collect import schedules
from balanced_inputs import DAYS
from balanced_report import compare, counts, events
from balanced_study import (ROOT_DIR, STUDIES, baseline, check_plan, pt, read, stage,
                            visit_plans, write)


class BalancedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = check_plan(ROOT_DIR)
        cls.inputs = read(ROOT_DIR, 'inputs.json')

    def test_expected_visits(self):
        self.assertEqual(schedules(ROOT_DIR), self.base)
        for study, n in [('daily', 32), ('mazes', 200), ('extra', 96)]:
            source = dict(self.base, run_id='1'*32)
            visits = list(visit_plans(source, self.inputs, study))
            self.assertEqual(len(visits), n)
            self.assertTrue(all(v['run_id'] == source['run_id'] for _, _, v in visits))

    def test_reseal_wrong_base(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for field in ['rounds', 'seed', 'compiler', 'tools', 'input', 'stdout', 'exe', 'adapter']:
                candidate = deepcopy(self.base)
                scope = candidate if field in candidate else candidate['cases']['10-short']
                scope[field] = '0' * 64
                write(root/'plan.json', candidate)
                (root/'pin').write_text(pt.seal(candidate))
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'another program'):
                    baseline(root)

    def test_all_fixtures(self):
        count = 0
        data = deepcopy(self.inputs)
        for study, values in data.items():
            groups = values.values() if study == 'daily' else [values]
            for group in groups:
                for key, pair in group.items():
                    for field in ('input', 'stdout'):
                        old = pair[field]
                        pair[field] = '0' * 64
                        with self.subTest(study=study, key=key, field=field):
                            with self.assertRaisesRegex(ValueError, 'different input or expected answer'):
                                next(visit_plans(self.base, data, study))
                        pair[field] = old
                        count += 1
        self.assertEqual(count, 420)

    def test_consistent_change_to_both_images(self):
        # Same modified input or answer for both participants, including the two
        # new datasets. Neither stage nor report may trust a local plan alone.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('plan.json', 'checks.txt', 'pin'):
                (root/name).write_bytes((ROOT_DIR/name).read_bytes())
            for field in ('input', 'stdout'):
                for label in DAYS:
                    data = deepcopy(self.inputs)
                    for key, c in self.base['cases'].items():
                        if c['day'] == 10:
                            data['daily'][label][key][field] = '1' * 64
                    write(root/'inputs.json', data)
                    with self.assertRaisesRegex(ValueError, 'different input or expected answer'):
                        stage(root, root, Path('/private/tmp/unwritten-balanced-negative-check'))
                    with self.assertRaisesRegex(ValueError, 'different input or expected answer'):
                        schedules(root)

    def test_schedule_change(self):
        for study, (seed, blocks, rounds) in STUDIES.items():
            for changed in [(seed+1, blocks, rounds), (seed, blocks-1, rounds), (seed, blocks, rounds+2)]:
                with patch.dict(STUDIES, {study: changed}):
                    with self.assertRaisesRegex(ValueError, 'changed visit'):
                        next(visit_plans(self.base, self.inputs, study))

    def test_bad_records(self):
        _, _, plan = next(visit_plans(self.base, self.inputs, 'daily'))
        pin = pt.seal(plan)
        event = next(pt.schedule(plan))
        case = plan['cases'][event[-1]]
        for ns in [True, 0, -4, 1.5, 1]:
            good = pt.record(pin, event, pt.seal(case), ns, case['stdout'])
            with self.assertRaisesRegex(ValueError, 'missing sample' if ns == 1 and type(ns) is int
                                        else 'invalid timer'):
                pt.verify_samples(plan, [good], pin)
        bad = [*event]
        bad[3] = False
        with self.assertRaisesRegex(ValueError, 'noninteger event position'):
            list(events([pt.canonical([bad]) + b'\n'], 1, defaultdict(list)))

    def test_unadjusted_ratios_and_worst_peer(self):
        a, b = [3, 6]*64, [2, 9]*64
        row = compare('mazes', (a, b, [True, False]*64))
        self.assertEqual(row['mech_first_paired'], 1.5)
        self.assertEqual(row['peer_first_paired'], 2/3)
        self.assertEqual(row['median_ratio'], 4.5/5.5)
        self.assertEqual(row['mirror_paired_ratio'], 1.0)
        with self.assertRaisesRegex(ValueError, 'unbalanced order'):
            compare('mazes', (a, b, [True]*128))
        def outcome(*bounds):
            return counts([dict(case='1', window='launch', low=a, high=b) for a,b in bounds])
        self.assertEqual(outcome((0.5, 0.75), (0.8, 1)), (0, 1, 0))
        self.assertEqual(outcome((0.5, 0.75), (1.01, 1.1)), (0, 0, 1))
        self.assertEqual(outcome((0.5, 0.75), (0.8, 0.99)), (1, 0, 0))


if __name__ == '__main__':
    unittest.main()
