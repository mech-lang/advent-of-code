import csv
import json
import tempfile
import unittest
from pathlib import Path

from explorer.survey import checksum, retiming_rows


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.directory = self.root / 'retiming/survey-v1'
        self.directory.mkdir(parents=True)
        intake = self.root / 'refresh-2026-12-20'
        intake.mkdir()
        fields = ['key', 'day', 'author', 'language', 'post_url', 'source_urls', 'status']
        with (intake / 'new-submissions.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerow(dict(key='01/b/python', day=1, author='B', language='Python', post_url='https://example.com/b', source_urls='', status='pending validation'))
            writer.writerow(dict(key='01/c/python', day=1, author='C', language='Python', post_url='https://example.com/c', source_urls='', status='single part'))
        self.entries = [dict(key='01/a/c', day=1, author='A', lang='C', eligible=True, scope='verified', ms=100, rss=999, loc=9)]
        self.window = dict(samples_ns=[10, 20, 30, 40], median_ns=25, identity='a'*64, plan='b'*64,
                           transport=['pipe'], output_sha256=[['c'*64]]*4, peak_rss_bytes=[100, 100, 100, 100], median_peak_rss_bytes=100)
        self.sample = dict(key='01/a/c', day=1, author='A', language='C', loc=9, measurements=dict(launch=self.window))

    def read(self, rows):
        (self.directory/'measurements.json').write_text(json.dumps(dict(protocol='survey-v1', rows=rows)))
        return retiming_rows(self.root, self.entries)

    def test_fresh_metrics_only_and_scope(self):
        a, b = self.read([self.sample])
        self.assertEqual(a['ms'], 25/1e6)
        self.assertEqual(a['rss'], 100)
        self.assertNotIn('windows', a)
        self.assertNotIn('ms', b)
        self.assertEqual(b['scope'], 'pending validation')
        self.assertEqual([a['key'], b['key']], ['01/a/c', '01/b/python'])

    def test_seal_rejects_changed_sample_even_with_same_median(self):
        window=self.window | dict(input_sha256='d'*64)
        window['sample_seals']=[checksum(dict(key=self.sample['key'],window='launch',round=i,ns=n,
          identity=window['identity'],plan=window['plan'],input_sha256=window['input_sha256'],
          stdout=window['output_sha256'][i],peak_rss_bytes=window['peak_rss_bytes'][i])) for i,n in enumerate(window['samples_ns'])]
        self.read([self.sample | dict(measurements=dict(launch=window))])
        changed=window | dict(samples_ns=[11,20,30,40])
        with self.assertRaises(ValueError):self.read([self.sample | dict(measurements=dict(launch=changed))])

    def test_reject_swap_duplicate_and_invalid_median(self):
        with self.assertRaises(ValueError): self.read([self.sample, self.sample])
        with self.assertRaises(ValueError): self.read([self.sample | dict(author='Z')])
        with self.assertRaises(ValueError): self.read([self.sample | dict(measurements=dict(launch=self.window | dict(median_ns=0)))])


if __name__ == '__main__': unittest.main()
