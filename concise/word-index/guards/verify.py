"""Validate the four input identities, timed image records, counts and scopes before summarizing."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import csv
import gzip
import json
import sys

from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from focus_study import script

HERE = Path(__file__).resolve().parent
PILOTS = {
    'p2': (2, 'base local batch local-batch'),
    'p5': (5, 'base heap inline-pool-direct'),
    'p8': (8, 'base heap copy heap-copy'),
    'g5': (5, 'base checks local pool'),
    's7': (7, 'base local reader reader-buffer'),
}
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'

def load(file):
    return json.loads(file.read_bytes())

def require(ok, message):
    if not ok:
        raise ValueError(message)

def verify():
    require(pt.file_digest(ROOT_DIR/'inputs.json') == PIN, 'changed workloads')
    workloads = load(ROOT_DIR/'inputs.json')['daily']
    before = load(HERE.parent/'ordered/builds.json')['cases']
    after = load(HERE/'builds.json')['cases']
    require(len(before) == 12 and set(before) == set(after), 'inventory')
    changes = {3, 4, 5, 7, 9, 10, 12}
    for key, orig in before.items():
        entry = after[key]
        diff = {k for k in orig.keys() | entry.keys() if orig.get(k) != entry.get(k)}
        require(diff == ({'obj','object_sha256','exe'} if orig['day'] in changes else set()), key)
        require(entry['obj'] == entry['object_sha256'], key+' object')
    private = set()
    for row in csv.DictReader((HERE/'private.csv').open()):
        k = row['key']
        name = row['dataset']
        expected = workloads[name][k]
        require((k, name) not in private and row['input'] == expected['input']
                and row['expected'] == row['output'] == expected['stdout']
                and row['image'] == after[k]['exe'], 'private input replay')
        private.add((k, name))
    require(private == {(k,name) for k in before for name in workloads}, 'missing input replay')
    table = csv.writer(sys.stdout, lineterminator='\n')
    table.writerow('experiment input window arm n base_median_us arm_median_us delta_us lower ratio upper'.split())
    ref = baseline(ROOT_DIR)
    for name, (day, group) in PILOTS.items():
        arms = group.split()
        key = f'{day:02}-short'
        folder = HERE/'pilots'/name
        plans = load(folder/'pilot.json')
        require(plans.keys() == workloads.keys() and len(plans) == 4, name+' datasets')
        code = script(day)
        namespace = {}
        exec(code, namespace)
        tools = dict(ref['tools'], **{'protocol.py':pt.digest(code)})
        seals = load(HERE/'visit-hashes.json')[name]
        require({label:pt.seal(p) for label,p in plans.items()} == seals, 'changed visit')
        with gzip.open(folder/'samples.ndjson.gz', 'rb') as records:
            for label,p in plans.items():
                require(p['dataset'] == label and p['tools'] == tools and list(p['cases']) == arms
                        and p['study'] == 'development' and (p['warmups'],p['rounds']) == (4,1024),
                        'unexpected pilot protocol')
                for arm,c in p['cases'].items():
                    inv = after if name == 's7' or (name == 'g5' and arm in ('checks','pool')) else before
                    expected = inv[key]
                    require(c['exe'] == c['build']['exe'] and c['day'] == day and c['key'] == arm
                            and c['source'] == expected['source'] and c['lang'] == 'Mech'
                            and c['build']['obj'] == expected['obj'] == c['build']['object_sha256']
                            and all(c[f] == value for f,value in workloads[label][key].items()), 'identity')
                    if arm == 'base' or (name == 'g5' and arm == 'checks'):
                        require(c['build'] == expected, 'reference compiler product')
                    require(c['build'] == plans['original']['cases'][arm]['build'], 'changed arm')
                n = (p['rounds'] + p['warmups']) * len(arms) * 2
                bins = namespace['verify_samples'](p, events(records,n,defaultdict(list)), seals[label])
                for window in pt.WINDOWS:
                    a = bins['base', window]
                    for arm in arms[1:]:
                        b = bins[arm, window]
                        pairs = list(zip(a,b,strict=True))
                        require(len(pairs) == 1024 and all(x>0 and y>0 for x,y in pairs), 'samples')
                        stats = interval([y/x for x,y in pairs], 8*(len(arms)-1))
                        delta = median(y-x for x,y in pairs)
                        table.writerow([name,label,window,arm,len(a),
                            *[f'{v/1000:.3f}' for v in [median(a), median(b), delta]],
                            *[f'{x:.6f}' for x in stats]])
            require(not records.read(1), 'extra samples')

if __name__ == '__main__':
    verify()
