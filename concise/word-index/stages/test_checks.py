"""Negative controls for the retained and recomputed release plans."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from paired import compare, inventory, pt, read
from verify import HERE, KEY


class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.visit = Path(tmp.name)/'release'
        shutil.copytree(HERE/'release', self.visit)
        self.builds = {'base':inventory(HERE.parent/'reader')[KEY],
                       'stream':inventory(HERE)[KEY]}

    def test_resealed_substitutions(self):
        for field in ('exe','input','stdout'):
            with self.subTest(field=field):
                plans = read(HERE/'release/pilot.json')
                plan = plans['original']
                self.assertIn(field,plan['cases']['stream'])
                plan['cases']['stream'][field] = 'f'*64
                (self.visit/'pilot.json').write_text(json.dumps(plans))
                (self.visit/'seals.json').write_text(json.dumps({k:pt.seal(p) for k,p in plans.items()}))
                with self.assertRaisesRegex(Exception, 'changed plan'):
                    list(compare(self.visit, 2, self.builds))

    def test_missing_dataset(self):
        plans = read(self.visit/'pilot.json')
        del plans['blind-a']
        (self.visit/'pilot.json').write_text(json.dumps(plans))
        with self.assertRaisesRegex(Exception,'missing input group'):
            list(compare(self.visit, 2, self.builds))


if __name__=='__main__':
    unittest.main()
