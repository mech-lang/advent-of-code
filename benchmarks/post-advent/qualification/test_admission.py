"""Negative controls for recorded benchmark failures. Run with unittest discovery."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from explorer.build import timing_windows
from qualification.admit import PLAN, replay
from qualification.collect import check_image
from qualification.protocol import (digest, interval, partition, record, render, schedule,
                                    seal, validate, verify_samples)

HERE = Path(__file__).parent
ROOT = HERE.parent


class Answers(unittest.TestCase):
    def test_entire_output(self):
        expected = render(1, ['123', '456'])
        self.assertEqual(validate(b'123\n456\n', b'', 0, expected), digest(expected))
        for bad in (b'', b'123\n', b'123\n456', b'456\n123\n', b'-123\n-456\n',
                    b'+123\n456\n', b'123\n456.0\n', b'0123\n456\n', b'123\n456\n0\n',
                    b'expected 123 and 456\n12\n13\n', expected+b'0\n1\n', expected+b'\x00'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(bad, b'', 0, expected)
        for status, err in [(1, b''), (0, b'noise'), (-11, b'')]:
            with self.assertRaises(ValueError):
                validate(expected, err, status, expected)

    def test_solver_with_false_final_output(self):
        process = subprocess.run([sys.executable, '-c', 'print(123,456,0,1,sep=chr(10))'],
                                 capture_output=True, check=True)
        with self.assertRaises(ValueError):
            validate(process.stdout, process.stderr, process.returncode, render(1, [123, 456]))

    def test_schema(self):
        for args in [(1, []), (7, [1, 2]), (8, ['a', 3]), (2, [True, 2]),
                     (12, [1, 2]), (1, [1, 2], 'guess')]:
            with self.assertRaises(ValueError):
                render(*args)
        self.assertEqual(render(6, [11, [22, -3]], 'labelled'), b'P1: 11\nP2: 22,-3\n')
        self.assertEqual(render(7, [[1, 2], [3, 4]], 'space'), b'1,2 3,4\n')
        self.assertEqual(render(12, [4]), b'4\n')


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = json.loads((ROOT / 'cumulative/submissions.json').read_text())
        cls.plan = json.loads((HERE / 'plan.json').read_text())
        cls.stream = [json.loads(s) for s in (HERE / 'replay.ndjson').read_text().splitlines()]

    def test_real_historical_swap(self):
        samples = {x['key']: x for x in json.loads((ROOT / 'explorer/timings.json').read_text())}
        mech = samples['01/cmontella/mech']
        row = next(x for x in self.groups['Mech'] if x['day'] == 1)['measurement']
        self.assertGreater(timing_windows(mech, row)['resident']['ms'], 0)
        mech['resident']['ns'] = samples['01/ednl/c']['resident']['ns']
        with self.assertRaises(ValueError):
            timing_windows(mech, row)

    def test_counterfeit_sample(self):
        a, b = self.stream[:2]
        for first in (b, [*a[:2], b[2], *a[3:]], [*a[:2], 0, *a[3:]],
                      [*a[:3], digest(b'wrong'), a[4]], [a[0], b[1], *a[2:]]):
            with self.assertRaisesRegex(ValueError, 'binding|timer'):
                verify_samples(self.plan, [first], PLAN)
        for stream in ([], self.stream[:-1], [*self.stream, a]):
            with self.assertRaisesRegex(ValueError, 'missing sample|unexpected sample'):
                verify_samples(self.plan, stream, PLAN)

    def test_unapproved_plan(self):
        for field, value in [('input', 'changed'), ('command', ['./wrong']), ('env', {}),
                             ('variant', 404), ('stdout', 'changed'), ('backend', 'interpreter')]:
            plan = copy.deepcopy(self.plan)
            plan['cases']['g01'][field] = value
            with self.assertRaisesRegex(ValueError, 'changed plan'):
                verify_samples(plan, self.stream, PLAN)
        plan = copy.deepcopy(self.plan)
        plan['cases']['g01']['build']['imports'].append('_unexpected_helper')
        with self.assertRaisesRegex(ValueError, 'changed plan'):
            verify_samples(plan, self.stream, PLAN)

    def test_swap_two_images_and_force_fallback(self):
        # Small, distinct files with the arm64 header. Nothing in this test is executable.
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ('a', 'b')]
            cases = []
            for k, path in enumerate(paths):
                blob = bytes.fromhex('cffaedfe0c000001') + bytes([k])
                path.write_bytes(blob)
                path.chmod(0o444)
                case = copy.deepcopy(self.plan['cases']['g01'])
                case['exe'] = case['build']['exe'] = digest(blob)
                check_image(case, path)
                cases.append(case)
            for case, path in zip(cases, reversed(paths)):
                with self.assertRaisesRegex(ValueError, 'executable'):
                    check_image(case, path)
            cases[0]['build']['backend'] = 'interpreter'
            with self.assertRaisesRegex(ValueError, 'fallback'):
                check_image(cases[0], paths[0])

    def test_inventory(self):
        for case in [([], [], [], [], []), ([1], [], [], [], []), ([1], [1], [], [1], []),
                     ([1, 2], [1], [1], [], []), ([1], [1], [], [2], [])]:
            with self.assertRaises(ValueError):
                partition(*case)
        partition([1, 2, 3, 4], [2], [3], [1], [4])
        with self.assertRaises(ValueError):
            list(schedule(dict(self.plan, cases={})))
        self.assertEqual(interval([1.0] * 40, 68), [1.0] * 3)

    def test_frozen_campaigns(self):
        r = replay(ROOT, self.groups)
        self.assertEqual(len(r['rows']), 46)
        self.assertEqual([v['key'] for v in r['rows'] if 'excluded' in v], ['01/ednl/c'])
        self.assertEqual(len(r['compiler']['rows']), 24)
        self.assertEqual(len(self.stream), 3864)
        self.assertEqual(seal(self.plan), PLAN)
        self.assertEqual(len(self.plan['cases']), 46)
        self.assertEqual(self.stream[0], record(PLAN, *self.stream[0][:-1]))
