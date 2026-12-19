"""Check fresh generated mazes against an independent triple-projection BFS/A* oracle."""
import argparse
import csv
import math
import secrets
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('concise', type=Path)
parser.add_argument('oracle', type=Path)
parser.add_argument('before', type=Path)
parser.add_argument('after', type=Path)
parser.add_argument('--seed')
args = parser.parse_args()
sys.path.insert(0, str(args.concise.resolve()))
from balanced_extensions import layouts

def digest(data):
    return sha256(data).hexdigest()

def execute(path, data):
    p = subprocess.run([path.resolve()], input=data, capture_output=True, timeout=120)
    if p.returncode or p.stderr:
        raise ValueError((path, p.returncode, p.stderr))
    return p.stdout

seed = args.seed or secrets.token_hex(16)
print('seed', seed, file=sys.stderr, flush=True)
shapes = [(4, 4), (3, 12), (4, 5), (8, 3), (24, 2)]
report = csv.writer(sys.stdout, lineterminator='\n')
report.writerow(['namespace','case','added','input','output','before','after'])
count = 0
for i, (label, data) in enumerate(layouts(shapes, seed)):
    pad = [5, 7, 8, 9, 11, 13, 17, 23][i % 8]
    regions = data.rstrip(b'\n').split(b'\n\n')
    regions[-1] = b'\n'.join(r + b'#' * pad for r in regions[-1].splitlines())
    payload = b'\n\n'.join(regions) + b'\n'
    region_solutions = [list(map(int, execute(args.oracle, r+b'\n').split())) for r in regions]
    if len(regions)!=5 or any(len(pair)!=2 for pair in region_solutions):
        raise ValueError('expected five pairs')
    answer = ''.join(f'{math.prod(xs)}\n' for xs in zip(*region_solutions)).encode()
    got = [execute(exe, payload) for exe in (args.before, args.after)]
    report.writerow([seed,label,pad,digest(payload),digest(answer),*map(digest,got)])
    sys.stdout.flush()
    if got != [answer, answer]:
        raise ValueError(label)
    count += 1
if count != 24:
    raise ValueError('incomplete')
