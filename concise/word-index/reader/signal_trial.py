"""Separate launch experiment with a generic three-level signal at several lengths."""
import csv
import json
import random
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

from balanced_report import interval
from signal_tests import digest

sizes = (31, 1024, 16383, 16384, 65536, 1048576)
fields = 'bytes round position build executable input stdout ns'.split()
arms = ['textout', 'borrow']


def workload(n):
    # One line, all three markers. The leading X cannot contribute a rise.
    q, k = divmod(n-1, 4)
    data = b'XYZX'*q+b'XYZX'[:k]+b'\n'
    answer = f'{q + (42,42,19,7)[k]}\n{n}\n'.encode()
    return data,answer


def schedule():
    order = random.Random(11960812)
    for i in range(-4,128,2):
        for n in order.sample(sizes,len(sizes)):
            pair = order.sample(arms,2)
            for j in [0,1]:
                for slot,build in enumerate(pair[::1-2*j]):
                    yield n,i+j,slot,build


def stamps(file):
    logs = [json.loads(s) for s in file.read_text().splitlines()]
    marks = {r['command'].split('-')[1]:r['exe'] for r in logs if r['command'].startswith('peaks-')}
    assert set(marks)==set(arms) and len(set(marks.values()))==2
    return marks


def run(root):
    env = dict(PATH='/usr/bin:/bin', LC_ALL='C', HOME='.', TMPDIR='.')
    builds = stamps(root/'checks.ndjson')
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(fields)
    for size,idx,pos,name in schedule():
        data,answer = workload(size)
        exe = root/('peaks-'+name)
        assert digest(exe.read_bytes()) == builds[name]
        t0 = time.perf_counter_ns()
        p = subprocess.Popen(['./'+exe.name], cwd=root, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        output, error = p.communicate(data)
        dt = time.perf_counter_ns()-t0
        if p.returncode or error or output != answer or dt<=0 or digest(exe.read_bytes()) != builds[name]:
            raise ValueError((size,idx,pos,name,dt,error[:64]))
        out.writerow([size,idx,pos,name,builds[name],digest(data),digest(answer),dt])


def report(root):
    identities = stamps(root/'checks.ndjson')
    cases = {n:list(map(digest,workload(n))) for n in sizes}
    data = {}
    with (root/'times.csv').open() as f:
        rows = csv.DictReader(f)
        assert rows.fieldnames == fields
        for row,(n,idx,pos,name) in zip(rows,schedule(),strict=True):
            assert list(row.values())[:-1] == [str(n),str(idx),str(pos),name,identities[name],*cases[n]]
            assert int(row['ns'])>0
            if idx>=0:
                data[n,idx,name] = int(row['ns'])
    print('bytes previous_us current_us paired_delta_us lower ratio upper')
    for n in sizes:
        x,y = [[data[n,i,b] for i in range(128)] for b in arms]
        pairs = list(zip(x,y,strict=True))
        print(n,median(x)/1000,median(y)/1000,median(b-a for a,b in pairs)/1000,
              *interval([b/a for a,b in pairs],len(sizes)))


if __name__=='__main__':
    {'run':run,'report':report}[sys.argv[1]](Path(sys.argv[2]).resolve())
