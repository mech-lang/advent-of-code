"""Verify compiler and host trials against the pinned workloads and reconstruct paired intervals."""
import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from focus_study import script

HERE = Path(__file__).resolve().parent
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'
TRIALS = {
    'location2': (2, ['cursor', 'prefix'], 'residency'),
    'calls1': (1, ['near'], None),
    'calls2': (2, ['near'], None),
    'calls8': (8, ['near'], None),
    'policy8': (8, ['heap-copy-smaller', 'heap-copy-speed', 'heap-copy-cold'], 'line-policy'),
    'gather8': (8, ['scalar', 'twowide', 'octet', 'row', 'page'], None),
}
HOSTS = {
    'residency': 'base cursor prefix rank cursor-rank',
    'line-policy': 'base heap-copy-smaller heap-copy-speed heap-copy-normal heap-copy-compact heap-copy-cold heap-speed',
}

def read(path):
    return json.loads(path.read_bytes())

def builds(name):
    return read(HERE / name / 'builds.json')['cases']

def check_private(folder, inputs):
    rows = set()
    for row in csv.DictReader((HERE / folder / 'private.csv').open()):
        key, label = row['key'], row['dataset']
        fixture = inputs[label][key]
        pt.require((label, key) not in rows and row['input'] == fixture['input']
                   and row['output'] == row['expected'] == fixture['stdout']
                   and row['image'] == builds(folder)[key]['exe'], 'changed private result')
        rows.add((label, key))
    pt.require(rows == {(d, k) for d in inputs for k in builds(folder)}, 'incomplete private checks')

def check_screen(name, images, original):
    scores, order = {}, set()
    with gzip.open(HERE / 'screens' / (name + '.csv.gz'), 'rt') as raw:
        for row in csv.DictReader(raw):
            k, a = row['day'], row['arm']
            n, s = int(row['round']), int(row['index'])
            key, pos = (k, a, n), (k, s, n)
            pt.require(row['image'] == images[k][a]['exe'] and row['input'] == original[k]['input']
                       and row['answer'] == original[k]['stdout'] and key not in scores
                       and pos not in order and 0 <= s < len(images[k]) and int(row['ns']) > 0, 'invalid launch')
            order.add(pos)
            scores[key] = int(row['ns'])
    pt.require(set(scores) == {(k, a, n) for k in images for a in images[k] for n in range(-4, 256)},
               'incomplete launch screen')

def verify():
    pt.require(pt.file_digest(ROOT_DIR / 'inputs.json') == PIN, 'workload manifest')
    inputs = read(ROOT_DIR / 'inputs.json')['daily']
    base = builds('../frame')
    keys = {f'{i:02}-short' for i in range(1, 13)}
    pt.require(base.keys() == builds('near').keys() == keys and base == builds('lanes'), 'baseline mismatch')
    for folder in ['near', 'lanes']:
        check_private(folder, inputs)
    check_screen('call-screen', {k:dict(base=base[k], near=builds('near')[k]) for k in keys}, inputs['original'])
    hosts = {}
    for name, arms in HOSTS.items():
        runs = read(HERE / 'screens' / (name + '-hosts.json'))
        expected = {'08-short'} if name == 'line-policy' else {f'{i:02}-short' for i in (1, 2, 3, 4, 11)}
        pt.require(runs.keys() == expected, 'host screen days')
        for key, group in runs.items():
            pt.require(group.keys() == set(arms.split()), 'host arms')
            for arm, record in group.items():
                pt.require(record.keys() == {'obj', 'exe', 'prebuilt_host_sha256'}
                           and record['obj'] == base[key]['obj'], 'unexpected host or application')
                if arm == 'base':
                    pt.require(dict(base[key], **record) == base[key], 'relink changed executable')
        check_screen(name, runs, inputs['original'])
        hosts[name] = runs
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('trial input window candidate pairs baseline_us candidate_us paired_delta_us lower ratio upper'.split())
    ref = baseline(ROOT_DIR)
    for trial, (day, arms, hostset) in TRIALS.items():
        path = HERE / trial
        key = f'{day:02}-short'
        code = script(day)
        tools = dict(ref['tools'], **{'protocol.py':pt.digest(code)})
        validator = {}
        exec(code, validator)
        variants = {'base':base[key]}
        for arm in arms:
            if hostset:
                variants[arm] = dict(base[key], **hosts[hostset][key][arm])
            else:
                image = builds(arm)[key]
                pt.require(image['obj'] == image['object_sha256']
                           and dict(base[key], obj=image['obj'], object_sha256=image['obj'], exe=image['exe']) == image,
                           'compiler changed another factor')
                variants[arm] = image
        plans = read(path / 'pilot.json')
        seals = read(path / 'seals.json')
        pt.require(plans.keys() == inputs.keys() == seals.keys() and len(plans) == 4, 'dataset list')
        with gzip.open(path / 'samples.ndjson.gz', 'rb') as raw:
            for label, plan in plans.items():
                pt.require(plan['dataset'] == label and plan['study'] == 'development' and plan['tools'] == tools
                           and list(plan['cases']) == list(variants) and (plan['rounds'], plan['warmups']) == (1024, 4)
                           and pt.seal(plan) == seals[label], 'changed schedule')
                for name, build in variants.items():
                    case = dict(ref['cases'][key], key=name, exe=build['exe'], build=build, **inputs[label][key])
                    pt.require(case == plan['cases'][name], 'changed program or input')
                bins = validator['verify_samples'](plan, events(raw, 1028*len(variants)*2, defaultdict(list)), seals[label])
                for window in pt.WINDOWS:
                    for name in arms:
                        x, y = bins['base', window], bins[name, window]
                        pairs = list(zip(x, y, strict=True))
                        pt.require(len(pairs) == 1024 and all(a>0 and b>0 for a,b in pairs), 'missing observations')
                        family = 24 if trial.startswith('calls') else 8*len(arms)
                        ci = interval([b/a for a,b in pairs], family)
                        out.writerow([trial, label, window, name, len(pairs), median(x)/1000, median(y)/1000,
                                      median(b-a for a,b in pairs)/1000, *ci])
            pt.require(not raw.read(1), 'extra samples')

if __name__ == '__main__':
    verify()
