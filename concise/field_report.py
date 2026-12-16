"""Offline checks of every case, event and interval in the frozen field study."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import io
from itertools import islice
import json
from math import sqrt
from pathlib import Path
from statistics import median

from field_study import (AFTER, BLOCKS, HOME, PEER, ROUNDS, WARMUPS,
                         maze_keys, original, protocol, pt, read, replay_plan, schedule, with_changes)

FAMILY = 44 + 44 + 100
PINS = {
    'original': '7227c386ac02599fc3f19547fc4848a7832320f83bb75262c7357693e66a07f3',
    'alternate-plan': 'd5734b8a6bcb372e71c3af7f751a57da09ece9c30a2b960d43016ca1127986b9',
    'preflight': '66fad447c1420dceaead9d5c4ffb7d822a19d54c8e3e75db9fe46a8da6c7bb53',
    'changed': '63d68fac60f56c300282f7931b71badd2962d08a406092f18cf574787b8004be',
    'mazes/inputs.json': 'bb76017c746a2f110278942a3cd06d0189d2acb23ec43d27d2bbc67fb82e82e7',
    'mazes/schedule.json': '551689a9e44c206004cbe63d65b8e6ef4d7b96f8c38c3c4e90f0c83a0ff68610',
    'mazes/samples.ndjson': '6de62d76433a50a2b8a1bee63b9ca1b1bf4af76866c40cb32e079886a95cacd8',
}


def sealed(path, name):
    if PINS:
        pt.require(pt.file_digest(path) == PINS[name], 'changed ' + name)


def quantiles(values, family):
    # Verify both directions against an independent integer recurrence.
    from crosscheck import rank
    bounds = pt.interval(values, family)
    k = rank(len(values), family)
    ordered = sorted(values)
    pt.require(bounds == [ordered[k-1], median(ordered), ordered[-k]], 'interval rank mismatch')
    return bounds


def preflight(directory, plan):
    path = directory/'preflight.ndjson'
    pending = {(key, w) for key in plan['cases'] for w in pt.WINDOWS}
    with path.open() as lines:
        for raw in lines:
            row = json.loads(raw)
            key, window = row['key'], row['window']
            case = plan['cases'][key]
            pt.require(row == dict(key=key, window=window, plan=pt.seal(plan), case=pt.seal(case),
                                   output=case['stdout'], ok=True), f'failed preflight {key}')
            pending.remove((key, window))
    pt.require(not pending, 'missing preflight')


def full_days(directory, base, changed):
    plan = read(directory, 'plan.json')
    name = 'changed' if changed else 'original'
    pin = (directory/'pin').read_text().strip()
    pt.require(pt.seal(plan) == pin, 'plan changed')
    if changed:
        digests = {k: {f: c[f] for f in ('input', 'stdout')} for k, c in plan['cases'].items()}
        pt.require(plan == with_changes(base, digests), 'another program, order or parameter')
        sealed(directory/'plan.json', 'alternate-plan')
        preflight(directory, plan)
        sealed(directory/'preflight.ndjson', 'preflight')
    path = directory/'samples.ndjson'
    sealed(path, name)
    with path.open() as stream:
        measured = pt.verify_samples(plan, map(json.loads, stream), pin)
    for code, c in sorted(plan['cases'].items()):
        if c['lang'] == 'Mech':
            continue
        d = c['day']
        for w in pt.WINDOWS:
            yield str(d), w, c['key'], measured[f'{d:02}-short', w], measured[code, w]


def mazes(directory, base):
    inputs = read(directory, 'inputs.json')
    tasks = read(directory, 'schedule.json')
    for k in ('inputs.json', 'schedule.json', 'samples.ndjson'):
        sealed(directory/k, 'mazes/' + k)
    expected = list(schedule(base, inputs))
    pt.require(list(tasks.items()) == [(k, pt.seal(p)) for k, _, p in expected], 'schedule mismatch')
    verify = protocol()['verify_samples']
    merged = defaultdict(list)
    n = (ROUNDS + WARMUPS) * 2 * len(pt.WINDOWS)
    with (directory/'samples.ndjson').open() as rows:
        for key, label, plan in expected:
            obs = verify(plan, map(json.loads, islice(rows, n)), tasks[key])
            for w in pt.WINDOWS:
                for code in (AFTER, PEER):
                    merged[label, w, code].extend(obs[code, w])
        pt.require(not rows.read(1), 'extra measurement')
    for label in maze_keys():
        for w in pt.WINDOWS:
            a, b = (merged[label, w, k] for k in (AFTER, PEER))
            pt.require(len(a) == len(b) == BLOCKS * ROUNDS, 'missing measurements')
            yield label, w, base['cases'][PEER]['key'], a, b


def compare(name, observations):
    family = 100 if name == 'mazes' else 44
    result = io.StringIO()
    out = csv.writer(result, lineterminator='\n')
    columns = ['case', 'window', 'peer', 'mech_ns', 'peer_ns', 'median_ratio',
               'low', 'paired_ratio', 'high', 'mirror_low', 'mirror_paired', 'mirror_high',
               'all_low', 'all_paired', 'all_high']
    if name == 'original':
        columns += [f'group_{n}_{k}' for n in (32, 64) for k in ('low', 'paired', 'high')]
    out.writerow(columns)
    seen = set()
    for key, window, peer, a, b in observations:
        tag = (key, window, peer)
        pt.require(tag not in seen and len(a) == len(b) and len(a) % 2 == 0, 'unpaired observation')
        seen.add(tag)
        ratios = [x/y for x, y in zip(a, b, strict=True)]
        mirrors = [sqrt(x*y) for x, y in zip(ratios[::2], ratios[1::2], strict=True)]
        row = [*tag, median(a), median(b), median(a)/median(b),
               *quantiles(ratios, family), *quantiles(mirrors, family), *quantiles(ratios, FAMILY)]
        if name == 'original':
            for n in (32, 64):
                pt.require(len(ratios) == 2048, 'unexpected sample size')
                blocks = [median(ratios[i:i+n]) for i in range(0, len(ratios), n)]
                row.extend(quantiles(blocks, family))
        out.writerow(row)
    pt.require(len(seen) == family, 'missing comparisons')
    return result.getvalue()


def summary(table):
    groups = defaultdict(list)
    for r in csv.DictReader(io.StringIO(table)):
        groups[r['case'], r['window']].append(r)
    counts = {}
    for col in ('median_ratio', 'high', 'mirror_high', 'all_high', 'group_32_high', 'group_64_high'):
        if col in next(iter(groups.values()))[0]:
            counts[col] = sum(all(float(r[col]) < 1 for r in rows) for rows in groups.values())
    losses = sum(any(float(r['low']) > 1 for r in rows) for rows in groups.values())
    return dict(windows=len(groups), **counts, clear_peer=losses)


def verify(root, save=False, new=False):
    if new:
        pt.require(not root.is_relative_to(ROOT_DIR), 'use separate private trial directories')
        base = replay_plan(root/'original')
    else:
        base = original(root/'original')
    studies = {'original': full_days(root/'original', base, False),
               'changed': full_days(root/'changed', base, True),
               'mazes': mazes(root/'mazes', base)}
    for name, observations in studies.items():
        result = compare(name, observations)
        path = root/name/'comparisons.csv'
        if save:
            pt.require(not root.is_relative_to(ROOT_DIR), 'save only to scratch space')
            path.write_text(result)
        pt.require(path.read_text() == result, 'changed ' + name + ' summary')
        print(name, summary(result))


ROOT_DIR = HOME.parent.parent
if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=lambda s: Path(s).resolve(), nargs='?', default=HOME)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--replay', action='store_true', help='process a separate run with a new run ID')
    args = parser.parse_args()
    if args.replay:
        PINS = {}
    verify(args.root, args.save, args.replay)
