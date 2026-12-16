"""Check the independent layouts and timing comparisons without private inputs."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from balanced_study import AFTER, PEER, ROOT_DIR, read
from check_layouts import AUDIT, audit_fixtures, cases
from replication_report import csv_bytes, daily_summary, panel, panel_plans


class ReplicationTests(unittest.TestCase):
    def test_layouts(self):
        generated = {label for label, _, _ in cases()}
        self.assertEqual(len(generated), 48)
        self.assertTrue({'wilson-9318045225968458554', 'kruskal-5234641379789326753',
                         'wilson-5872088026081075012'} <= generated)

    def test_changed_fixture_across_all_visits(self):
        base = read(ROOT_DIR, 'inputs.json')
        plans = read(AUDIT, 'holdout-plans.json')
        for field in ('input', 'stdout'):
            wrong = deepcopy(plans)
            label = next(iter(wrong.values()))['layout']
            for visit in wrong.values():
                if visit['layout'] == label:
                    for program in (AFTER, PEER):
                        visit['cases'][program][field] = '0'*64
            with self.subTest(field=field), patch('check_layouts.read', side_effect=[base, wrong]):
                with self.assertRaisesRegex(ValueError, 'changed holdout'):
                    audit_fixtures()

    def test_reassigned_control_image(self):
        plans = read(AUDIT, 'control-plans.json')
        participants = next(iter(plans.values()))['cases']
        participants['10-previous']['exe'] = participants[AFTER]['exe']

        def substitute(folder, name):
            return plans if name == 'control-plans.json' else read(folder, name)

        with patch('replication_report.read', side_effect=substitute):
            with self.assertRaisesRegex(ValueError, 'changed control'):
                panel_plans('control')

    def test_panels(self):
        panel('holdout')
        panel('control')

    def test_daily_intersection(self):
        summary = daily_summary()
        self.assertEqual(csv_bytes(summary), (AUDIT/'day-summary.csv').read_bytes())
        self.assertEqual(sum(r['both_64'] for r in summary), 91)
        self.assertEqual([r['day'] for r in summary if r['both_64'] < 8], [8])


if __name__ == '__main__':
    unittest.main()
