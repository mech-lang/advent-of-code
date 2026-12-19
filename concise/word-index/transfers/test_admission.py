"""Exercise admission errors against temporary copies. No measured file is edited."""
import contextlib
import gzip
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import verify


class Reject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sandbox = TemporaryDirectory()
        cls.addClassCleanup(sandbox.cleanup)
        cls.path = Path(sandbox.name) / 'transfers'
        shutil.copytree(verify.HERE, cls.path)
        for folder in ['frame', 'dispatch']:
            (cls.path.parent / folder).symlink_to(verify.HERE.parent / folder)
        with patch.object(verify, 'HERE', cls.path), contextlib.redirect_stdout(StringIO()) as report:
            verify.verify()
        if report.getvalue() != (verify.HERE / 'comparisons.csv').read_text():
            raise AssertionError('positive control')

    def reject(self, rel, data):
        target = self.path / rel
        original = target.read_bytes()
        try:
            target.write_bytes(data)
            with patch.object(verify, 'HERE', self.path), contextlib.redirect_stdout(StringIO()):
                with self.assertRaises(ValueError):
                    verify.verify()
        finally:
            target.write_bytes(original)

    def test_different_image_cannot_inherit_a_score(self):
        builds = verify.read(self.path / 'textout/builds.json')
        other = verify.read(self.path / 'direct/builds.json')
        builds['cases']['08-short'] = other['cases']['08-short']
        # Even correct hashes of a different executable do not qualify.
        log = (self.path / 'textout/checks.txt').read_text()
        original = verify.read(self.path / 'textout/builds.json')['cases']['08-short']
        alternative = other['cases']['08-short']
        self.assertNotEqual(alternative['exe'], original['exe'])
        log = log.replace(original['exe'], alternative['exe']).encode()
        builds['checks'] = verify.check_digest(log, builds['cases'])
        targets = [self.path / 'textout' / name for name in ('checks.txt', 'private.csv')]
        files = [p.read_bytes() for p in targets]
        try:
            for p, data in zip(targets, files):
                p.write_bytes(data.replace(original['exe'].encode(), alternative['exe'].encode()))
            self.reject('textout/builds.json', json.dumps(builds).encode())
        finally:
            for p, data in zip(targets, files):
                p.write_bytes(data)

    def test_wrong_expected_answer(self):
        plan = verify.read(self.path / 'release8/pilot.json')
        plan['original']['cases']['direct']['stdout'] = '0'*64
        # A replanned experiment with a matching seal must still be rejected.
        path = self.path / 'release8/seals.json'
        original = path.read_bytes()
        seals = json.loads(original)
        seals['original'] = verify.pt.seal(plan['original'])
        try:
            path.write_text(json.dumps(seals))
            self.reject('release8/pilot.json', json.dumps(plan).encode())
        finally:
            path.write_bytes(original)

    def test_invalid_time(self):
        path = 'release8/samples.ndjson.gz'
        first, rest = gzip.decompress((self.path / path).read_bytes()).split(b'\n', 1)
        row = json.loads(first)
        row[2] = 0
        self.reject(path, gzip.compress(verify.pt.canonical(row) + b'\n' + rest))

    def test_missing_warmup(self):
        path = 'release8/samples.ndjson.gz'
        raw = gzip.decompress((self.path / path).read_bytes())
        self.reject(path, gzip.compress(raw.split(b'\n',1)[1]))

    def test_missing_guard_log(self):
        self.reject('textout-guard.txt', b'')


if __name__ == '__main__':
    unittest.main()
