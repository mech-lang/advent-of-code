"""Deterministic balanced process measurements on the independent text command."""
from pathlib import Path
import csv
import hashlib
import io
import os
import random
import subprocess
import sys
import time
from statistics import median
from balanced_report import interval

SIZES = (256, 16383, 16384, 65536, 500003)
FIELDS = 'size round slot build source object image input output ns'.split()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def schedule():
    rng = random.Random(817530110)
    sizes = list(SIZES)
    for i in range(-4, 128, 2):
        rng.shuffle(sizes)
        for size in sizes:
            order = rng.sample(['frame', 'direct'], 2)
            for j in range(2):
                for slot, build in enumerate(order if j == 0 else reversed(order)):
                    yield size, i + j, slot, build

def workload(size):
    data = (b'x-xbb' * (1 + size//5))[:size]
    return data, b'(' + data.replace(b'x', b'XY') + b')\n'

def run(root):
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(FIELDS)
    env = dict(PATH='/usr/bin:/bin', LC_ALL='C', TMPDIR='.', HOME='.')
    for n, i, slot, build in schedule():
        data, answer = workload(n)
        exe = root / build
        image = digest(exe.read_bytes())
        obj = digest((root / (build+'.project') / 'program.o').read_bytes())
        source = digest((root.parent / 'transform.mec').read_bytes())
        start = time.perf_counter_ns()
        p = subprocess.Popen(['./'+build], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env=env)
        response, err = p.communicate(data)
        dt = time.perf_counter_ns() - start
        if dt<=0 or p.returncode or err or response != answer or image != digest(exe.read_bytes()):
            raise ValueError((n, i, slot, build, dt))
        out.writerow([n, i, slot, build, source, obj, image, digest(data), digest(response), dt])

def verify(root):
    pins = {}
    for line in (root / 'transform.txt').read_text().splitlines():
        name, *fields = line.split()
        if name in ('frame', 'direct'):
            pins[name] = fields
    assert pins['frame'][1] == pins['direct'][1] and pins['frame'][2] != pins['direct'][2]
    source = digest((root / 'transform.mec').read_bytes())
    rows = csv.DictReader((root / 'transform.csv').open())
    assert rows.fieldnames == FIELDS
    workloads = {n:tuple(map(digest, workload(n))) for n in SIZES}
    times = {}
    for row, (n, i, slot, build) in zip(rows, schedule(), strict=True):
        assert list(row.values())[:-1] == [str(n),str(i),str(slot),build,source,
                                           pins[build][1],pins[build][0],*workloads[n]]
        ns = int(row['ns'])
        assert ns > 0
        if i >= 0:
            times[n, i, build] = ns
    for n in SIZES:
        x, y = [[times[n, i, name] for i in range(128)] for name in ('frame','direct')]
        pairs = list(zip(x,y,strict=True))
        print(n, median(x)/1000, median(y)/1000, median(b-a for a,b in pairs)/1000,
              *interval([b/a for a,b in pairs], len(SIZES)))

if __name__ == '__main__':
    {'run':run, 'verify':verify}[sys.argv[1]](Path(sys.argv[2]).resolve())
