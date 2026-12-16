"""Verify development batches separately from the qualification runs."""
import csv
import hashlib
import importlib.util
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
MANIFEST = '3197a2d5b480ea72c806a2969e73e9e1a0d7cc5223deaa3f1141e9cfc59e886f'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_batch(tag):
    base = ROOT / tag
    spec = importlib.util.spec_from_file_location(tag, base / 'protocol.py')
    pt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pt)
    plan = json.loads((base / 'plan.json').read_bytes())
    pin = (base / 'pin').read_text().strip()
    for name, value in plan['tools'].items():
        if name != 'meter.dylib':
            require(digest(base / name) == value, name)
    with (base / 'samples.ndjson').open() as f:
        samples = pt.verify_samples(plan, map(json.loads, f), pin)
    cases = plan['cases']
    mech = {v['day']: k for k, v in cases.items() if k.startswith('s')}
    family = 2 * (len(cases) - len(mech))
    with (base / 'results.csv').open() as f:
        rows = list(csv.DictReader(f))
    require(Counter((r['code'], r['window']) for r in rows) == Counter(samples.keys()), tag)
    for row in rows:
        code, w = row['code'], row['window']
        case = cases[code]
        require((case['day'], case['key'], case['profile']) ==
                (int(row['day']), row['key'], row['profile']), code)
        a, b = samples[mech[case['day']], w], samples[code, w]
        require(len(a) == len(b) == plan['rounds'], code)
        ratios = [x/y for x, y in zip(a, b)]
        blocks = [math.sqrt(x*y) for x, y in zip(ratios[::2], ratios[1::2])]
        fields = ('standard_ns', 'median_ns', 'low', 'standard_divided_by_other', 'high')
        require([median(a), median(b), *pt.interval(blocks, family)] ==
                [float(row[k]) for k in fields], code)
    print(tag, len(samples) * (plan['rounds'] + plan['warmups']), 'verified records')


def main():
    manifest = ROOT / 'files.sha256'
    require(digest(manifest) == MANIFEST, 'manifest')
    for line in manifest.read_text().splitlines():
        expected, path = line.split('  ', 1)
        require(digest(ROOT / path) == expected, path)
    for tag in ('pilot', 'versus', 'pilotall'):
        verify_batch(tag)
    observations = [n for p in (ROOT / 'diagnostics').glob('*-raw.json')
                    for series in json.loads(p.read_bytes()).values() for n in series]
    require(len(observations) == 18316 and all(type(n) is int and n > 0 for n in observations),
            'diagnostic values')
    print(len(observations), 'diagnostic durations checked for count and sign')


if __name__ == '__main__':
    main()
