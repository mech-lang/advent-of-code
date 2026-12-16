"""Check every timing event before producing the frozen balanced comparisons."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from functools import lru_cache
import io
from itertools import islice
import json
from math import sqrt
from pathlib import Path
from statistics import median

from balanced_collect import schedules
from balanced_inputs import DAYS
from balanced_study import ROOT, ROOT_DIR, STUDIES, protocol, pt, read, visit_plans
from crosscheck import rank

FAMILY = {**dict.fromkeys(DAYS, 44), 'mazes': 100, 'extra': 48}
JOINT = sum(FAMILY.values())
ARCHIVE = '97b59b17024f638977807d7b592e743be2b5277d3a709cbab8e341660ff13b27'


@lru_cache(None)
def cutoff(n, family):
    # Check the two binomial rank calculations once for each sample size.
    k = rank(n, family)
    lo, _, hi = pt.interval(list(range(n)), family)
    pt.require((lo, hi) == (k - 1, n - k), 'different binomial ranks')
    return k


def interval(values, family):
    k = cutoff(len(values), family)
    ordered = sorted(values)
    return ordered[k-1], median(ordered), ordered[-k]


def estimates(a, b, before):
    n = len(a)
    pt.require(n == len(b) == len(before) and n > 0 and n % 2 == 0, 'missing observation')
    pt.require(all(x != y for x, y in zip(before[::2], before[1::2], strict=True)), 'unbalanced order')
    ratios = [x/y for x, y in zip(a, b, strict=True)]
    left, right = median(a), median(b)
    result = dict(rounds=n, mech_ns=left, peer_ns=right, saved_ns=right-left,
                  median_ratio=left/right, paired_ratio=median(ratios))
    for first, tag in [(True, 'mech_first'), (False, 'peer_first')]:
        positions = [i for i, side in enumerate(before) if side == first]
        result[tag+'_n'] = len(positions)
        for seq, metric in [(a, 'mech_ns'), (b, 'peer_ns'), (ratios, 'paired')]:
            result[tag+'_'+metric] = median(seq[i] for i in positions)
    return result, ratios


def compare(label, series):
    a, b, before = series
    result, values = estimates(a, b, before)
    pt.require(len(values) == (2048 if label in DAYS else 128), 'missing round')
    mirrored = [sqrt(x*y) for x,y in zip(values[::2], values[1::2], strict=True)]
    family = FAMILY[label]
    checks = [('', values, family), ('mirror_', mirrored, family), ('all_', values, JOINT)]
    if label in DAYS:
        for size in (32, 64):
            groups = [median(values[i:i+size]) for i in range(0, len(values), size)]
            checks.append((f'group_{size}_', groups, family))
    for prefix, ratios, divisor in checks:
        low, mid, high = interval(ratios, divisor)
        result[prefix+'low'] = low
        result[prefix+'paired_ratio'] = mid
        result[prefix+'high'] = high
    return result


def counts(rows, prefix=''):
    by_window = defaultdict(list)
    for row in rows:
        by_window[row['case'], row['window']].append(row)
    win = sum(all(r[prefix+'high'] < 1 for r in group) for group in by_window.values())
    loss = sum(any(r[prefix+'low'] > 1 for r in group) for group in by_window.values())
    return win, len(by_window) - win - loss, loss


def csv_bytes(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode('utf-8')


def events(stream, n, order):
    for line in islice(stream, n):
        row = json.loads(line)
        # Reject noncanonical numeric types, unexpected fields and alternate serializations.
        pt.require(pt.canonical(row) + b'\n' == line, 'noncanonical timing record')
        event = row[0]
        pt.require(all(type(event[i]) is int for i in (0, 1, 3)), 'noninteger event position')
        rnd, _, window, pos, key = event
        if rnd >= 0:
            order[key, window].append(pos)
        yield row


def chunks(root, study, archived):
    if archived and study == 'daily':
        for i in range(STUDIES[study][1]):
            yield root/study/f'{i:02}.ndjson'
    else:
        yield root/study/'samples.ndjson'


def observations(root, study, base, fixtures, archived):
    driver = vars(pt) if study == 'daily' else protocol()
    tasks = iter(visit_plans(base, fixtures, study))
    per_file = len(fixtures[study]) * (1 if archived and study == 'daily' else STUDIES[study][1])
    for path in chunks(root, study, archived):
        with path.open('rb') as stream:
            for _ in range(per_file):
                name, label, plan = next(tasks)
                cases = plan['cases']
                n = (plan['warmups'] + plan['rounds']) * len(pt.WINDOWS) * len(cases)
                order = defaultdict(list)
                timed = driver['verify_samples'](plan, events(stream, n, order), pt.seal(plan))
                for key, case in sorted(cases.items()):
                    if case['lang'] == 'Mech':
                        continue
                    day = case['day']
                    mech = f'{day:02}-short'
                    group, unit = (label, str(day)) if study == 'daily' else (study, label)
                    for window in pt.WINDOWS:
                        positions = zip(order[mech, window], order[key, window], strict=True)
                        before = [x < y for x,y in positions]
                        yield (group, unit, window, case['key']), name, (
                            timed[mech, window], timed[key, window], before)
            pt.require(not stream.read(1), 'extra event')
    pt.require(next(tasks, None) is None, 'incomplete visit list')


def analyze(root, base, archived):
    records = defaultdict(lambda: ([], [], []))
    blocks = []
    fixtures = read(root, 'inputs.json')
    for study in STUDIES:
        for tag, name, series in observations(root, study, base, fixtures, archived):
            for dest, values in zip(records[tag], series, strict=True):
                dest.extend(values)
            dataset, unit, window, peer = tag
            block, _ = estimates(*series)
            blocks.append(dict(visit=name, dataset=dataset, case=unit, window=window, peer=peer, **block))
    rows = defaultdict(list)
    for (dataset, unit, window, peer), series in records.items():
        rows[dataset].append(dict(case=unit, window=window, peer=peer, **compare(dataset, series)))
    result = {'passes.csv': csv_bytes(blocks)}
    pt.require(set(rows) == set(FAMILY), 'dataset inventory')
    for dataset, expected in FAMILY.items():
        table = rows[dataset]
        pt.require(len(table) == expected and sum(counts(table)) == (24 if dataset in DAYS else expected),
                   'comparison inventory')
        checks = ['', 'mirror_', 'all_'] + (['group_32_', 'group_64_'] if dataset in DAYS else [])
        print(dataset, {key.rstrip('_') or 'paired': counts(table, key) for key in checks}, flush=True)
        name = f'daily/{dataset}.csv' if dataset in DAYS else f'{dataset}/comparisons.csv'
        result[name] = csv_bytes(table)
    return result


def archive_seal(root):
    files = {str(path.relative_to(root)): pt.file_digest(path) for path in root.rglob('*')
             if path.is_file() and path.suffix not in ('.md', '.svg')}
    return pt.seal(files)


def verify(root, replay=False, save=False):
    if replay:
        pt.require(not root.is_relative_to(ROOT), 'use a separate private replay folder')
    else:
        pt.require(not save and archive_seal(root) == ARCHIVE, 'changed publication')
    base = schedules(root)
    if replay:
        pt.require(base['run_id'] != read(ROOT_DIR, 'plan.json')['run_id'], 'reused published run ID')
    for name, data in analyze(root, base, not replay).items():
        if save:
            (root/name).write_bytes(data)
        pt.require((root/name).read_bytes() == data, f'different estimates in {name}')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=ROOT_DIR)
    parser.add_argument('--replay', action='store_true')
    parser.add_argument('--save', action='store_true', help='write the CSVs of an independent replay')
    args = parser.parse_args()
    verify(args.root.resolve(), args.replay, args.save)
