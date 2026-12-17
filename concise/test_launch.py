"""Offline negative controls for the Day 8 study. No executable or private input needed."""
from copy import deepcopy
from io import BytesIO
import json
import unittest
from unittest.mock import patch

from launch_report import check_preflight, score, visit
from launch_study import ARCHIVE, BLOCKS, KEY, PEER, ROUNDS, fixtures, plans, pt, read, script


class OrderControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schedule = plans(ARCHIVE)
        cls.first = cls.schedule[0][1]
        cls.ns = {}
        exec(script(8), cls.ns)
        n = (cls.first['warmups'] + ROUNDS) * 4
        with (ARCHIVE/'samples.ndjson').open('rb') as stream:
            cls.lines = [stream.readline() for _ in range(n)]
        cls.checks = (ARCHIVE/'preflight.ndjson').read_bytes().splitlines(keepends=True)[:4]

    def decode(self, lines):
        return list(visit(BytesIO(b''.join(lines)), self.first, self.ns['verify_samples']))

    def test_counterbalance(self):
        self.assertEqual(len(self.schedule), 8 * BLOCKS)
        counts = {}
        for (_, x), (_, y) in zip(self.schedule[::2], self.schedule[1::2], strict=True):
            self.assertEqual({x['study'], y['study']}, {'before', 'after'})
            for key in ('layout', 'block', 'seed', 'tools', 'rounds', 'warmups'):
                self.assertEqual(x[key], y[key])
            self.assertEqual(x['cases'][PEER], y['cases'][PEER])
            self.assertNotEqual(x['cases'][KEY]['exe'], y['cases'][KEY]['exe'])
            self.assertEqual(x['cases'][KEY]['build']['obj'], y['cases'][KEY]['build']['obj'])
            token = (x['layout'], x['study'])
            counts[token] = counts.get(token, 0) + 1
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {BLOCKS // 2})

    def test_changed_input_or_answer_for_both_programs(self):
        for label in fixtures()['day8']:
            for field in ('input', 'stdout'):
                data = deepcopy(fixtures())
                data['day8'][label][field] = 'f' * 64
                with patch('launch_study.fixtures', return_value=data), \
                     self.assertRaisesRegex(ValueError, 'changed workload'):
                    plans(ARCHIVE)

    def test_changed_build(self):
        for key in ('exe', 'prebuilt_host_sha256', 'obj', 'source'):
            data = read(ARCHIVE, 'builds.json')
            data['cases'][KEY][key] = 'f' * 64
            with patch('launch_study.read', return_value=data), self.assertRaises(ValueError):
                plans(ARCHIVE)

    def test_changed_preflight(self):
        pin = pt.seal(self.first)
        check_preflight(BytesIO(b''.join(self.checks)), self.first, pin)
        for field in ('ok', 'window', 'output', 'case'):
            altered = json.loads(self.checks[0])
            altered[field] = False
            with self.assertRaises(ValueError):
                check_preflight(BytesIO(pt.canonical(altered) + b'\n' + b''.join(self.checks[1:])),
                                self.first, pin)

    def test_bad_samples(self):
        self.assertEqual(len(self.decode(self.lines)), 4)
        for lines in (self.lines[:-1], self.lines[1:], [self.lines[1], *self.lines[1:]]):
            with self.assertRaises(ValueError):
                self.decode(lines)
        for field, value in [(1, 'f'*64), (2, 0), (2, True), (3, '0'*64)]:
            bad = json.loads(self.lines[0])
            bad[field] = value
            bad[-1] = pt.seal([pt.seal(self.first), bad[:-1]])
            with self.assertRaises(ValueError):
                self.decode([pt.canonical(bad) + b'\n', *self.lines[1:]])

    def test_orders_cannot_cancel(self):
        n = BLOCKS * ROUNDS // 2
        for us, expected in [(98, 'win'), (100, 'open'), (101, 'loss')]:
            result = score([(us, 100, us/100)] * n)
            self.assertEqual(result['outcome'], expected)
            self.assertEqual(result['block_outcome'], expected)
        with self.assertRaises(ValueError):
            score([])


if __name__ == '__main__':
    unittest.main()
