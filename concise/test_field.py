"""Negative controls for the comparison beyond the original Advent inputs."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from field_study import (AFTER, HOME, PEER, maze_keys, original, protocol, pt,
                         read, schedule, with_changes)
from field_report import preflight


class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = original(HOME/'original')
        cls.inputs = read(HOME/'mazes', 'inputs.json')
        cls.alternate = read(HOME/'changed', 'plan.json')

    def test_audit_identity(self):
        wrong = deepcopy(self.inputs)
        wrong['every-69121605']['stdout'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'audit fixture'):
            list(schedule(self.plan, wrong))

    def test_omitted_layout(self):
        wrong = dict(self.inputs)
        del wrong[maze_keys()[-1]]
        with self.assertRaisesRegex(ValueError, 'inventory'):
            list(schedule(self.plan, wrong))

    def test_duplicate_new_input(self):
        wrong = dict(self.inputs)
        wrong[maze_keys()[-1]] = wrong[maze_keys()[-2]]
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            list(schedule(self.plan, wrong))

    def test_reassigned_image(self):
        _, _, plan = next(schedule(self.plan, self.inputs))
        original_pin = pt.seal(plan)
        plan['cases'][AFTER]['exe'] = plan['cases'][PEER]['exe']
        with self.assertRaisesRegex(ValueError, 'changed plan'):
            protocol()['verify_samples'](plan, (), original_pin)

    def test_forged_correctness_log(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('pin', 'plan.json'):
                (root/name).write_bytes((HOME/'original'/name).read_bytes())
            (root/'checks.txt').write_text('all checks passed\n')
            with self.assertRaises(ValueError):
                original(root)

    def test_program_specific_input(self):
        wrong = {k: dict(input=c['input'], stdout=c['stdout']) for k,c in self.alternate['cases'].items()}
        wrong[PEER]['input'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'different input'):
            with_changes(self.plan, wrong)

    def test_missing_or_failing_preflight(self):
        rows = (HOME/'changed/preflight.ndjson').read_text().splitlines()
        self.assertEqual(len(rows), 68)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'preflight.ndjson'
            for trial in (rows[:-1], rows[:-1] + [json.dumps(dict(json.loads(rows[-1]), ok=False))]):
                path.write_text('\n'.join(trial)+'\n')
                with self.assertRaises(ValueError):
                    preflight(path.parent, self.alternate)


if __name__ == '__main__':
    unittest.main()
