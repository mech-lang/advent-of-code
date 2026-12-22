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
        fields = ['key', 'day', 'author', 'language', 'post_url', 'source_urls', 'status', 'golf_reason']
        with (intake / 'new-submissions.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerow(dict(key='01/b/python', day=1, author='B', language='Python', post_url='https://example.com/b', source_urls='', status='pending validation', golf_reason='Author-described one-line code golf'))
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
        self.assertEqual(b['golf'], 'Author-described one-line code golf')
        self.assertEqual([a['key'], b['key']], ['01/a/c', '01/b/python'])

    def test_seal_rejects_changed_sample_even_with_same_median(self):
        window=self.window | dict(input_sha256='d'*64)
        window['sample_seals']=[checksum(dict(key=self.sample['key'],window='launch',round=i,ns=n,
          identity=window['identity'],plan=window['plan'],input_sha256=window['input_sha256'],
          stdout=window['output_sha256'][i],peak_rss_bytes=window['peak_rss_bytes'][i])) for i,n in enumerate(window['samples_ns'])]
        self.read([self.sample | dict(measurements=dict(launch=window))])
        changed=window | dict(samples_ns=[11,20,30,40])
        with self.assertRaises(ValueError):self.read([self.sample | dict(measurements=dict(launch=changed))])

    def test_separately_validated_compile_and_actual_runtime_binary(self):
        artifact=dict(target='native',bytes=100,sha256='3'*64)
        build=dict(key=self.sample['key'],runtime_identity=self.window['identity'],source_sha256=['1'*64],
                   steps=[dict(ns=400,compiler_sha256='f'*64)],ns=400,
                   artifacts=[dict(target='native',bytes=101,sha256='2'*64,original_sha256=artifact['sha256'])],
                   matching_artifact=False,input_sha256='d'*64,alternate_input_sha256='e'*64)
        build['seal']=checksum(build)
        window=self.window | dict(input_sha256='d'*64,alternate_input_sha256='e'*64,artifacts=[artifact],compile_ns=400,
                                  compile_provenance='fresh isolated build of verified source variant',compile_build=build)
        sample=self.sample | dict(measurements=dict(launch=window),retained_build_metrics=dict(binary=dict(target='native',files=[dict(bytes=200,sha256='4'*64)]),
               compile=dict(ns=900,steps=1,target='native')))
        result,_=self.read([sample])
        self.assertEqual(result['bytes'],100)
        self.assertEqual(result['compileMs'],400/1e6)
        self.assertNotIn('Compile time from separately measured historical build',result['notes'])
        build['ns']=401
        with self.assertRaises(ValueError):self.read([sample])

    def test_reject_swap_duplicate_and_invalid_median(self):
        with self.assertRaises(ValueError): self.read([self.sample, self.sample])
        with self.assertRaises(ValueError): self.read([self.sample | dict(author='Z')])
        with self.assertRaises(ValueError): self.read([self.sample | dict(measurements=dict(launch=self.window | dict(median_ns=0)))])


    def test_extended_timing_requires_its_plan_and_all_seals(self):
        from explorer.survey import measured_window
        key=self.sample['key']
        data=self.window | dict(samples_ns=[37]*256,median_ns=37,input_sha256='f'*64,output_sha256=[['c'*64]]*256)
        data['sample_seals']=[checksum(dict(key=key,window='resident',round=i,ns=37,identity=data['identity'],
            plan=data['plan'],input_sha256=data['input_sha256'],stdout=['c'*64],peak_rss_bytes=None)) for i in range(256)]
        case=dict(key=key,identity=data['identity'],rounds=256,windows=['resident'])
        plan=dict(controls=[],input_sha256=data['input_sha256'],cases=[case])
        cohorts={data['plan']:dict(public_plan=plan)}
        self.assertEqual(measured_window(data,key,'resident',cohorts)['runs'],256)
        with self.assertRaises(ValueError):measured_window(data,key,'resident',{})
        with self.assertRaises(ValueError):measured_window(data | dict(samples_ns=[37]*255),key,'resident',cohorts)
        with self.assertRaises(ValueError):measured_window(data | dict(sample_seals=data['sample_seals'][:-1]),key,'resident',cohorts)
        case['rounds']=10
        with self.assertRaises(ValueError):measured_window(data,key,'resident',cohorts)

    def test_long_single_requires_sealed_minute_scale_policy(self):
        from explorer.survey import measured_window
        key=self.sample['key']
        data=self.window | dict(samples_ns=[90_000_000_000],median_ns=90_000_000_000,warmup_ns=[],input_sha256='f'*64,output_sha256=[['c'*64]])
        case=dict(key=key,identity=data['identity'],rounds=1,windows=['resident'])
        plan=dict(controls=[],input_sha256=data['input_sha256'],cases=[case],sampling_policy='long-single-v1',warmups=0,minimum_window_ns=60_000_000_000)
        def seal(window):
            return window | dict(sample_seals=[checksum(dict(key=key,window='resident',round=0,ns=window['samples_ns'][0],identity=window['identity'],plan=window['plan'],input_sha256=window['input_sha256'],stdout=['c'*64],peak_rss_bytes=None))])
        data=seal(data)
        cohorts={data['plan']:dict(public_plan=plan)}
        self.assertEqual(measured_window(data,key,'resident',cohorts)['runs'],1)
        with self.assertRaises(ValueError):measured_window(data,key,'resident',{})
        with self.assertRaises(ValueError):measured_window(seal(data | dict(samples_ns=[1_000_000],median_ns=1_000_000)),key,'resident',cohorts)
        with self.assertRaises(ValueError):measured_window(data | dict(warmup_ns=[1]),key,'resident',cohorts)
        case['rounds']=4
        with self.assertRaises(ValueError):measured_window(data,key,'resident',cohorts)
        case['rounds']=1
        del plan['sampling_policy']
        with self.assertRaises(ValueError):measured_window(data,key,'resident',cohorts)

    def test_recovered_adapter_details_and_source_counts(self):
        sample=self.sample | dict(adapter_provenance={'descriptions':['Restore the author input entrypoint.']},
                                  source_files=[{'sha256':'a'*64,'loc':9}])
        row=self.read([sample])[0]
        self.assertIn('Restore the author input entrypoint.',row['notes'])
        with self.assertRaises(ValueError):
            self.read([sample | dict(source_files=[{'sha256':'a'*64,'loc':10}])])
        with self.assertRaises(ValueError):
            self.read([sample | dict(adapter_provenance={'descriptions':[42]})])

    def test_adapter_kind_is_visible_and_validated(self):
        row=self.sample | dict(adapter_provenance={'kind':'performance adaptation', 'descriptions':['General queue tie-break.']})
        result,_=self.read([row])
        self.assertIn('Performance adaptation to submitted source',result['notes'])
        self.assertIn('General queue tie-break.',result['notes'])
        with self.assertRaises(ValueError):
            self.read([row | dict(adapter_provenance={'kind':'undocumented', 'descriptions':[]})])

    def test_combined_adapter_kind(self):
        row=self.sample | dict(adapter_provenance={'kind':'logic repair and performance adaptation', 'descriptions':['Skip algebraically zero factors.']})
        result,_=self.read([row])
        self.assertIn('Logic repair and performance adaptation to submitted source',result['notes'])
        self.assertIn('Skip algebraically zero factors.',result['notes'])

    def test_sql_classifies_the_actual_engine(self):
        from explorer.runtime_variants import RUNTIMES, identify
        self.assertEqual(identify('SQL', dict(executable='/bin/sqlite3', argv=[])), 'SQLite')
        self.assertEqual(identify('SQL', dict(executable='/bin/duckdb', argv=[])), 'DuckDB')
        driver = dict(executable='/bin/python3', argv=['python3', 'driver.py'])
        with self.assertRaises(ValueError):
            identify('SQL', driver)
        driver['files'] = {'/lib/libduckdb.dylib': 'a' * 64}
        self.assertEqual(identify('SQL', driver), 'DuckDB')
        driver['files']['/lib/libsqlite3.dylib'] = 'b' * 64
        with self.assertRaises(ValueError):
            identify('SQL', driver)
        self.assertEqual(RUNTIMES['SQL'], {'DuckDB': 'interpreted', 'SQLite': 'vm'})

    def test_guile_runtime_distinguishes_compiled_bytecode(self):
        from explorer.runtime_variants import RUNTIMES, identify
        identity = dict(executable='/usr/bin/guile', argv=['guile', '--no-auto-compile', 'program.scm'])
        self.assertEqual(identify('Scheme', identity), 'Guile')
        identity['argv'] = ['guile', '--no-auto-compile', '-c', '(load-compiled "program.go")']
        self.assertEqual(identify('Scheme', identity), 'Guile bytecode')
        self.assertEqual(RUNTIMES['Scheme']['Guile bytecode'], 'vm')

    def test_reject_mixed_window_identities(self):
        resident=self.window | dict(identity='d'*64)
        with self.assertRaises(ValueError):
            self.read([self.sample | dict(measurements=dict(launch=self.window,resident=resident))])

if __name__ == '__main__': unittest.main()
