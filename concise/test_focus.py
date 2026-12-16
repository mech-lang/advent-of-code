"""Offline controls for the two-day replay. No puzzle inputs or executables required."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from check_layouts import AUDIT, ROOT_DIR
from focus_report import JOINT, scores
from focus_study import FROZEN, PANELS, fixtures, pt, read, script, validated, visits


class FocusControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = validated(FROZEN)
        cls.data = fixtures()

    def test_panels(self):
        self.assertEqual(sum(2 * len(v) for v in self.data.values()), JOINT)
        for name, (day, peer, _, passes, rounds, _) in PANELS.items():
            plans = list(visits(name, self.state))
            self.assertEqual(len(plans), passes * len(self.data[name]))
            for _, plan in plans:
                self.assertEqual(plan['rounds'], rounds)
                self.assertEqual(set(plan['cases']), {peer, f'{day:02}-short'})
                for case in plan['cases'].values():
                    for field in ('input', 'stdout'):
                        self.assertEqual(case[field], self.data[name][plan['layout']][field])

    def test_changed_workload(self):
        for panel in ('extra', 'day8', 'holdout', 'mazes', 'variants'):
            _, plan = next(visits(panel, self.state))
            for field in ('input', 'stdout'):
                fake = deepcopy(plan)
                for program in fake['cases'].values():
                    program[field] = 'f' * 64
                self.assertNotEqual(pt.seal(plan), pt.seal(fake))
                with self.assertRaisesRegex(ValueError, 'changed plan'):
                    pt.verify_samples(fake, [], pt.seal(plan))

    def test_resealed_substitutions(self):
        # Even a consistent change to both sides and every revisit must fail.
        base = read(ROOT_DIR, 'inputs.json')
        held = read(AUDIT, 'holdout-plans.json')
        count = 0
        for panel in ('extra', 'day8', 'holdout', 'mazes', 'variants'):
            for key in self.data[panel]:
                if panel in ('day8', 'variants'):
                    names = ('08-short', 'p24') if panel == 'day8' else ('10-short', 'p28')
                    items = [base['daily'][key][k] for k in names]
                elif panel == 'holdout':
                    items = [case for visit in held.values() if visit['layout'] == key
                             for case in visit['cases'].values()]
                else:
                    items = [base[panel][key]]
                for field in ('input', 'stdout'):
                    old = items[0][field]
                    for item in items:
                        item[field] = 'f' * 64
                    with patch('check_layouts.read', side_effect=[base, held]):
                        with self.assertRaisesRegex(ValueError, 'changed (baseline|holdout)'):
                            fixtures()
                    for item in items:
                        item[field] = old
                    count += 1
        self.assertEqual(count, 210)

    def test_wrong_build(self):
        for field in ('exe', 'obj', 'source', 'prebuilt_host_sha256', 'config'):
            report = read(FROZEN, 'builds.json')
            report['cases']['08-short'][field] = '0'*64
            with patch('focus_study.read', return_value=report):
                with self.assertRaisesRegex(ValueError, 'build changed'):
                    validated(FROZEN)

    def test_swapped_images_and_bad_samples(self):
        for study in ('extra', 'day8', 'control', 'text'):
            day = PANELS[study][0]
            _, plan = next(visits(study, self.state))
            ns = {}
            exec(script(day), ns)
            pin = pt.seal(plan)
            order = ns['schedule'](plan)
            rows = [pt.record(pin, e, pt.seal(plan['cases'][e[-1]]), 100,
                              plan['cases'][e[-1]]['stdout']) for e in order]
            check = ns['verify_samples']
            check(plan, rows, pin)
            for column, bad in [(1, rows[1][1]), (2, 0), (2, 100.0), (3, '0'*64)]:
                changed = deepcopy(rows)
                changed[0][column] = bad
                changed[0][-1] = pt.seal([pin, changed[0][:-1]])
                with self.assertRaises(ValueError):
                    check(plan, changed, pin)
            for bad in (rows[1:], rows + rows[-1:], rows[::-1]):
                with self.assertRaises(ValueError):
                    check(plan, bad, pin)

    def test_no_unpaired_or_partial_wins(self):
        runs = [1] * 128
        order = [True, False] * 64
        self.assertEqual(scores('extra', (runs, runs, order))['outcome'], 'open')
        with self.assertRaises(ValueError):
            scores('extra', (runs, runs, [True] * 128))
        with self.assertRaises(ValueError):
            scores('extra', (runs[:-2], runs[:-2], order[:-2]))


if __name__ == '__main__':
    unittest.main()
