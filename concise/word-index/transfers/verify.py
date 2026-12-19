"""Rebuild paired comparisons and check the recorded executable and input identities."""
import csv
import gzip
import json
import os
import subprocess
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import median

from evidence import check_digest
from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from focus_study import script

HERE = Path(__file__).resolve().parent
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'
DAYS = (8, 1, 2, 3, 4, 5, 11)
TRIALS = {'release8': (8, ['base', 'direct'])}
for day in DAYS:
    TRIALS['tail' + str(day)] = (day, ['base', 'direct', 'tail'] if day == 8 else ['base', 'tail'])

def read(path):
    return json.loads(path.read_bytes())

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

def check_text(builds):
    pins = read(HERE / 'moves/pins.json')
    previous = read(HERE / 'text-arms/pins.json')
    lines = (HERE / 'tail-transform.txt').read_text().splitlines()
    pt.require(lines[:4] == (HERE / 'transform.txt').read_text().splitlines()
               and lines[1::2] == ['28 correct checks'] * 3, 'text check count')
    for i, (arm, symbol) in enumerate(zip(['base', 'direct', 'tail'], ['base', 'direct', 'quad'])):
        name, exe, obj, host = lines[2*i].split()
        pt.require(name == ('frame' if arm == 'base' else arm)
                   and pins[symbol] == dict(exe=exe, obj=obj, host=host)
                   and host == builds[arm]['08-short']['prebuilt_host_sha256'], 'text image changed')
        if arm != 'tail':
            pt.require(previous[arm] == pins[symbol], 'different pretest executable')
    for cmd, action, folder, summary in [
        ('transform_trial.py', 'verify', '.', 'transform-summary.txt'),
        ('text_arms.py', 'report', 'text-arms', 'text-arms/summary.txt'),
        ('move_policy.py', 'report', 'moves', 'moves/summary.txt'),
    ]:
        output = subprocess.check_output([sys.executable, '-B', cmd, action, folder], cwd=HERE, env=dict(
            os.environ, PYTHONPATH=str(HERE.parent / 'dispatch' / 'tools') + os.pathsep + os.environ.get('PYTHONPATH', '')))
        pt.require(output == (HERE / summary).read_bytes(), 'text summary')

def verify():
    pt.require(pt.file_digest(ROOT_DIR / 'inputs.json') == PIN, 'workload manifest')
    inputs = read(ROOT_DIR / 'inputs.json')['daily']
    keys = {f'{d:02}-short' for d in range(1, 13)}
    builds = {}
    for arm in ['base', 'direct', 'tail', 'textout']:
        folder = HERE / ('../frame' if arm == 'base' else arm)
        build = read(folder / 'builds.json')
        cases = builds[arm] = build['cases']
        pt.require(set(cases) == keys and check_digest((folder / 'checks.txt').read_bytes(), cases) == build['checks'], 'build checks')
        if arm == 'base':
            continue
        updates = set(DAYS) if arm == 'tail' else {8}
        for k, image in cases.items():
            original = builds['base'][k]
            pt.require(dict(original, exe=image['exe'], prebuilt_host_sha256=image['prebuilt_host_sha256']) == image
                       and image['object_sha256'] == image['obj']
                       and (int(k[:2]) in updates) == (image['exe'] != original['exe']), 'unexpected program change')
        pairs = set()
        for row in csv.DictReader((folder / 'private.csv').read_text().splitlines()):
            k, label = row['key'], row['dataset']
            source = inputs[label][k]
            pt.require((k, label) not in pairs and row['input'] == source['input']
                       and row['expected'] == row['output'] == source['stdout']
                       and row['image'] == cases[k]['exe'], 'private result')
            pairs.add((k, label))
        pt.require(pairs == {(k, label) for k in keys for label in inputs}, 'missing result')
    # Time credit applies only to literally identical production images.
    for key in keys:
        selected = 'tail' if key == '08-short' else 'base'
        pt.require(builds['textout'][key] == builds[selected][key], 'cannot transfer the timing')
    check_text(builds)
    guard = (HERE / 'textout-guard.txt').read_text().splitlines()
    tested = {line.split()[0] for line in guard[::2]}
    expected = {builds['textout'][key]['prebuilt_host_sha256'] for key in ('01-short','05-short','08-short')}
    pt.require(tested == expected and len(tested) == 3 and
               guard[1::2] == ['checked 131976 calls with guarded buffers']*3, 'memory test coverage')
    text = (HERE / 'textout-transform.txt').read_text().splitlines()
    pt.require(text[:-2] == (HERE / 'tail-transform.txt').read_text().splitlines() and
               text[-2] == text[-4].replace('tail ', 'textout ') and text[-1] == text[-3], 'different text command')
    screen = read(HERE / 'screens/digits-hosts.json')
    pt.require(set(screen) == {f'{d:02}-short' for d in (1,2,3,4,11)}, 'screen days')
    for k, arms in screen.items():
        pt.require(set(arms) == {'base','typed','buffered','typed-tight','buffered-tight'}
                   and dict(builds['base'][k], **arms['base']) == builds['base'][k]
                   and all(rec['obj'] == builds['base'][k]['obj'] for rec in arms.values()), 'screen arms')
    check_screen('digits', screen, inputs['original'])
    ref = baseline(ROOT_DIR)
    seen = set()
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('trial input window baseline candidate pairs baseline_us candidate_us paired_delta_us lower ratio upper'.split())
    family = 8 * sum(len(list(combinations(arms, 2))) for _, arms in TRIALS.values())
    for trial, (day, arms) in TRIALS.items():
        root = HERE / trial
        key = f'{day:02}-short'
        code = script(day)
        tools = dict(ref['tools'], **{'protocol.py':pt.digest(code)})
        check = {}
        exec(code, check)
        plans, seals = read(root / 'pilot.json'), read(root / 'seals.json')
        pt.require(list(plans) == list(inputs) == list(seals) and len(plans) == 4, 'dataset list')
        nonce = plans['original']['run_id']
        pt.require(nonce not in seen and len(bytes.fromhex(nonce)) == 16, 'run identifier')
        seen.add(nonce)
        rng = Random(72011593)
        with gzip.open(root / 'samples.ndjson.gz', 'rb') as raw:
            for label, p in plans.items():
                cases = {}
                for arm in arms:
                    build = builds[arm][key]
                    cases[arm] = dict(ref['cases'][key], key=arm, exe=build['exe'], build=build, **inputs[label][key])
                expected = dict(ref, run_id=nonce, seed=rng.getrandbits(63), tools=tools, study='development',
                                compiler=None, checks=None, dataset=label, cases=cases, rounds=1024)
                pt.require(p == expected and list(p['cases']) == arms and p['warmups'] == 4
                           and pt.seal(p) == seals[label], 'changed fixture, build or schedule')
                bins = check['verify_samples'](p, events(raw, 1028*len(arms)*2, defaultdict(list)), seals[label])
                for w in pt.WINDOWS:
                    for a, b in combinations(arms, 2):
                        x, y = bins[a, w], bins[b, w]
                        pairs = list(zip(x, y, strict=True))
                        pt.require(len(pairs) == 1024 and all(q>0 and r>0 for q,r in pairs), 'bad observations')
                        ci = interval([r/q for q,r in pairs], family)
                        out.writerow([trial,label,w,a,b,len(pairs),median(x)/1000,median(y)/1000,
                                      median(r-q for q,r in pairs)/1000,*ci])
            pt.require(not raw.read(1), 'extra samples')
    pt.require(len(seen) == len(TRIALS), 'missing trial')

if __name__ == '__main__':
    verify()
