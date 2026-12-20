"""Exercise the launch guards and archive layer without timing a new solver."""
from collections import deque
import errno
import gzip
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import study
from study import precision, replay, reserve, pt


BASE_PLANS = replay.plans


class Fresh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study.configure()
        cls.out = study.HERE/'p01/results'
        cls.visits = replay.schedule(cls.out)

    def setUp(self):
        scratch=TemporaryDirectory(dir='/private/tmp')
        self.addCleanup(scratch.cleanup)
        self.root=Path(scratch.name)
        self.panel=self.root/'p01'
        self.results=self.panel/'results'
        self.results.mkdir(parents=True)
        for f in precision.PINS:
            shutil.copy(self.out/f,self.results/f)

    def test_unique_draws_and_unchanged_controls(self):
        self.assertEqual(len(study.panel_set(study.HERE)),8)
        old=set()
        fresh=set()
        for panel in study.PANELS:
            for name, plan in replay.schedule(study.HERE/panel/'results'):
                fresh.add(plan['seed'])
                old.add(precision.seed(panel,name))
                self.assertEqual((plan['seed'],plan['rounds'],plan['warmups'],len(plan['cases'])),
                                 (study.seed(panel,name),256,4,34))
        self.assertEqual(len(old|fresh),512)

    def test_reject_any_earlier_panel(self):
        for p in study.PANELS:
            with self.subTest(p):
                shutil.copy(study.OLD/p/'results/id.json',self.results)
                with self.assertRaisesRegex(ValueError, 'prior attempt'):
                    replay.schedule(self.results,True)

    def test_modified_schedule_or_image(self):
        shutil.copy(study.OLD/'p01/results/schedule.json',self.results)
        with self.assertRaisesRegex(ValueError,'changed schedule'):
            replay.schedule(self.results)
        inventory=study.prior.read(self.results/'builds.json')
        inventory['cases']['08-short']['exe']=inventory['cases']['01-short']['exe']
        replay.write(self.results/'builds.json',inventory)
        with self.assertRaisesRegex(ValueError,'release inventory'):
            replay.schedule(self.results,True)

    def test_no_repeat(self):
        (self.results/'samples.ndjson').write_bytes(b'interrupted\n')
        with patch.object(study,'sealed'),patch.object(study,'collect') as collect:
            with self.assertRaisesRegex(ValueError,'repeated collection'):
                study.run(self.root,study.HERE,'p01')
            collect.assert_not_called()

    def test_quiet_gap_and_recheck(self):
        busy={'paired':1}
        seq=deque([busy,{},busy]+[{}]*7)
        with patch.object(study,'workers',side_effect=seq.popleft),\
             patch.object(study.time,'sleep') as sleep,patch.object(study,'log') as log:
            study.quiet(self.panel)
            self.assertEqual(sleep.call_count,9)
            self.assertEqual(log.call_args.kwargs['quiet'],7)
            self.assertFalse(seq)

    def test_wait_on_low_disk(self):
        from types import SimpleNamespace
        sizes=[SimpleNamespace(free=n) for n in [1]+[study.HEADROOM]*7]
        with patch.object(study,'workers',return_value={}),\
             patch.object(study.time,'sleep') as sleep,patch.object(study,'log'),\
             patch.object(study.shutil,'disk_usage',side_effect=sizes):
            study.quiet(self.panel,before_reservation=True)
            self.assertEqual(sleep.call_count,7)

    def test_extra_worker_keeps_sample(self):
        # A job appearing after a start must be recorded without repeating that visit.
        with patch.object(study,'workers',return_value={'paired':1}),\
             patch.object(study,'quiet'),patch.object(study,'log') as logger,\
             patch.object(study.subprocess,'run') as launches:
            handles={'preflight':object(),'samples':object()}
            study.write(self.panel,self.visits,handles)
            expected=[(tool,key,p,handles[phase]) for tool,phase in
                      (('preflight.py','preflight'),('collect.py','samples'))
                      for key,p in self.visits if phase!='preflight' or not p['block']]
            self.assertEqual(len(expected),36)
            for call,(tool,name,p,stdout) in zip(launches.call_args_list,expected,strict=True):
                self.assertEqual(call.args[0],['/usr/bin/sandbox-exec','-f','../case.sb',
                                               study.sys.executable,'-B',tool,pt.seal(p)])
                self.assertEqual(call.kwargs,dict(check=True,cwd=self.panel/'private'/name,stdout=stdout))
            self.assertEqual(sum(c.args[0]=='end' and c.kwargs['workers']=={'paired':1}
                                 for c in logger.call_args_list),36)

    def test_incomplete_panel_stops_before_allocation(self):
        with patch.object(reserve,'reserve_empty') as calls:
            with self.assertRaisesRegex(ValueError,'incomplete panel'):
                study.collect(self.panel,self.visits[:1])
            calls.assert_not_called()

    def test_all_reservations_before_first_process(self):
        for index in range(3):
            work=self.root/str(index)
            (work/'results').mkdir(parents=True)
            with patch.object(reserve,'reserve_empty',side_effect=[100]*index+[OSError(errno.ENOSPC,'full')]),\
                 patch.object(study,'quiet'),patch.object(study,'write') as calls:
                with self.assertRaises(OSError):
                    study.collect(work,self.visits)
                calls.assert_not_called()

    def test_archive_with_saved_bytes(self):
        # Exercise the actual descriptor lifetime and archive policy. Check the
        # old bytes with the original report code in a separate temporary module state.
        old=study.OLD/'p01/results'
        for f in precision.PINS:
            shutil.copy(old/f,self.results/f)
        def copy_saved(work, visits, handles):
            with gzip.open(old/'samples.ndjson.gz','rb') as src:
                shutil.copyfileobj(src,handles['samples'])
            handles['preflight'].write((old/'preflight.ndjson').read_bytes())
        capture=io.StringIO()
        with patch.object(replay,'plans',BASE_PLANS),patch.object(study,'quiet'),\
             patch.object(study,'write',copy_saved),patch.object(study.sys,'stdout',capture):
            precision.configure()
            visits=replay.schedule(self.results)
            study.collect(self.panel,visits)
        for key in ('by-order','by-peer','by-visit','by-window'):
            self.assertEqual((self.results/(key+'.csv')).read_bytes(),(old/(key+'.csv')).read_bytes())
        self.assertFalse((self.results/'samples.ndjson').exists())
        with gzip.open(self.results/'samples.ndjson.gz','rb') as a,gzip.open(old/'samples.ndjson.gz','rb') as b:
            self.assertEqual(a.read(),b.read())
        for line in capture.getvalue().splitlines():
            if line.startswith('{'):
                print('storage control using saved records',json.loads(line)['action'])

    def test_failures_keep_partial_bytes(self):
        def interrupt(work,visits,handles):
            handles['samples'].write(b'partial')
            raise RuntimeError('stop')
        with patch.object(study,'quiet'),patch.object(study,'log'),patch.object(study,'write',interrupt):
            with self.assertRaisesRegex(RuntimeError,'stop'):
                study.collect(self.panel,self.visits)
        self.assertEqual((self.results/'samples.ndjson').read_bytes(),b'partial')
        self.assertFalse((self.results/'by-order.csv').exists())


if __name__=='__main__':
    unittest.main()
