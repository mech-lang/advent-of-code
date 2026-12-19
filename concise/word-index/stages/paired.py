"""Reconstruct paired development studies from pinned inputs, tools and build identities."""
import csv
import gzip
import json
from collections import defaultdict
from random import Random
from statistics import median

from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from evidence import check_replay
from focus_study import script

require = pt.require
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'


def read(path):
    return json.loads(path.read_bytes())


def inputs():
    manifest = ROOT_DIR / 'inputs.json'
    require(pt.file_digest(manifest) == PIN, 'changed workloads')
    return read(manifest)['daily']


def inventory(folder):
    report = read(folder/'builds.json')
    check_replay(folder, report)
    cases = report['cases']
    require(set(cases) == {f'{i:02}-short' for i in range(1,13)}, 'missing build')
    for key, case in cases.items():
        require(case['obj'] == case['object_sha256'], 'object identity')
    return cases


def checks(folder, cases):
    rows = set()
    work = inputs()
    for row in csv.DictReader((folder/'private.csv').read_text().splitlines()):
        key, label = row['key'], row['dataset']
        meta = work[label][key]
        require((label, key) not in rows and row['input'] == meta['input']
                and row['output'] == row['expected'] == meta['stdout']
                and row['image'] == cases[key]['exe'], 'changed private result')
        rows.add((label, key))
    require(rows == {(d, k) for d in work for k in cases}, 'incomplete private checks')


def compare(directory, day, arms):
    work = inputs()
    plans = read(directory/'pilot.json')
    seals = read(directory/'seals.json')
    require(list(work) == list(plans) == list(seals) and len(work) == 4, 'missing input group')
    uid = plans['original']['run_id']
    rng = Random(72011593)
    ref = baseline(ROOT_DIR)
    code = script(day)
    tools = dict(ref['tools'], **{'protocol.py': pt.digest(code)})
    ns = {}
    exec(code, ns)
    key = f'{day:02}-short'
    family = len(work) * len(pt.WINDOWS) * (len(arms)-1)
    with gzip.open(directory/'samples.ndjson.gz', 'rb') as f:
        for label, plan in plans.items():
            cases = {name:dict(ref['cases'][key], key=name, exe=b['exe'], build=b,
                               **work[label][key]) for name, b in arms.items()}
            expected = dict(ref, run_id=uid, seed=rng.getrandbits(63), tools=tools, study='development',
                            compiler=None, checks=None, dataset=label, cases=cases, rounds=1024)
            require(plan == expected and list(cases) == list(plan['cases']) and
                    plan['warmups'] == 4 and seals[label] == pt.seal(plan), 'changed plan')
            count = 1028 * len(arms) * len(pt.WINDOWS)
            bins = ns['verify_samples'](plan, events(f, count, defaultdict(list)), seals[label])
            for window in pt.WINDOWS:
                x = bins['base', window]
                for name in list(arms)[1:]:
                    y = bins[name, window]
                    pairs = list(zip(x, y, strict=True))
                    require(len(pairs) == 1024 and all(a > 0 and b > 0 for a,b in pairs), 'bad sample')
                    yield (directory.name, label, window, name, median(x)/1000, median(y)/1000,
                           median(b-a for a,b in pairs)/1000, *interval([b/a for a,b in pairs], family))
        require(not f.read(1), 'extra records')
