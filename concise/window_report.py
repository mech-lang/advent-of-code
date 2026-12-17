"""Validate the matched process stream and report every order without adjusting times."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from balanced_report import csv_bytes
from launch_report import check_preflight, limits, visit
from window_study import ARCHIVE, CONTROLS, KEY, MODES, PEER, plans, previous, protocol, pt, run_id, separate_folder

RAW = tuple(f'samples-{i}.ndjson' for i in range(4))
PIN = 'ae88be89c926bc2bd3f59aaee6a104a7ebd029c9039eb95dadface4fed536bfe'


def schedules():
    result = {}
    for mode in MODES:
        ns = {}
        exec(protocol({'mode': mode}), ns)
        result[mode] = (ns['schedule'], ns['verify_samples'])
    return result


def records(root):
    if root != ARCHIVE:
        with (root/'samples.ndjson').open('rb') as stream:
            yield from stream
        return
    # Four consecutive passes per file. No headers or reserialization.
    for name in RAW:
        with (root/name).open('rb') as stream:
            count = 0
            for line in stream:
                count += 1
                yield line
            pt.require(count == 83200, 'incomplete sample shard')


def seal(root):
    pins = {name: pt.file_digest(root/name) for name in
            ('checks.txt', 'builds.json', 'run_id', 'preflight.ndjson')}
    digest = sha256()
    for line in records(root):
        digest.update(line)
    return pt.seal(dict(pins, samples=digest.hexdigest()))


def predecessors(plan, schedule):
    """Include the final warmup in the history. Its time is never counted."""
    history = defaultdict(list)
    prior = None
    for rnd, _, window, position, key in schedule(plan):
        if rnd >= 0 and position == 0 and window == 'launch':
            pt.require(prior in pt.WINDOWS, 'missing predecessor')
            history[key].append(prior)
        prior = window
    return history


def describe(rows):
    a, b, ratio = zip(*rows, strict=True)
    return dict(pairs=len(rows), left_ns=median(a), right_ns=median(b),
                median_delta_ns=median(x-y for x, y in zip(a, b, strict=True)), ratio=median(ratio))


def compare(rows, family):
    pt.require(len(rows) == 2048, 'incomplete order split')
    ratios = [row[2] for row in rows]
    grouped = [median(ratios[i:i+32]) for i in range(0, len(ratios), 32)]
    return dict(**describe(rows), **limits(ratios, family),
                **limits(grouped, family, 'block_'), **limits(ratios, 80, 'joint_'))


def check(root):
    program = schedules()
    totals, by_prior, matched = defaultdict(list), defaultdict(list), defaultdict(dict)
    visits = []
    samples = records(root)
    with (root/'preflight.ndjson').open('rb') as preflight:
        for name, plan in plans(root):
            block = plan['block']
            mode, arm, case = plan['mode'], plan['study'], plan['layout']
            if not block:
                check_preflight(preflight, plan, pt.seal(plan))
            schedule, verify = program[mode]
            prior = predecessors(plan, schedule)
            for window, order, rows in visit(samples, plan, verify):
                left_first = order == 'Mech'
                first = ('left' if left_first else 'right') if arm in CONTROLS else order
                key = mode, arm, case, window, first
                totals[key].extend(rows)
                stats = describe(rows)
                visits.append(dict(visit=name, block=block, mode=mode, host=arm, case=case,
                                   window=window, first=first, **stats))
                if arm not in CONTROLS:
                    pair = matched[mode, case, window, first, block]
                    pt.require(arm not in pair, 'duplicate matched visit')
                    pair[arm] = stats['ratio']
                if window == 'launch':
                    for pred, row in zip(prior[KEY if left_first else PEER], rows, strict=True):
                        by_prior[key, pred].append(row)
        pt.require(not preflight.read(1) and next(samples, None) is None, 'trailing records')
    pt.require(len(visits) == 1280 and len(totals) == 80, 'incomplete study')
    cells, controls, changes, history = [], [], [], []
    for key, rows in sorted(totals.items()):
        mode, arm, case, window, first = key
        fields = dict(mode=mode, host=arm, case=case, window=window, first=first)
        if arm in CONTROLS:
            controls.append(dict(**fields, **compare(rows, 16)))
        else:
            cells.append(dict(**fields, **compare(rows, 32)))
        if arm == 'after':
            pairs = [matched[mode, case, window, first, i] for i in range(previous.BLOCKS)]
            pt.require(all(set(pair) == {'before', 'after'} for pair in pairs), 'unpaired host')
            delta = [p['after']/p['before'] for p in pairs]
            changes.append(dict(mode=mode, case=case, window=window, first=first,
                                visits=len(delta), lower=sum(x < 1 for x in delta), **limits(delta, 32)))
        if window == 'launch':
            for pred in pt.WINDOWS:
                values = by_prior[key, pred]
                if values:
                    history.append(dict(**fields, preceding_window=pred, **describe(values)))
    pt.require(len(cells) == 64 and len(controls) == 16 and len(changes) == 32, 'missing comparisons')
    return {'comparisons.csv': cells, 'controls.csv': controls, 'changes.csv': changes,
            'predecessors.csv': history, 'visits.csv': visits}


def report(root, save):
    run_id(root)  # Reject a copied publication before opening the timing stream.
    pin = seal(root)
    if root == ARCHIVE:
        pt.require(not save and pin == PIN, 'changed archive or attempt to overwrite')
    tables = check(root)
    for name, rows in tables.items():
        raw = csv_bytes(rows)
        if root == ARCHIVE:
            pt.require((root/name).read_bytes() == raw, 'stale ' + name)
        elif save:
            # A linked CSV in a replay directory must never redirect a
            # write into the published evidence.
            with NamedTemporaryFile(dir=root, delete=False) as tmp:
                tmp.write(raw)
            Path(tmp.name).replace(root/name)
    print('Verified', pin)
    for mode in MODES:
        for arm in previous.ARMS:
            for window in pt.WINDOWS:
                results = [row for row in tables['comparisons.csv']
                           if (row['mode'], row['host'], row['window']) == (mode, arm, window)]
                print(mode, arm, window, *(dict(Counter(r[k+'outcome'] for r in results))
                                            for k in ('', 'block_', 'joint_')))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=lambda p: Path(p).resolve())
    parser.add_argument('--save', action='store_true', help='Write tables to a fresh private replay directory')
    args = parser.parse_args()
    if args.replay is not None:
        separate_folder(args.replay)
    report(args.replay or ARCHIVE, args.save)
