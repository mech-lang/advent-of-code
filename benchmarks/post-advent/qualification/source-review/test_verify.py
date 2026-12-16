"""Regression checks for the two edited records accepted by the original verifier."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify  # noqa: E402


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify.check_release(False)
        cls.protocol = verify.load_helper(verify.REPLAY / 'protocol.py')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.review = root / HERE.relative_to(verify.ROOT)
        for line in (HERE / 'release.sha256').read_text().splitlines():
            _, name = line.split('  ', 1)
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(verify.ROOT / name, root / name)
        for name in ('verify.py', 'release.sha256'):
            shutil.copyfile(HERE / name, self.review / name)

    def run_verifier(self, failure=None):
        result = subprocess.run([sys.executable, '-I', '-B', self.review / 'verify.py'],
                                text=True, capture_output=True)
        if failure:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(failure, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Verified 5520 observations and 438 checks.', result.stdout)

    def test_offline_archive(self):
        self.run_verifier()

    def test_matching_false_answers(self):
        fake = hashlib.sha256(b'99\n99\n').hexdigest()
        for prefix in 'sg':
            file = self.review / f'{prefix}03.ndjson'
            rows = file.read_text().splitlines()
            rows[0] = json.dumps(dict(json.loads(rows[0]), expected=fake, stdout=fake))
            file.write_text('\n'.join(rows) + '\n')
        self.run_verifier('changed release file')

    def test_generated_inputs_and_answers_without_manifest_check(self):
        generated = verify.expected_probes(3, verify.load_helper(HERE / 'check.py'))
        actual = verify.records(self.review / 's03.ndjson')
        exe = actual[0]['exe']
        verify.check_probes('s03', exe, actual, generated)
        for change in (dict(expected='a'*64, stdout='a'*64), dict(input='b'*64),
                       dict(case='replacement'), dict(exe='c'*64)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'probe mismatch'):
                edited = [dict(actual[0], **change), *actual[1:]]
                verify.check_probes('s03', exe, edited, generated)
        with self.assertRaisesRegex(ValueError, 'incomplete probes'):
            verify.check_probes('s03', exe, actual[:-1], generated)

    def test_resealed_warmup_and_measured_duration(self):
        path = self.review / 'replay/samples.ndjson'
        original = path.read_bytes().splitlines()
        rows = [json.loads(line) for line in original]
        plan = verify.read(self.review / 'replay/plan.json')
        for round_id in (-4, 0):
            with self.subTest(round_id=round_id):
                i = next(i for i, row in enumerate(rows) if row[0][0] == round_id)
                event, identity, elapsed, output, _ = rows[i]
                forged = self.protocol.record(verify.PIN, event, identity, elapsed+1, output)
                # This modification passes the original per-row integrity check.
                self.protocol.verify_samples(plan, rows[:i] + [forged] + rows[i+1:], verify.PIN)
                lines = original.copy()
                lines[i] = json.dumps(forged, separators=(',', ':')).encode()
                path.write_bytes(b'\n'.join(lines) + b'\n')
                self.run_verifier('changed release file ' + str(path.relative_to(self.review.parents[3])))

    def test_rewritten_manifest(self):
        path = self.review / 'g03.ndjson'
        changed = path.read_bytes() + b'\n'
        manifest = self.review / 'release.sha256'
        manifest.write_text(manifest.read_text().replace(verify.file_digest(path), verify.digest(changed)))
        path.write_bytes(changed)
        self.run_verifier('changed release manifest')

    def test_modified_generator_rejected_before_import(self):
        (self.review / 'check.py').write_text("raise RuntimeError('generator was imported')\n")
        self.run_verifier('changed release file')


if __name__ == '__main__':
    unittest.main()
