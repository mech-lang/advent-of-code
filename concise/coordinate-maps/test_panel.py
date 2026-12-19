"""Mutations of the primary archive must not reproduce a verified comparison."""
import contextlib, io, json, shutil, tempfile, unittest
from pathlib import Path
from panel import HERE, report


class PanelTest(unittest.TestCase):
    def test_arms(self):
        for arm in ['before','after','release']:
            with contextlib.redirect_stdout(io.StringIO()):
                rows = report(arm,HERE/arm)
            self.assertEqual(len(rows),28)

    def test_reject(self):
        def change(record, field, value):
            data = json.loads(record)
            data[field] = value
            return json.dumps(data,separators=(',',':')).encode()+b'\n'
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'after'
            shutil.copytree(HERE/'after',folder)
            raw = (folder/'samples.ndjson').read_bytes()
            first = raw.splitlines(keepends=True)[0]
            for name, data in [
                ('samples.ndjson', b''),
                ('samples.ndjson', raw[:-len(first)]),
                ('samples.ndjson', raw+first),
                ('samples.ndjson', change(first,2,0)+raw[len(first):]),
                ('samples.ndjson', change(first,1,'0'*64)+raw[len(first):]),
                ('samples.ndjson', change(first,3,'0'*64)+raw[len(first):]),
                ('preflight.ndjson', b''),
                ('builds.json', (HERE/'before/builds.json').read_bytes()),
                ('schedule.json', (HERE/'before/schedule.json').read_bytes()),
                ('run_id', (HERE/'before/run_id').read_bytes()),
                ('results.csv', (HERE/'before/results.csv').read_bytes()),
            ]:
                with self.subTest(name=name):
                    (folder/name).write_bytes(data)
                    with self.assertRaises((ValueError, RuntimeError, StopIteration)):
                        report('after',folder)
                    shutil.copyfile(HERE/'after'/name,folder/name)


if __name__=='__main__':
    unittest.main()
