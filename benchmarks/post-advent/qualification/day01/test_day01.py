"""Failure controls for the follow-up. These run without access to private inputs or binaries."""
import copy
import json
import unittest

from .verify_day import PINS, ROOT, admit, replay


class ReplayChecks(unittest.TestCase):
    def setUp(self):
        root = ROOT / 'short'
        self.plan = json.loads((root / 'daily.json').read_text())
        self.pin = PINS['short'][0]
        self.rows = list(map(json.loads, (root / 'raw.ndjson').read_text().splitlines()))

    def test_all_replays(self):
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()):
            replay()

    def test_substitutions(self):
        for prop, val in [('exe', self.plan['cases']['p01']['exe']),
                          ('source', self.plan['cases']['p02']['source']),
                          ('profile', 'standard')]:
            plan = copy.deepcopy(self.plan)
            plan['cases']['v05'][prop] = val
            with self.assertRaises(ValueError):
                admit(plan, self.pin, self.rows)
        for prop, val in [('imports', ['_mech_thin_ranked_histogram']),
                          ('backend', 'interpreter')]:
            plan = copy.deepcopy(self.plan)
            plan['cases']['v05']['build'][prop] = val
            with self.assertRaises(ValueError):
                admit(plan, self.pin, self.rows)

    def test_vectors(self):
        for data in [[], self.rows[1:], self.rows[:-1], self.rows + [self.rows[-1]]]:
            with self.assertRaises(ValueError):
                admit(self.plan, self.pin, data)
        first = next(row for row in self.rows if row[0][-1] == 'v05')
        other = next(row for row in self.rows if row[0][-1] == 'p01' and row[2] != first[2])
        for pos, value in [(2, 0), (2, other[2]), (1, other[1]), (3, 'wrong')]:
            old, first[pos] = first[pos], value
            with self.assertRaises(ValueError):
                admit(self.plan, self.pin, self.rows)
            first[pos] = old
