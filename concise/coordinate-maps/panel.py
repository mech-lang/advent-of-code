"""Reproduce the M1 width panel and verify every record without access to private data."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from math import sqrt
from pathlib import Path
from random import Random
import re
import secrets
import shutil
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from balanced_inputs import baseline
from balanced_report import csv_bytes, estimates, events, interval
from balanced_study import ROOT_DIR, pt
from evidence import check_replay
from field_study import policy, day_protocol, write
from launch_report import check_preflight

REV = dict(before='2b73aed8c4cba55a3af56f956302f53f8154f8b1',
           after='1dac9891edc6ac4b930c1857298bdd291c7eef2e',
           release='e7a33a7b7629dab32670621339d19597a1ddd274')
PINS = dict(before='1abf6c8d5f4be5b4bb89f640e50c0b9dcdba0d247aac970c145d31c0494089a5',
            after='aa3f34fb58cea84e12dadf4860eb4842f1d8ee7d6fdfaa151dd0bb66ee79114e',
            release='8a90d76c08603c9a43a54179e854d7ac0bf29335b56bdeedaf11d73e5e84cc26')
LAYOUTS = '17cabcefe2bd6df587f2aa3e7f7c3b89706ca6b8e3237f8e37c9c3fa5c8a5b1d'
MECH, NIM = '10-short', 'p28'


def shapes():
    pt.require(pt.file_digest(HERE/'layouts.csv') == LAYOUTS, 'layout pins changed')
    with (HERE/'layouts.csv').open() as f:
        return {r['graph']+'-'+r['shape']: r for r in csv.DictReader(f)}


def plans(arm, folder):
    """Replay the reviewer schedule including draws for unused control slots."""
    base = baseline(ROOT_DIR)
    path = folder/'builds.json'
    pt.require(pt.file_digest(path) == PINS[arm], 'wrong build')
    meta = json.loads(path.read_bytes())
    check_replay(folder,meta)
    build = meta['cases'][MECH]
    original = json.loads((ROOT_DIR.parent/'windows/builds.json').read_bytes())['cases'][MECH]
    pt.require(dict(build, exe=original['exe'], prebuilt_host_sha256=original['prebuilt_host_sha256']) == original,
               'source, dependencies, object or build settings changed')
    cases = {MECH:dict(base['cases'][MECH], build=build, exe=build['exe']), NIM:base['cases'][NIM]}
    nonce = (folder/'run_id').read_text().strip()
    pt.require(re.fullmatch('[0-9a-f]{32}', nonce), 'bad run ID')
    tools = dict(base['tools'], **{'protocol.py':pt.digest(day_protocol())})
    settings = dict(base, rounds=32, study='width', revision=REV[arm], run_id=nonce,
                    checks=meta['checks'], compiler=meta['compiler'], tools=tools)
    info = shapes()
    labels = sorted([*info, *('control-'+s for s in ('plain','0','1','2','3','4','6'))])
    rng = Random(76121775)
    for block in range(4):
        rng.shuffle(labels)
        for label in labels:
            seed = rng.getrandbits(63)
            if label in info:
                s = info[label]
                pair = {k:dict(c, input=s['input'], stdout=s['stdout']) for k,c in cases.items()}
                yield f'{block:02}-{label}', dict(settings, block=block, seed=seed, layout=label, cases=pair)


def checked_visits(arm, folder):
    visits = list(plans(arm, folder))
    schedule = json.loads((folder/'schedule.json').read_bytes())
    pins = [(k,pt.seal(p)) for k,p in visits]
    pt.require(len(pins) == 56 and pins == list(schedule.items()), 'unexpected visit or changed plan')
    return visits


def verdict(low, high):
    return 'win' if high < 1 else 'loss' if low > 1 else 'open'


def report(arm, folder, fresh=False):
    namespace = {}
    exec(day_protocol(), namespace)
    groups = defaultdict(lambda: ([], [], []))
    with (folder/'samples.ndjson').open('rb') as timed, (folder/'preflight.ndjson').open('rb') as checks:
        for key, plan in checked_visits(arm, folder):
            pin = pt.seal(plan)
            if not plan['block']:
                check_preflight(checks, plan, pin)
            n = (plan['warmups'] + plan['rounds']) * len(plan['cases']) * len(pt.WINDOWS)
            order = defaultdict(list)
            series = namespace['verify_samples'](plan, events(timed,n,order), pin)
            for window in pt.WINDOWS:
                first = [p == 0 for p in order[MECH, window]]
                data = series[MECH,window], series[NIM,window], first
                estimates(*data)
                for dest, part in zip(groups[plan['layout'], window], data, strict=True):
                    dest.extend(part)
        pt.require(not timed.read(1) and not checks.read(1), 'surplus events')
    rows = []
    info = shapes()
    for (label, window), (mech, nim, first) in sorted(groups.items()):
        pt.require(len(mech)==128 and len(first)==128, 'missing pair')
        _, ratios = estimates(mech,nim,first)
        lo, mid, hi = interval(ratios,28)
        mirrors = [sqrt(x*y) for x,y in zip(ratios[::2],ratios[1::2], strict=True)]
        left, _, right = interval(mirrors,28)
        rows.append(dict(case=label, window=window, expected=info[label]['expected'],
                         mech_ns=median(mech), nim_ns=median(nim), median=mid, low=lo, high=hi,
                         outcome=verdict(lo,hi), pair_low=left, pair_high=right,
                         pair_outcome=verdict(left,right)))
    pt.require(len(rows)==28, 'missing comparisons')
    if fresh:
        with (folder/'results.csv').open('xb') as output:
            output.write(csv_bytes(rows))
    pt.require((folder/'results.csv').read_bytes()==csv_bytes(rows), 'incorrect table')
    print(arm, '28 comparisons, 56 preflights, 8064 events including 896 warmups')
    for key in ('outcome','pair_outcome'):
        print(key,dict(Counter(row[key] for row in rows)))
    return rows


def stage(arm, work, build, trial, private, nonce):
    """The private trial supplies the pinned meter and peer. No solutions in the archive."""
    folder = work/'results'
    scratch = work/'staging'
    pt.require(work.is_relative_to('/private/tmp') and not work.exists(), 'need a new private location')
    pt.require(pt.file_digest(build/'builds.json')==PINS[arm], 'build inventory')
    pt.require(nonce not in [(HERE/v/'run_id').read_text().strip() for v in REV], 'published run ID')
    work.mkdir(mode=0o700)
    folder.mkdir()
    scratch.mkdir(mode=0o700)
    policy(scratch)
    (folder/'run_id').write_text(nonce+'\n')
    for name in ('builds.json','checks.txt'):
        shutil.copyfile(build/name, folder/name)
    schedule = {}
    info = shapes()
    raw = (ROOT_DIR.parent/'field_preflight.py').read_bytes()
    pt.require(raw.count(b'== 34')==1,'preflight changed')
    for key, plan in plans(arm,folder):
        spec = info[plan['layout']]
        root = scratch/key
        (root/'answers').mkdir(parents=True)
        (root/'input').mkdir()
        if spec['graph']=='original':
            src = private/'daily/original'
            data, ans = (src/'input/10').read_bytes(), (src/'answers'/MECH).read_bytes()
        else:
            src = private/'extra/wilson-9318045225968458554'
            data, ans = (src/'input').read_bytes(), (src/'answer').read_bytes()
        pads = [int(spec.get(f'extra{i}',0)) for i in range(1,6)]
        body = data.rstrip(b'\n')
        padded = b'\n\n'.join(b'\n'.join(line+b'#'*n for line in region.split(b'\n'))
                               for region,n in zip(body.split(b'\n\n'),pads,strict=True)) + data[len(body):]
        pt.require(pt.digest(padded)==spec['input'] and pt.digest(ans)==spec['stdout'],'fixture changed')
        (root/'input/10').write_bytes(padded)
        for name, case in plan['cases'].items():
            (root/'answers'/name).write_bytes(ans)
            if name==MECH:
                (root/name).mkdir()
                shutil.copy(build/name/'solver',root/name/'solver')
            else:
                shutil.copytree(trial/name, root/name, symlinks=True)
            pt.require(pt.file_digest(root/name/'solver')==case['exe'],'wrong image')
        for file,h in plan['tools'].items():
            (root/file).write_bytes(day_protocol() if file=='protocol.py' else (trial/file).read_bytes())
            pt.require(pt.file_digest(root/file)==h, 'changed collector')
        if not plan['block']:
            (root/'preflight.py').write_bytes(raw.replace(b'== 34', b'== 2'))
        write(root/'plan.json',plan)
        schedule[key]=pt.seal(plan)
    write(folder/'schedule.json',schedule)
    return folder, scratch


def run(arm, work, build, trial, private):
    folder,scratch = stage(arm,work,build,trial,private,secrets.token_hex(16))
    visits = checked_visits(arm,folder)
    for phase, script in [('preflight','preflight.py'),('samples','collect.py')]:
        with (folder/(phase+'.ndjson')).open('xb') as output:
            for key,plan in visits:
                if phase=='preflight' and plan['block']:
                    continue
                subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,
                                '-B',script,pt.seal(plan)],cwd=scratch/key,stdout=output,check=True)
    report(arm,folder,True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',choices=REV)
    for arg in ('work','build','trial','private'):
        ap.add_argument('--'+arg,type=Path)
    args = ap.parse_args()
    if args.run:
        run(args.run,*(getattr(args,k).resolve() for k in ('work','build','trial','private')))
    else:
        for arm in REV:
            report(arm,HERE/arm)
