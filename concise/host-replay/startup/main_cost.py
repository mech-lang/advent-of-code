"""Diagnostic main() bracket. Unlike the collector this reads exactly one diagnostic on stderr."""
import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import subprocess
import sys

images, fixtures = map(Path, sys.argv[1:])
days = sorted(p.name for p in images.iterdir() if p.is_dir())
env = {'LC_ALL':'C', 'PATH':'/usr/bin:/bin', 'TMPDIR':'.', 'HOME':'.'}
rows = csv.writer(sys.stdout, lineterminator='\n')
rows.writerow(['day','round','image','input','answer','main_ns'])
rng = Random(5011721)
for i in range(-4, 128):
    rng.shuffle(days)
    for day in days:
        root = images/day
        data = (fixtures/'input'/str(int(day[:2]))).read_bytes()
        expected = (fixtures/'answers'/day).read_bytes()
        image = (root/'solver').read_bytes()
        p = subprocess.run(['./solver'], cwd=root, input=data, capture_output=True, env=env, check=True)
        ns = int.from_bytes(p.stderr, 'little')
        if len(p.stderr) != 8 or not ns or not expected or p.stdout != expected:
            raise ValueError((i, day))
        rows.writerow([day, i, *(sha256(v).hexdigest() for v in (image, data, expected)), ns])
