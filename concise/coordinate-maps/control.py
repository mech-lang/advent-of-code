"""Paired launch + peak RSS diagnostic, separate from formal timing and the reader hook."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

def sha(b):
    return sha256(b).hexdigest()

def measure(exe, data, expected):
    env = dict(PATH='/usr/bin:/bin',LC_ALL='C',HOME='.',TMPDIR='.')
    start = time.perf_counter_ns()
    p = subprocess.Popen(['./solver'], cwd=exe.parent, env=env,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdin.write(data)
    p.stdin.close()
    pid, status, usage = os.wait4(p.pid,0)
    elapsed = time.perf_counter_ns() - start
    p.returncode = os.waitstatus_to_exitcode(status)
    out, err = p.stdout.read(), p.stderr.read()
    if pid != p.pid or p.returncode or sha(out)!=expected or err or elapsed <= 0 or usage.ru_maxrss<=0:
        raise ValueError((pid,status,err))
    return elapsed, usage.ru_maxrss, sha(out)

if sys.platform != 'darwin':
    raise ValueError('RSS in bytes requires Darwin')
before, after = map(Path,sys.argv[1:])
folders = sorted(before.glob('00-*'))
if len(folders)!=14:
    raise ValueError('expected a complete panel')
rng = random.Random(2751439)
out = csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['case','round','position','version','exe','input','answer','launch_ns','peak_bytes'])
for folder in folders:
    files = {}
    fixture = (folder/'input/10').read_bytes()
    for label,root in [('before',before),('after',after)]:
        parent = root/folder.name
        exe = parent/'10-short/solver'
        plan = json.loads((parent/'plan.json').read_text())
        cell = plan['cases']['10-short']
        if sha(exe.read_bytes())!=cell['exe'] or sha(fixture)!=cell['input']:
            raise ValueError('identity')
        files[label]=(exe,cell)
    if files['before'][1]['stdout'] != files['after'][1]['stdout']:
        raise ValueError('answer changed')
    order = list(files)
    for r in range(-4,64):
        if r%2==0:
            rng.shuffle(order)
        else:
            order.reverse()
        for pos,label in enumerate(order):
            exe,cell=files[label]
            elapsed,rss,ans=measure(exe,fixture,cell['stdout'])
            out.writerow([folder.name[3:],r,pos,label,cell['exe'],cell['input'],ans,elapsed,rss])
