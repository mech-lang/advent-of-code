"""Regression checks for the Day 8 host study, including negative controls."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import islice
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile
import json

import host_study as study
from host_report import BOUND, contrasts, limits, qualify, records, report, schedules, tolerance
from host_transfer import export
from launch_report import check_preflight, visit


class Design(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.visits = study.schedule(study.ARCHIVE)
        cls.first = cls.visits[0][2]
        cls.verify = staticmethod(schedules()[cls.first['mode']][1])
        stream = records(study.ARCHIVE, sha256())
        try:
            cls.sample = list(islice(stream, 1040))
        finally:
            stream.close()

    def fresh(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for file in ('worker.json', 'variants.json', 'run_id'):
            copyfile(study.ARCHIVE/file, root/file)
        return root

    def test_schedule_reuses_frozen_cases_and_seeds(self):
        old = dict(study.prior_plans(study.WINDOWS))
        self.assertEqual(len(self.visits), 1152)
        groups = defaultdict(list)
        exes = set()
        for _, slot, plan in self.visits:
            for k in ('layout', 'block', 'mode', 'seed', 'tools', 'warmups', 'rounds'):
                self.assertEqual(plan[k], old[slot][k])
            l, r = (plan['cases'][k] for k in (study.KEY, study.PEER))
            for actor in (l, r):
                for k in ('input', 'stdout'):
                    self.assertEqual(actor[k], old[slot]['cases'][study.PEER][k])
                exes.add(actor['exe'])
            self.assertEqual(l['exe'] == r['exe'], plan['study'].endswith('-self'))
            groups[slot].append(plan['study'])
        self.assertEqual(len(exes), 5)
        self.assertEqual(len(groups), 128)
        self.assertEqual(sum(p['block'] == 0 for _, _, p in self.visits), 72)
        expected = list(study.VARIANTS) + [x+'-self' for x in study.SCHEMES]
        positions = Counter()
        for names in groups.values():
            self.assertCountEqual(names, expected)
            start = min(names.index(k) for k in study.VARIANTS)
            self.assertIn(start, (0, 5))
            self.assertCountEqual(names[start:start+4], study.VARIANTS)
            positions.update((arm, names.index(arm)-start) for arm in study.VARIANTS)
        self.assertEqual(set(positions.values()), {32})
        self.assertEqual(len(positions), 16)

    def test_published_copy_and_alias_cannot_become_replays(self):
        root = self.fresh()
        for save in (True, False):
            with self.assertRaisesRegex(ValueError, 'reserved publication ID'):
                report(root, save=save)
        alias = root/'archive'
        alias.symlink_to(study.ARCHIVE, target_is_directory=True)
        for path in (alias, alias/'child', study.ARCHIVE/'child'):
            with self.assertRaisesRegex(ValueError, 'separate replay folder'):
                study.identity(path)

    def test_primary_replay_also_requires_an_independent_challenge(self):
        root = self.fresh()
        token = 'e'*32
        (root/'run_id').write_text(token+'\n')
        for value in (None, ''):
            with self.assertRaisesRegex(ValueError, 'independent challenge'):
                study.schedule(root, study.PRIMARY, value)
        self.assertEqual(study.schedule(root, study.PRIMARY, token)[0][2]['run_id'], token)

    def test_challenge_and_worker_are_bound_to_events(self):
        root = self.fresh()
        token = 'b'*32
        (root/'run_id').write_text(token+'\n')
        meta = dict(self.first['worker'], model='test-only')
        pin = study.pt.seal(meta)
        (root/'worker.json').write_bytes(study.pt.canonical(meta))
        with self.assertRaisesRegex(ValueError, 'worker identity mismatch'):
            study.schedule(root)
        with self.assertRaisesRegex(ValueError, 'independent challenge'):
            study.schedule(root, pin)
        with self.assertRaisesRegex(ValueError, 'different challenge'):
            study.schedule(root, pin, 'a'*32)
        plan = study.schedule(root, pin, token)[0][2]
        for key in ('run_id', 'worker'):
            changed = dict(self.first, **{key: plan[key]})
            with (study.ARCHIVE/'preflight.ndjson').open('rb') as f:
                with self.assertRaisesRegex(ValueError, 'unexpected preflight'):
                    check_preflight(f, changed, study.pt.seal(changed))
            with self.assertRaisesRegex(ValueError, 'sample binding'):
                list(visit(iter(self.sample), changed, self.verify))

    def test_unapproved_build_or_protocol(self):
        root = self.fresh()
        (root/'run_id').write_text('c'*32+'\n')
        variants = study.read(root, 'variants.json')
        variants['neither']['build']['exe'] = variants['both']['build']['exe']
        (root/'variants.json').write_bytes(study.pt.canonical(variants))
        with self.assertRaisesRegex(ValueError, 'changed host build'):
            study.schedule(root)
        old = study.prior_plans(study.WINDOWS)
        base = next(p for _, p in old if p['study'] == 'after')
        for field in ('input', 'stdout', 'exe'):
            with patch.dict(base['cases'][study.PEER], {field: '0'*64}):
                with patch.object(study, 'prior_plans', return_value=old):
                    with self.assertRaisesRegex(ValueError, 'different schedule'):
                        study.schedule(study.ARCHIVE)

    def test_missing_events_reordering_and_bad_clocks(self):
        def run(rows):
            return list(visit(iter(rows), self.first, self.verify))
        self.assertEqual(len(run(self.sample)), 4)
        with self.assertRaisesRegex(ValueError, 'missing sample'):
            run(self.sample[:-1])
        with self.assertRaises(ValueError):
            run([self.sample[1], self.sample[0], *self.sample[2:]])
        for ns in (0, 0.25, -1, True):
            row = json.loads(self.sample[0])
            row[2] = ns
            with self.assertRaisesRegex(ValueError, 'invalid timer'):
                run([study.pt.canonical(row)+b'\n', *self.sample[1:]])


class Decisions(TestCase):
    def test_equivalence_needs_both_intervals(self):
        row = dict(low=1/BOUND, high=BOUND, group_low=1, group_high=1)
        self.assertEqual(tolerance(row), 'inside')
        row.update(low=1.006, high=1.009)
        self.assertEqual(tolerance(row), 'unresolved')
        row.update(group_low=1.006, group_high=1.009)
        self.assertEqual(tolerance(row), 'outside')
        row.update(group_low=0.98, group_high=0.99)
        self.assertEqual(tolerance(row), 'unresolved')
        row.update(low=0.98, high=0.99)
        self.assertEqual(tolerance(row), 'outside')

    def test_all_relevant_controls_in_both_directions(self):
        states = {(x, order): 'inside' for x in study.SCHEMES for order in ('left', 'right')}
        self.assertEqual(qualify(states, study.SCHEMES), 'inside')
        for k in states:
            for state in ('unresolved', 'outside'):
                with patch.dict(states, {k: state}):
                    self.assertEqual(qualify(states, study.SCHEMES), state)
                    expected = state if k[0] in ('both', 'C') else 'inside'
                    self.assertEqual(qualify(states, ('both', 'C')), expected)

    def test_factorial_ratios_and_interaction(self):
        x = dict(neither=2, newline=4, allocator=6, both=12)
        self.assertEqual(contrasts(x), dict(newline=2, allocator=3, interaction=1,
            combined=6, newline_alone=2, newline_with_allocator=2,
            allocator_alone=3, allocator_with_newline=3))
        self.assertEqual(contrasts(dict(x, both=6))['interaction'], 0.5)

    def test_small_family_rank(self):
        for family in (128, 160):
            row = limits(list(range(1, 17)), family)
            self.assertEqual((row['low'], row['estimate'], row['high']), (1, 8.5, 16))

    def test_export_allowlist(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = {'preflight.ndjson', 'samples.ndjson', 'run_id', 'variants.json', 'worker.json', 'a.csv'}
            for name in names | {'solver', 'private-input', 'private-answer'}:
                (root/name).write_text(name)
            export(root, 'tested', ('a.csv',))
            with ZipFile(root/'evidence.zip') as z:
                self.assertEqual(set(z.namelist()), names | {'seal'})
                self.assertEqual(z.read('seal'), b'tested\n')


if __name__ == '__main__':
    main()
