"""Check Day 10 answers with an externally supplied, single-region projection solver."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
from subprocess import run


def digest(data):
    return sha256(data).hexdigest()


def check(trials, binary, balanced=False):
    before = digest(binary.read_bytes())

    @lru_cache(None)
    def solve(region):
        result = run([binary], input=region + b'\n', capture_output=True, timeout=120, check=True)
        if result.stderr or not re.fullmatch(rb'[0-9]+ [0-9]+\n', result.stdout):
            raise ValueError('unexpected reference output')
        return tuple(map(int, result.stdout.split()))

    if balanced:
        inputs = json.loads((trials/'inputs.json').read_bytes())
        table = {trials/k/label/'input': v for k in ('mazes','extra') for label,v in inputs[k].items()}
        for label, cases in inputs['daily'].items():
            if label != 'original':  # Already in the permutation study.
                table[trials/'daily'/label/'input/10'] = cases['10-short']
        if len(table) != 77 or len({r['input'] for r in table.values()}) != 77:
            raise ValueError('incomplete balanced layout inventory')
    else:
        mazes = trials/'mazes'
        inputs = json.loads((mazes/'inputs.json').read_bytes())
        table = {mazes/('00-' + k)/'input/10': v for k,v in inputs.items()}
        table[trials/'changed/input/10'] = json.loads((trials/'changed/plan.json').read_bytes())['cases']['10-short']
        if len({row['input'] for row in table.values()}) != 51:
            raise ValueError('incomplete layout inventory')
    for label, expected in table.items():
        raw = label.read_bytes()
        regions = raw.rstrip(b'\n').split(b'\n\n')
        if len(regions) != 5 or digest(raw) != expected['input']:
            raise ValueError(label)
        scores = [prod(column) for column in zip(*map(solve, regions), strict=True)]
        output = ''.join(f'{n}\n' for n in scores).encode('ascii')
        if digest(output) != expected['stdout']:
            raise ValueError(label)
    if digest(binary.read_bytes()) != before:
        raise ValueError('changed oracle')
    print('projection binary', before)
    print('distinct regions', solve.cache_info().currsize)
    print('layouts with both answers checked', len(table))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trials', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--balanced', action='store_true', help='check the 77 distinct balanced inputs')
    args = parser.parse_args()
    check(args.trials.resolve(), args.binary.resolve(), args.balanced)
