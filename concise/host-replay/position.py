"""Diagnostic position controls on original data. Separate from the 34-image score."""
from argparse import ArgumentParser
from collections import defaultdict, Counter
from itertools import product
from pathlib import Path
from random import Random
import re
import secrets
import shutil
from statistics import median
import subprocess
import sys

import daily_panel as daily
from balanced_report import csv_bytes, estimates, events, interval
from balanced_study import ROOT_DIR, pt
from field_study import policy, write
from launch_report import check_preflight
from window_study import GROUP_WINDOWS

C_SLOTS = {1: 'p01', 2: 'p04', 5: 'p14', 8: 'p24'}
ARMS = ('cross', 'Mech-self', 'C-self')
MODES = ('mixed', 'grouped')
FAMILY = len(C_SLOTS) * len(ARMS) * len(MODES) * 2 * 2


def protocol(mode):
    code = (ROOT_DIR.parents[1]/'benchmarks/post-advent/qualification/protocol.py').read_bytes()
    old = b'set(groups) == set(range(1, 13))'
    pt.require(code.count(old) == 1, 'protocol changed')
    source = code.replace(old, b'set(groups) == {1, 2, 5, 8}')
    return source + (GROUP_WINDOWS if mode == 'grouped' else b'')


def visits(out):
    # Reconstruct the baseline from signed-off digests, including every answer
    # adapter. Keep the original population within each of these four days.
    source = [p for _, p in daily.visits(daily.HERE) if p['dataset'] == 'original']
    nonce = (out/'run_id').read_text().strip()
    pt.require(re.fullmatch('[0-9a-f]{32}', nonce) and nonce != source[0]['run_id'], 'bad run ID')
    rng = Random(2026121907)
    for block, plan in enumerate(source[:4]):
        choices = list(product(MODES, ARMS))
        rng.shuffle(choices)
        for mode, arm in choices:
            origins = {k: k for k, c in plan['cases'].items() if c['day'] in C_SLOTS}
            for day, peer in C_SLOTS.items():
                mech = f'{day:02}-short'
                if arm == 'Mech-self':
                    origins[peer] = mech
                if arm == 'C-self':
                    origins[mech] = peer
            cases = {}
            for slot, name in origins.items():
                original = plan['cases'][name]
                cases[slot] = dict(original, source_slot=name, key=original['key'] + '@' + slot)
            pt.require(len(cases) == 11 and plan['block'] == block, 'slot count or order')
            tools = dict(plan['tools'], **{'protocol.py': pt.digest(protocol(mode))})
            yield f'{block:02}-{mode}-{arm}', dict(plan, cases=cases, tools=tools, run_id=nonce,
                                                    study='position', arm=arm, mode=mode, rounds=128)


def stage(work, build, trial, private):
    pt.require(work.is_relative_to('/private/tmp') and not work.exists(), 'fresh private work directory')
    work.mkdir(mode=0o700)
    out, staging = work/'results', work/'private'
    out.mkdir()
    staging.mkdir()
    policy(staging)
    (out/'run_id').write_text(secrets.token_hex(16)+'\n')
    source = private/'daily/original'
    locked = {}
    for name, plan in visits(out):
        case = staging/name
        (case/'input').mkdir(parents=True)
        (case/'answers').mkdir()
        for d in C_SLOTS:
            shutil.copyfile(source/'input'/str(d), case/'input'/str(d))
        for slot, record in plan['cases'].items():
            k = record['source_slot']
            shutil.copyfile(source/'answers'/k, case/'answers'/slot)
            if record['lang'] == 'Mech':
                (case/slot).mkdir()
                shutil.copy(build/k/'solver', case/slot/'solver')
            else:
                shutil.copytree(trial/k, case/slot, symlinks=True)
            for file, field in ((case/slot/'solver', 'exe'), (case/'answers'/slot, 'stdout'),
                                (case/'input'/str(record['day']), 'input')):
                pt.require(pt.file_digest(file) == record[field], 'changed '+field)
        for k, digest in plan['tools'].items():
            data = protocol(plan['mode']) if k == 'protocol.py' else (trial/k).read_bytes()
            pt.require(pt.digest(data) == digest, 'changed collector')
            (case/k).write_bytes(data)
        if not plan['block']:
            pre = (ROOT_DIR.parent/'field_preflight.py').read_bytes()
            pt.require(pre.count(b'== 34') == 1, 'preflight guard')
            (case/'preflight.py').write_bytes(pre.replace(b'== 34', b'== 11'))
        write(case/'plan.json', plan)
        locked[name] = pt.seal(plan)
    write(out/'schedule.json', locked)


def schedule(out):
    plans = list(visits(out))
    expected = [(n, pt.seal(p)) for n, p in plans]
    pt.require(len(plans) == 24 and expected == list(daily.read(out/'schedule.json').items()), 'schedule drift')
    return plans


def collect(work):
    out = work/'results'
    plans = schedule(out)
    for phase, script in [('preflight', 'preflight.py'), ('samples', 'collect.py')]:
        with (out/(phase+'.ndjson')).open('xb') as f:
            for name, p in plans:
                if phase == 'preflight' and p['block']:
                    continue
                print(phase, name, flush=True)
                subprocess.run(['/usr/bin/sandbox-exec', '-f', '../case.sb', sys.executable,
                                '-B', script, pt.seal(p)], cwd=work/'private'/name, stdout=f, check=True)
    report(out, save=True)


def samples(out):
    bins = defaultdict(lambda: ([], [], []))
    verify = {}
    for mode in MODES:
        ns = {}
        exec(protocol(mode), ns)
        verify[mode] = ns['verify_samples']
    with (out/'preflight.ndjson').open('rb') as pre, (out/'samples.ndjson').open('rb') as raw:
        total = 0
        for _, plan in schedule(out):
            pin = pt.seal(plan)
            if not plan['block']:
                check_preflight(pre, plan, pin)
            count = (plan['rounds'] + plan['warmups']) * len(plan['cases']) * 2
            total += count
            order = defaultdict(list)
            data = verify[plan['mode']](plan, events(raw, count, order), pin)
            for day, peer in C_SLOTS.items():
                left = f'{day:02}-short'
                for window in pt.WINDOWS:
                    flags = [a < b for a, b in zip(order[left, window], order[peer, window], strict=True)]
                    series = data[left, window], data[peer, window], flags
                    estimates(*series)
                    key = day, window, plan['mode'], plan['arm']
                    for dest, src in zip(bins[key], series, strict=True):
                        dest.extend(src)
        pt.require(total == 69696 and not pre.read(1) and not raw.read(1), 'record inventory')
    return bins


def report(out, save=False):
    rows = []
    for (d, w, mode, arm), (a, b, first) in sorted(samples(out).items()):
        for left_first in (True, False):
            pairs = [(x, y) for x, y, f in zip(a, b, first, strict=True) if f == left_first]
            pt.require(len(pairs) == 256, 'order imbalance')
            ratios = [x/y for x, y in pairs]
            lo, mid, hi = interval(ratios, FAMILY)
            gl, gm, gh = interval([median(ratios[i:i+8]) for i in range(0, 256, 8)], FAMILY)
            if arm == 'cross':
                result = 'left' if max(hi, gh) < 1 else 'right' if min(lo, gl) > 1 else 'open'
            elif max(hi, gh) < 1/1.005 or min(lo, gl) > 1.005:
                result = 'outside'
            elif min(lo, gl) > 1/1.005 and max(hi, gh) < 1.005:
                result = 'inside'
            else:
                result = 'open'
            rows.append(dict(day=d, window=w, mode=mode, arm=arm, left_first=left_first,
                             left_ns=median(x for x, _ in pairs), right_ns=median(y for _, y in pairs),
                             difference_ns=median(x-y for x, y in pairs), low=lo, paired=mid, high=hi,
                             group_low=gl, group_paired=gm, group_high=gh, diagnosis=result))
    pt.require(len(rows) == FAMILY == 96, 'incomplete comparisons')
    data = csv_bytes(rows)
    if save:
        with (out/'positions.csv').open('xb') as f:
            f.write(data)
    pt.require(data == (out/'positions.csv').read_bytes(), 'position summary mismatch')
    for mode, window in product(MODES, pt.WINDOWS):
        print(mode, window, dict(Counter(r['diagnosis'] for r in rows if r['mode'] == mode
                                        and r['window'] == window)))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, nargs=4, metavar=('WORK', 'BUILD', 'TRIAL', 'PRIVATE'))
    parser.add_argument('--collect', type=Path)
    args = parser.parse_args()
    if args.stage:
        stage(*(p.resolve() for p in args.stage))
    elif args.collect:
        collect(args.collect.resolve())
    else:
        report(daily.HERE/'position')
