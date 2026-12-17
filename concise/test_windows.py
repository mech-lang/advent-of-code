"""Replay controls for solver identity, counterbalance and launch predecessors."""
from collections import Counter, defaultdict
from copy import deepcopy
from io import BytesIO
from itertools import islice
import json
import unittest
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

from launch_report import visit
from window_report import compare, predecessors, records, schedules
from window_study import ARCHIVE, CONTROLS, KEY, PEER, MODES, plans, previous, protocol, pt


class WindowControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.visits = plans(ARCHIVE)
        cls.runners = schedules()

    def test_archive_copy_is_not_a_fresh_replay(self):
        from window_report import report
        with TemporaryDirectory() as tmp:
            replay = Path(tmp)
            copyfile(ARCHIVE/'run_id', replay/'run_id')
            for save in (True, False):
                with self.subTest(save=save):
                    with self.assertRaisesRegex(ValueError, 'reused published run ID'):
                        report(replay, save)
        with self.assertRaisesRegex(ValueError, 'separate replay folder'):
            report(ARCHIVE/'copy', True)

    def test_collection_rejects_publication_id_and_path_aliases(self):
        from window_study import separate_folder
        with TemporaryDirectory() as tmp:
            replay = Path(tmp)
            copyfile(ARCHIVE/'run_id', replay/'run_id')
            with self.assertRaisesRegex(ValueError, 'reused published run ID'):
                plans(replay)
            alias = replay/'alias'
            alias.symlink_to(ARCHIVE, target_is_directory=True)
            for path in (ARCHIVE, alias, alias/'child'):
                with self.assertRaisesRegex(ValueError, 'separate replay folder'):
                    separate_folder(path)

    def test_relabelling_preflight_does_not_make_a_replay(self):
        from launch_report import check_preflight
        with TemporaryDirectory() as tmp:
            replay = Path(tmp)
            for name in ('checks.txt', 'builds.json'):
                copyfile(ARCHIVE/name, replay/name)
            (replay/'run_id').write_text('e'*32 + '\n')
            _, plan = plans(replay)[0]
            with (ARCHIVE/'preflight.ndjson').open('rb') as preflight:
                with self.assertRaisesRegex(ValueError, 'unexpected preflight'):
                    check_preflight(preflight, plan, pt.seal(plan))

    def test_original_schedule_and_counterbalance(self):
        legacy = previous.plans(previous.ARCHIVE)
        mixed = [(k, p) for k, p in self.visits if p['mode'] == 'mixed' and p['study'] not in CONTROLS]
        self.assertEqual(len(mixed), 128)
        for (_, old), (_, p) in zip(legacy, mixed, strict=True):
            for f in ['seed', 'layout', 'study', 'block', 'rounds', 'warmups', 'tools', 'python', 'dyld_uuid']:
                self.assertEqual(old[f], p[f])
            # New pairings use slot names. The unmodified prior plan
            # retains the original submission key in the C record.
            peer = old['cases'][PEER]
            self.assertEqual(peer['key'], '08/ednl/c')
            expected = peer if p['study'] == 'before' else dict(peer, key=PEER)
            self.assertEqual(expected, p['cases'][PEER])
            if p['study'] == 'before':
                self.assertEqual(p['cases'][KEY]['exe'],
                                 previous.read(previous.ARCHIVE, 'builds.json')['cases'][KEY]['exe'])
        order = defaultdict(list)
        for _, p in self.visits:
            if p['study'] not in CONTROLS:
                order[p['layout'], p['block']].append((p['mode'], p['study']))
        self.assertEqual(len(order), 64)
        self.assertEqual(Counter(seq[0] for seq in order.values()),
                         Counter({(m, a): 16 for m in MODES for a in previous.ARMS}))

    def test_grouping_preserves_each_window_including_warmups(self):
        cases = defaultdict(dict)
        for _, p in self.visits:
            self.assertEqual(pt.digest(protocol(p)), p['tools']['protocol.py'])
            cases[p['block'], p['layout'], p['study']][p['mode']] = p
        self.assertEqual(len(cases), 160)
        for pair in cases.values():
            a, b = (pair[k] for k in MODES)
            self.assertEqual(a['cases'], b['cases'])
            self.assertEqual(a['seed'], b['seed'])
            mixed = list(self.runners['mixed'][0](a))
            grouped = list(self.runners['grouped'][0](b))
            for window in pt.WINDOWS:
                self.assertEqual([r for r in mixed if r[2] == window], [r for r in grouped if r[2] == window])
            self.assertEqual(grouped[0][2], pt.WINDOWS[b['block'] % 2])
            self.assertEqual(sum(r[2] != s[2] for r, s in zip(grouped, grouped[1:])), 1)
            prior = predecessors(b, self.runners['grouped'][0])
            self.assertEqual(prior, {k: ['launch']*128 for k in (KEY, PEER)})

    def test_self_controls_are_identical(self):
        for _, p in self.visits:
            a, b = p['cases'][KEY], p['cases'][PEER]
            if p['study'] in CONTROLS:
                self.assertEqual(a, dict(b, key=KEY))
                self.assertEqual(a['lang']+'-self', p['study'])
            else:
                self.assertEqual((a['lang'], b['lang']), ('Mech', 'C'))
                self.assertNotEqual(a['exe'], b['exe'])
            for f in ('input', 'stdout'):
                self.assertEqual(a[f], b[f])

    def test_changed_schedules_comparator_or_workloads(self):
        for mode in MODES:
            for field in ('input', 'stdout', 'exe', 'mode', 'seed', 'tools'):
                visits = deepcopy(self.visits)
                p = next(p for _, p in visits if p['mode'] == mode and p['study'] == 'after')
                if field in ('input', 'stdout', 'exe'):
                    for case in p['cases'].values():
                        case[field] = '0'*64
                else:
                    p[field] = None
                with patch('window_study.make_visits', return_value=visits), self.assertRaises(ValueError):
                    plans(ARCHIVE)

    def test_corrupt_grouped_sample_or_wrong_window(self):
        source = records(ARCHIVE)
        try:
            for _, p in self.visits:
                rows = list(islice(source, 1040))
                if p['mode'] == 'grouped':
                    break
        finally:
            source.close()
        verify = self.runners['grouped'][1]
        def decode(lines):
            return list(visit(BytesIO(b''.join(lines)), p, verify))
        self.assertEqual(len(decode(rows)), 4)
        for field, value in [(1, '0'*64), (2, 0), (2, True), (3, '0'*64)]:
            row = json.loads(rows[0])
            row[field] = value
            row[-1] = pt.seal([pt.seal(p), row[:-1]])
            with self.assertRaises(ValueError):
                decode([pt.canonical(row)+b'\n', *rows[1:]])
        for lines in (rows[:-1], rows[520:]+rows[:520]):
            with self.assertRaises(ValueError):
                decode(lines)

    def test_ties_and_missing_samples(self):
        with self.assertRaises(ValueError):
            compare([(1, 2, 0.5)]*2047, 32)
        for n, result in [(9, 'win'), (10, 'open'), (11, 'loss')]:
            r = compare([(n, 10, n/10)]*2048, 32)
            for key in ('outcome', 'joint_outcome', 'block_outcome'):
                self.assertEqual(r[key], result)


if __name__ == '__main__':
    unittest.main()
