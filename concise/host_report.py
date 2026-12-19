"""Validate the four host builds, estimate individual edits and qualify their controls."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from math import sqrt
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from balanced_report import csv_bytes
from host_study import ARCHIVE, PRIMARY, SCHEMES, VARIANTS, pt, read, schedule, separate_folder
from launch_report import check_preflight, limits, visit
from window_report import describe, schedules

PIN = 'ee707b52c8c4dde36c38d30b4c59b4fca83e0a17bfdb59794497d1f2d17fb827'
BOUND = 1.005
PASSES = 16
ROWS_PER_PASS = 72 * 260 * 4


def records(root, digest):
    sources = [root/f'pass-{i:02}.ndjson.gz' for i in range(PASSES)] if root == ARCHIVE else [root/'samples.ndjson']
    for path in sources:
        opener = gzip.open if root == ARCHIVE else open
        count = 0
        with opener(path, 'rb') as stream:
            for line in stream:
                count += 1
                digest.update(line)
                yield line
        expected = ROWS_PER_PASS if root == ARCHIVE else ROWS_PER_PASS * PASSES
        pt.require(count == expected, 'missing or extra records')


def tolerance(row):
    # Clearance is an equivalence test. Failing to detect an effect is insufficient.
    intervals = [(row[k+'low'], row[k+'high']) for k in ('', 'group_')]
    if all(1/BOUND <= low and high <= BOUND for low, high in intervals):
        return 'inside'
    if all(high < 1/BOUND for _, high in intervals) or all(low > BOUND for low, _ in intervals):
        return 'outside'
    return 'unresolved'


def summarize(values, family):
    pt.require(len(values) == 2048, 'incomplete order split')
    ratios = [p[2] for p in values]
    groups = [median(ratios[i:i+32]) for i in range(0, 2048, 32)]
    passes = [median(ratios[i:i+128]) for i in range(0, 2048, 128)]
    return dict(**describe(values), **limits(ratios, family),
                **limits(groups, family, 'group_'), **limits(passes, family, 'visit_'))


def contrasts(x):
    n, l, a, b = (x[arm] for arm in VARIANTS)
    return dict(newline=sqrt((l/n)*(b/a)), allocator=sqrt((a/n)*(b/l)),
                interaction=b*n/(a*l), combined=b/n,
                newline_alone=l/n, newline_with_allocator=b/a,
                allocator_alone=a/n, allocator_with_newline=b/l)


def qualify(states, names):
    labels = [states[name, first] for name in names for first in ('left', 'right')]
    if 'outside' in labels:
        return 'outside'
    return 'inside' if all(s == 'inside' for s in labels) else 'unresolved'


def compute(groups, matched):
    comparisons, controls, effects, passes = [], [], [], []
    for (mode, label, window), group in sorted(groups.items()):
        k = dict(mode=mode, case=label, window=window)
        states = {}
        for program in SCHEMES:
            for first in ('left', 'right'):
                result = summarize(group[program+'-self', first], 160)
                state = tolerance(result)
                states[program, first] = state
                controls.append(dict(**k, program=program, first=first, **result, bias=state))
        for first in ('Mech', 'C'):
            for arm in VARIANTS:
                result = summarize(group[arm, first], 128)
                state = qualify(states, (arm, 'C'))
                decision = result['outcome'] if state == 'inside' else 'unqualified'
                comparisons.append(dict(**k, variant=arm, first=first, **result,
                                        controls=state, decision=decision))
            per_pass = []
            for block in range(PASSES):
                observed = matched[mode, label, window, first, block]
                pt.require(set(observed) == set(VARIANTS), 'unmatched variants')
                values = contrasts(observed)
                per_pass.append(values)
                passes.append(dict(**k, first=first, block=block,
                                   **{arm+'_vs_C':observed[arm] for arm in VARIANTS}, **values))
            for effect in ('newline', 'allocator', 'interaction', 'combined'):
                values = [row[effect] for row in per_pass]
                result = limits(values, 128)
                state = qualify(states, SCHEMES)
                decision = result['outcome'] if state == 'inside' else 'unqualified'
                effects.append(dict(**k, first=first, effect=effect, passes=PASSES,
                                    **result, controls=state, decision=decision))
    pt.require(tuple(map(len, (comparisons, controls, effects, passes))) == (128, 160, 128, 512),
               'incomplete comparison family')
    return {'comparisons.csv':comparisons, 'controls.csv':controls,
            'effects.csv':effects, 'contrasts.csv':passes}


def check(root, worker_pin=PRIMARY, challenge=None):
    visits = schedule(root, worker_pin, challenge)
    programs = schedules()
    groups, matched = defaultdict(lambda:defaultdict(list)), defaultdict(dict)
    digest = sha256()
    sample_stream = records(root, digest)
    visit_rows = []
    with (root/'preflight.ndjson').open('rb') as preflight:
        for name, _, plan in visits:
            mode, block, study, label = (plan[k] for k in ('mode', 'block', 'study', 'layout'))
            if block == 0:
                check_preflight(preflight, plan, pt.seal(plan))
            for window, first, values in visit(sample_stream, plan, programs[mode][1]):
                if study.endswith('-self'):
                    first = 'left' if first == 'Mech' else 'right'
                else:
                    pair = matched[mode, label, window, first, block]
                    pt.require(study not in pair, 'duplicate arm')
                    pair[study] = median(row[2] for row in values)
                groups[mode, label, window][study, first].extend(values)
                visit_rows.append(dict(visit=name, block=block, mode=mode, case=label, study=study,
                                       window=window, first=first, **describe(values)))
        pt.require(not preflight.read(1) and next(sample_stream, None) is None, 'trailing data')
    # The precommitted manifest is indented for review. Hash its canonical
    # JSON just as the schedule does, then bind the exact event bytes.
    pins = {name: pt.seal(read(root, name)) for name in ('worker.json', 'variants.json')}
    pins.update({name: pt.file_digest(root/name) for name in ('run_id', 'preflight.ndjson')})
    seal = pt.seal(dict(pins, samples=digest.hexdigest()))
    if root == ARCHIVE:
        pt.require(seal == PIN, 'changed publication')
    pt.require(len(visit_rows) == 4608 and len(matched) == 512, 'missing visit')
    tables = compute(groups, matched)
    tables['visits.csv'] = visit_rows
    return seal, tables


def report(root, worker_pin=PRIMARY, challenge=None, save=False, raw=False):
    pt.require(not raw or (root != ARCHIVE and not save), 'raw mode only for replay data')
    if save:
        separate_folder(root, ARCHIVE)
    seal, tables = check(root, worker_pin, challenge)
    for name, rows in tables.items():
        data = csv_bytes(rows)
        if root == ARCHIVE or (not save and (root/name).exists()):
            pt.require((root/name).read_bytes() == data, 'stale ' + name)
        elif not save:
            pt.require(raw, 'missing '+name)
        else:
            with NamedTemporaryFile(dir=root, delete=False) as out:
                out.write(data)
            Path(out.name).replace(root/name)
    if root != ARCHIVE and (root/'seal').exists():
        pt.require((root/'seal').read_text() == seal+'\n', 'different exported seal')
    elif root != ARCHIVE and not save:
        pt.require(raw, 'missing exported seal')
    print('Raw records only' if raw else 'Verified', seal)
    for name, field in [('controls.csv', 'bias'), ('comparisons.csv', 'decision'),
                        ('effects.csv', 'outcome'), ('effects.csv', 'decision')]:
        print(name, field, dict(Counter(r[field] for r in tables[name])))
    return seal, tuple(tables)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=lambda p: Path(p).resolve())
    parser.add_argument('--challenge')
    parser.add_argument('--worker-pin', default=PRIMARY)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--save', action='store_true')
    mode.add_argument('--raw', action='store_true', help='check raw records without requiring a full return')
    args = parser.parse_args()
    if args.replay:
        separate_folder(args.replay, ARCHIVE)
    report(args.replay or ARCHIVE, args.worker_pin, args.challenge, args.save, args.raw)
