"""Recompute every Day 1 median from the bound observations without running submitted code."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from protocol import WINDOWS, file_digest, interval, record, require, seal

PINS = {'indexed': ('abdaea1d86e05ad7e4862095aea04694b16ff416cc4b33f93b2f7ea79900d61a',
             '7eb8ee01ade4c0f5ce369feb1d18f512a9a2416f9ab28e3a0cc05d094b787edd'),
 'optimized': ('4ee0eecf934b371a4687d84ccfca114c60a5621f719e7857b2ceb5b12aa7e2f2',
               'e5edc762f60e72dde627ce21d3a93b7de421dd6f981a4705e4d3f3f4cb77b89d'),
 'repo-compare': ('cdf2dbedcc30f0fdd436d7f466d58a93f8279330f3bc6f7e5c041f9f95274c44',
                  '5731cbb39f6a43b65a64668b960df8b575f0678e588bd49317d6502a8a6e1158'),
 'scratch': ('8dfa25c36541a3165d9b4ea1550aadd2462ccc09645435b4e4b78411fd123062',
             '5056cc90bf98ba8ca1b6956779a63d026bc8ee12b906d29b969853898865c99b'),
 'short': ('5b865c40cf2e0fbe2ee2ca1551b2fc183d4ddef453dc7068b2cb3c77c1e89756',
           '3217183b6c44be0a5248f9d92e785fa894ade9723b8ef4fbc4614d34551f531d'),
 'stages': ('f4f50290bd78368fd01029a3c6f0be4dfba72e77d3b8a2d437fb3d604e9dcdda',
            '65fb0b56c0a351a1b60854202faeca54df45a4ff6ecbc73d5ab2728c87823481')}
SOURCE = '5a023df37dd2de567d733ff952c39e3f39882fd38e8ebbf43847ec6b5badc0c1'


def rounds(plan):
    rnd = random.Random(plan['seed'])
    keys = sorted(plan['cases'])
    for n in range(-plan['warmups'], plan['rounds'], 2):
        orders = {w: rnd.sample(keys, k=len(keys)) for w in WINDOWS}
        for side in range(2):
            for window in rnd.sample(list(orders), k=2):
                order = orders[window]
                for i, label in enumerate(order if not side else reversed(order)):
                    yield [n + side, 1, window, i, label]


def admit(plan, pin, rows):
    require(seal(plan) == pin, 'unreviewed plan')
    cases = plan['cases']
    require(plan['protocol'] == 'paired-single-day-v2' and plan['rounds'] > 0
            and plan['rounds'] % 2 == plan['warmups'] % 2 == 0, 'invalid schedule')
    require(len({case['exe'] for case in cases.values()}) == len(cases), 'shared image')
    require(len({case['input'] for case in cases.values()}) == 1, 'mixed inputs')
    samples = defaultdict(list)
    for label in cases:
        case = cases[label]
        if label == 'both' or (label[0] in 'vg' and label[1:].isdigit()):
            b = case['build']
            source = file_digest(ROOT / 'published.mec') if label == 'both' else SOURCE
            require(b['source'] == case['source'] == source and b['exe'] == case['exe']
                    and b['backend'] == 'cranelift' and b['profile'] == case['profile']
                    and b['object_sha256'] == b['obj'], 'unbound build')
            require(not any(key in symbol for symbol in b['imports'] for key in
                            ('histogram', 'sort_ends', 'ranked', 'stdin_bytes')),
                    'unexpected program helper')
            require('_mech_thin_sort_indices' in b['imports'], 'missing full sort')
    rows = iter(rows)
    for event in rounds(plan):
        c = cases[event[-1]]
        row = next(rows, None)
        require(type(row) is list and len(row) == 5, 'missing or incomplete sample')
        ns = row[2]
        require(type(ns) is int and ns > 0 and row == record(pin, event, seal(c), ns, c['stdout']),
                'bad measurement or changed binding')
        if event[0] >= 0:
            samples[event[-1], event[2]].append(ns)
    require(next(rows, None) is None, 'unplanned sample')
    return samples


def check_generated():
    root = ROOT / 'short'
    build = json.loads((root / 'm1.build').read_text())
    plan = json.loads((root / 'daily.json').read_text())
    require(plan['cases']['v05']['build'] == build, 'different reported build')
    require(file_digest(ROOT / 'run.mcfg') == build['config'], 'configuration changed')
    require(file_digest(ROOT / 'published.mec') == json.loads(
        (root / 'published.build').read_text())['source'], 'checked-in version changed')
    programs = {'m1': 'day1', 'equivalent1': 'equivalent1', 'probe-keys': 'probe-keys',
                'probe-repeat': 'probe-repeat', 'probe-range': 'probe-range'}
    manifests = {}
    for name, src in programs.items():
        m = json.loads((root / (name + '.build')).read_text())
        require(m['compiler'] == build['compiler'] and m['profile'] == build['profile']
                and m['source'] == file_digest(ROOT / (src + '.mec')), 'different test source')
        require(('_mech_thin_scratch_bytes' in m['imports']) == (name != 'probe-range'),
                'unexpected count lowering')
        require(('_mech_thin_sort_indices' in m['imports']) == (name in ('m1','equivalent1')),
                'unexpected sort lowering')
        manifests[name] = m
    require(manifests['equivalent1']['exe'] == build['exe'], 'different rewritten binary')
    for file, n in [('checks',512), ('extra',160), ('repeats',180), ('holdout',264),
                    ('all-days.ndjson',24)]:
        records = list(map(json.loads, (root / file).read_text().splitlines()))
        require(len(records) == n, 'incomplete generated suite')
        for i, row in enumerate(records):
            require(row[-1] == row[-2], 'answer mismatch')
            if file == 'checks':
                require(row[0] == i and row[3] == manifests[row[1]]['exe'], 'wrong test binary')
            elif file == 'repeats':
                require(row[0] == i and row[1] == manifests['probe-repeat']['exe'], 'repeat mismatch')
            elif file == 'holdout':
                require(row[3] == build['exe'], 'wrong perturbation binary')
            elif file == 'extra':
                require(row[0] == i, 'missing format case')
            elif file == 'all-days.ndjson':
                all_days = json.loads((root / 'all-days.json').read_text())
                other = all_days['m' + str(row[0])]
                require(other['compiler'] == build['compiler'] and row[2:4] == [other['exe'], other['source']],
                        'different cross-day build')
        if file == 'all-days.ndjson':
            require({tuple(r[:2]) for r in records} == {(day, variant) for day in range(1, 13)
                    for variant in ('audit', 'input')}, 'missing day or variant')
        if file == 'holdout':
            require({tuple(r[:3]) for r in records} == {(width,n,mode) for width in range(1,23)
                    for n in (10,100,1000,10000) for mode in ('uniform','mismatch','crlf')},
                    'missing decimal width, length or variant')


def replay():
    check_generated()
    require(file_digest(ROOT / 'day1.mec') == SOURCE, 'source changed')
    for name, (pin, raw) in PINS.items():
        loc = ROOT / name
        plan = json.loads((loc / 'daily.json').read_text())
        require(file_digest(loc / 'raw.ndjson') == raw, 'unreviewed timing vector')
        for leaf in ('reader.c', 'protocol.py', 'daily_collect.py'):
            parent = ROOT if leaf.startswith('daily') else ROOT.parent
            require(file_digest(parent / leaf) == plan['tools'][leaf], 'changed tool ' + leaf)
        samples = admit(plan, pin, map(json.loads, (loc / 'raw.ndjson').read_text().splitlines()))
        print(name, plan['rounds'], 'paired rounds')
        for window in WINDOWS:
            for label in sorted(plan['cases']):
                x = samples[label, window]
                print(f'{window:8} {label:8} {median(x)/1000:10.3f} us', end='')
                for peer, lang in [('p02', 'Nim'), ('p01', 'C diagnostic')]:
                    if peer in plan['cases']:
                        y = samples[peer, window]
                        lo, center, hi = interval([a/b for a, b in zip(x, y)], 4)
                        print(f'  {median(x)/median(y):.4f}x {lang}  paired {center:.4f} [{lo:.4f}, {hi:.4f}]', end='')
                print()


if __name__ == '__main__':
    replay()
