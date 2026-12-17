"""Verify native launch records against the fixed schedules before comparing either order."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
from statistics import median

from balanced_report import csv_bytes, estimates, events, interval
from launch_study import ARCHIVE, ARMS, BLOCKS, KEY, PEER, ROUNDS, plans, pt, script

SAVED = '6d1b4b92a678fe15bf03122cfa27ecb33c6108241103d01ddbbd89f699730777'
FAMILY = 32


def seal_run(root):
    files = ('builds.json', 'checks.txt', 'run_id', 'preflight.ndjson', 'samples.ndjson')
    return pt.seal({f: pt.file_digest(root/f) for f in files})


def check_preflight(stream, plan, pin):
    for key, case in sorted(plan['cases'].items()):
        for window in pt.WINDOWS:
            row = dict(key=key, window=window, case=pt.seal(case), plan=pin,
                       output=case['stdout'], ok=True)
            pt.require(pt.seal(json.loads(stream.readline())) == pt.seal(row), 'unexpected preflight')


def visit(stream, plan, verify):
    n = (plan['rounds'] + plan['warmups']) * len(plan['cases']) * len(pt.WINDOWS)
    order = defaultdict(list)
    results = verify(plan, events(stream, n, order), pt.seal(plan))
    for window in pt.WINDOWS:
        first = [i == 0 for i in order[KEY, window]]
        a, b = results[KEY, window], results[PEER, window]
        # Check balance over consecutive pairs, including each grouping boundary.
        _, ratios = estimates(a, b, first)
        for pos, label in ((True, 'Mech'), (False, 'C')):
            chosen = [i for i, is_first in enumerate(first) if pos == is_first]
            pt.require(len(chosen) == ROUNDS // 2, 'order imbalance')
            yield window, label, [(a[i], b[i], ratios[i]) for i in chosen]


def summarize(values):
    a, b, ratios = zip(*values, strict=True)
    return dict(pairs=len(a), mech_ns=median(a), c_ns=median(b), ratio=median(ratios))


def limits(values, family, prefix=''):
    lo, mid, hi = interval(values, family)
    outcome = 'win' if hi < 1 else 'loss' if lo > 1 else 'open'
    return {prefix + k: v for k, v in dict(low=lo, estimate=mid, high=hi, outcome=outcome).items()}


def score(values):
    pt.require(len(values) == BLOCKS * ROUNDS // 2, 'incomplete order split')
    ratios = [row[2] for row in values]
    # Every 64 consecutive rounds contain 32 observations in this order.
    grouped = [median(ratios[i:i+32]) for i in range(0, len(ratios), 32)]
    return dict(**summarize(values), **limits(ratios, FAMILY), **limits(grouped, FAMILY, 'block_'))


def report(root):
    schedule = plans(root)
    ns = {}
    exec(script(8), ns)
    all_rows = defaultdict(list)
    visits = []
    matched = defaultdict(dict)
    with (root/'samples.ndjson').open('rb') as stream, (root/'preflight.ndjson').open('rb') as checks:
        for name, plan in schedule:
            if not plan['block']:
                check_preflight(checks, plan, pt.seal(plan))
            arm, case, block = plan['study'], plan['layout'], plan['block']
            for window, order, values in visit(stream, plan, ns['verify_samples']):
                all_rows[arm, case, window, order].extend(values)
                entry = summarize(values)
                visits.append(dict(visit=name, pass_number=block, host=arm, case=case, window=window,
                                   first=order, **entry))
                matched[case, window, order, block][arm] = entry['ratio']
        pt.require(not stream.read(1) and not checks.read(1), 'unexpected trailing records')
    pt.require(len(all_rows) == FAMILY and len(visits) == FAMILY * BLOCKS, 'incomplete study')
    rows = [dict(host=arm, case=case, window=window, first=order, **score(values))
            for (arm, case, window, order), values in sorted(all_rows.items())]
    changes = []
    for arm, case, window, first in sorted(all_rows):
        if arm != 'after':
            continue
        ratios = []
        for block in range(BLOCKS):
            pair = matched[case, window, first, block]
            pt.require(set(pair) == set(ARMS), 'incomplete matched visits')
            ratios.append(pair['after'] / pair['before'])
        changes.append(dict(case=case, window=window, first=first, visits=BLOCKS,
                            lower=sum(x < 1 for x in ratios), **limits(ratios, FAMILY // 2)))
    return {'comparisons.csv': rows, 'visits.csv': visits, 'changes.csv': changes}


def main(root, save):
    if root == ARCHIVE:
        pt.require(not save and seal_run(root) == SAVED, 'changed archive')
    tables = report(root)
    for file, data in tables.items():
        raw = csv_bytes(data)
        if save:
            (root/file).write_bytes(raw)
        elif root == ARCHIVE:
            pt.require((root/file).read_bytes() == raw, 'stale ' + file)
    print('Verified', seal_run(root))
    for row in tables['comparisons.csv']:
        print(row['host'], row['case'], row['window'], row['first'], row['outcome'],
              *(round(row[c], 6) for c in ['low', 'estimate', 'high']), row['block_outcome'])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=lambda p: Path(p).resolve(), default=ARCHIVE)
    parser.add_argument('--save', action='store_true', help='Write tables to private replay directory')
    args = parser.parse_args()
    main(args.replay, args.save)
