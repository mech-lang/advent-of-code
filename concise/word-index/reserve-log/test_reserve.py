"""Replay saved bytes through the new log path without running a solver."""
import errno
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import reserve
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'precision'))
import precision as reference


@unittest.skipUnless(sys.platform=='darwin','Darwin fcntl')
class Reservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference.configure()
        cls.first = reference.HERE/'p01'/'results'
        cls.visits = reference.replay.schedule(cls.first)
        cls.sizes, cls.total = reserve.capacity(reference.pt,cls.visits)

    def setUp(self):
        temp = TemporaryDirectory(dir='/private/tmp')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root/'results'
        self.out.mkdir()

    def test_sdk(self):
        subprocess.run(['/usr/bin/cc','-std=gnu11','-fsyntax-only','-Wall','-Wextra','-Werror',
                        str(Path(__file__).with_name('layout.c'))],check=True)

    def test_existing_file_preserved(self):
        previous = self.out/'samples.ndjson'
        previous.write_bytes(b'old')
        with self.assertRaises(FileExistsError):
            with reserve.streams(self.out,dict(preflight=1000,samples=1000)):
                self.fail('overwrote a prior stream')
        self.assertEqual(previous.read_bytes(),b'old')

    def test_failure_before_process(self):
        with patch.object(reference.replay,'schedule',return_value=self.visits[:1]), \
             patch.object(reserve,'write_visits') as call, \
             patch.object(reserve.fcntl,'fcntl',side_effect=OSError(errno.ENOSPC,'full')):
            with self.assertRaises(OSError) as exc:
                reserve.collect(self.root,reference.replay)
            self.assertEqual(exc.exception.errno,errno.ENOSPC)
            call.assert_not_called()

    def test_reject_short_or_unbacked_allocation(self):
        for reported in [50,5000]:
            with self.subTest(reported=reported), (self.root/str(reported)).open('xb') as f:
                response=reserve.STORE.pack(4,3,0,5000,reported)
                with patch.object(reserve.fcntl,'fcntl',return_value=response):
                    with self.assertRaises(OSError) as exc:
                        reserve.reserve_empty(f,5000)
                    self.assertEqual(exc.exception.errno,errno.ENOSPC)

    def test_failure_on_second_allocation(self):
        alloc=reserve.reserve_empty
        seen=[]
        def allocate(f,n):
            seen.append(n)
            if len(seen)==2:
                raise OSError(errno.ENOSPC,'second reservation')
            return alloc(f,n)
        with patch.object(reference.replay,'schedule',return_value=self.visits[:1]), \
             patch.object(reserve,'write_visits') as call,patch.object(reserve,'reserve_empty',allocate):
            with self.assertRaises(OSError):
                reserve.collect(self.root,reference.replay)
            call.assert_not_called()
            self.assertEqual(len(seen),2)

    def test_partial_write_remains(self):
        with self.assertRaisesRegex(RuntimeError,'interrupted'):
            with reserve.streams(self.out,dict(preflight=1024,samples=10000)) as handles:
                handles['samples'].write(b'event\n')
                raise RuntimeError('interrupted')
        self.assertEqual((self.out/'samples.ndjson').read_bytes(),b'event\n')

    def test_cannot_truncate_log_on_archive_failure(self):
        f=self.out/'samples.ndjson'
        f.write_bytes(b'event\n')
        with patch.object(reserve.gzip,'open',side_effect=OSError(errno.ENOSPC,'full')):
            with self.assertRaises(OSError):
                reserve.archive(self.out)
        self.assertEqual(f.read_bytes(),b'event\n')

    def test_shape_bound(self):
        pt=reference.pt
        plans=self.visits[:1]
        sizes,n=reserve.capacity(pt,plans)
        self.assertEqual(n,17680)
        _,plan=plans[0]
        maximum=0
        for event in pt.schedule(plan):
            record=pt.record('1'*64,event,'2'*64,(1<<64)-1,'3'*64)
            maximum += len(pt.canonical(record))+1
        self.assertEqual(maximum,sizes['samples'])
        with self.assertRaises(ValueError):
            reserve.capacity(pt,[])

    def test_command_and_report_path_on_archived_data(self):
        # Replace only the external launch with previously verified stdout.
        # Exercise the actual capacity, stream, sandbox command, archive and original verifier.
        import shutil
        from collections import deque
        self.out.rmdir()
        work=self.root/'p01'
        out=work/'results'
        out.mkdir(parents=True)
        for name in reference.PINS:
            shutil.copyfile(self.first/name,out/name)
        queue=deque((tool,label,plan) for tool in ('preflight.py','collect.py')
                    for label,plan in self.visits if tool!='preflight.py' or not plan['block'])
        with gzip.open(self.first/'samples.ndjson.gz','rb') as raw, \
             (self.first/'preflight.ndjson').open('rb') as pre:
            def saved(command,*,check,cwd,stdout):
                tool,label,plan=queue.popleft()
                self.assertTrue(check)
                self.assertEqual(command,['/usr/bin/sandbox-exec','-f','../case.sb',
                                          sys.executable,'-B',tool,reference.pt.seal(plan)])
                self.assertEqual(cwd,work/'private'/label)
                n=len(plan['cases'])*len(reference.pt.WINDOWS)
                source=pre
                if tool=='collect.py':
                    source=raw
                    n*=plan['rounds']+plan['warmups']
                payload=b''.join(next(source) for _ in range(n))
                self.assertEqual(stdout.write(payload),len(payload))
            with patch.object(reserve.subprocess,'run',side_effect=saved):
                reserve.collect(work,reference.replay)
            self.assertFalse(queue)
            self.assertFalse(pre.read(1))
            self.assertFalse(raw.read(1))
        for name in ('by-order.csv','by-peer.csv','by-window.csv','by-visit.csv'):
            self.assertEqual((out/name).read_bytes(),(self.first/name).read_bytes())
        with self.assertRaises(FileExistsError):
            reserve.collect(work,reference.replay)
        self.out=out

    def test_prior_partial_cannot_be_reused(self):
        (self.out/'partial.ndjson.gz').write_bytes(b'old')
        with patch.object(reserve,'write_visits') as call:
            with self.assertRaises(FileExistsError):
                reserve.collect(self.root,reference.replay)
            call.assert_not_called()

    def test_inherited_stdout_full_panel(self):
        # The process writes confirmed saved observations, not fresh observations.
        self.assertEqual(self.total,565760)
        expected=hashlib.sha256()
        with reserve.streams(self.out,self.sizes) as streams:
            for name,stream in streams.items():
                st=os.fstat(stream.fileno())
                self.assertEqual(st.st_size,0)
                self.assertGreaterEqual(st.st_blocks*512,self.sizes[name])
            samples=streams['samples']
            allocated=os.fstat(samples.fileno()).st_blocks*512
            with gzip.open(self.first/'samples.ndjson.gz','rb') as raw:
                for _,plan in self.visits:
                    n=(plan['rounds']+plan['warmups'])*len(plan['cases'])*2
                    payload=b''.join(next(raw) for _ in range(n))
                    expected.update(payload)
                    subprocess.run([sys.executable,'-B','-c',
                                    'import sys; out=sys.stdout.buffer\n'
                                    'for row in sys.stdin.buffer: out.write(row); out.flush()'],
                                   input=payload,stdout=samples,check=True)
                    self.assertEqual(os.fstat(samples.fileno()).st_blocks*512,allocated)
                self.assertFalse(raw.read(1))
        reserve.archive(self.out)
        plain=self.out/'samples.ndjson'
        self.assertEqual(hashlib.sha256(plain.read_bytes()).digest(),expected.digest())
        print('saved events',self.total,'reserved',allocated,'actual',plain.stat().st_size,
              'SHA-256',expected.hexdigest())


if __name__=='__main__':
    unittest.main()
