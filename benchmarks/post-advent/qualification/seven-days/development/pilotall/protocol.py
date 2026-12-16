"""Admission rules for the native paired replay. Historical surveys have no such attestations."""
import hashlib
import json
import math
import random
import re
from collections import defaultdict
from statistics import median
from pathlib import Path

PROTOCOL = 'native-paired-v1'
WINDOWS = ('launch', 'resident')
GENERAL = 'thin-general-indexed-v2'
RETAINED = 'retained-native'
TUNED = 'retained-tuned'
ENV = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'HOME': '.', 'TMPDIR': '.'}
COMMAND = ['./solver']
# Exceptions to the default of one canonical answer per line, with a final LF.
FORMATS = {
    ('02/extractedtarball/c', 267): 'unlabelled-no-lf',
    ('04/erikade/go', 47): 'space',
    ('07/erikade/go', 22): 'space',
    ('06/ywgdana/c', 213): 'labelled',
}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def seal(obj):
    return digest(canonical(obj))


def typed_value(value, kind):
    if kind == 'text':
        require(type(value) is str and re.fullmatch('[a-z]+', value), 'invalid password')
        return value
    if kind == 'coordinate':
        require(type(value) is list and len(value) == 2, 'invalid coordinate')
        return ','.join(typed_value(i, 'integer') for i in value)
    require(type(value) in (str, int) and re.fullmatch('0|-?[1-9][0-9]*', str(value)), 'invalid integer')
    return str(value)


def render(day, expected, adapter='lines'):
    require(type(day) is int and 1 <= day <= 12, 'unknown puzzle')
    kinds = {6: ['integer', 'coordinate'], 7: ['coordinate'] * 2,
             8: ['text'] * 2, 12: ['integer']}.get(day, ['integer'] * 2)
    require(type(expected) is list and len(expected) == len(kinds), 'incomplete oracle')
    fields = [typed_value(v, k) for v, k in zip(expected, kinds)]
    if adapter == 'labelled':
        fields = [f'P{i}: {v}' for i, v in enumerate(fields, 1)]
    else:
        require(adapter in ('lines', 'space', 'unlabelled-no-lf'), 'unknown output protocol')
    return ((' ' if adapter == 'space' else '\n').join(fields)
            + ('' if adapter == 'unlabelled-no-lf' else '\n')).encode('ascii')


def validate(stdout, stderr, exit_code, expected):
    require(exit_code == 0 and not stderr, 'abnormal exit or stderr')
    require(expected and stdout == expected, 'complete output mismatch')
    return digest(stdout)


def schedule(plan):
    """Freeze the full order before measuring. Mirrored permutations balance position per pair."""
    require(plan['protocol'] == PROTOCOL, 'wrong protocol')
    cases = plan['cases']
    require(cases and len({(v['key'], v['profile']) for v in cases.values()}) == len(cases),
            'empty or duplicate cases')
    groups = defaultdict(list)
    for k, case in sorted(cases.items()):
        groups[case['day']].append(k)
    require(set(groups) == {1, 2, 5, 6, 7, 8, 10}, 'missing day')
    rnd = random.Random(plan['seed'])
    n, w = plan['rounds'], plan['warmups']
    require(n >= 32 and n % 2 == 0 and w >= 0 and w % 2 == 0, 'unbalanced trial')
    for pair in range(-w, n, 2):
        cells = [(d, window) for d in groups for window in WINDOWS]
        rnd.shuffle(cells)
        orders = {cell: rnd.sample(groups[cell[0]], k=len(groups[cell[0]])) for cell in cells}
        for side in (0, 1):
            rnd.shuffle(cells)
            for d, window in cells:
                order = orders[d, window]
                for index, case in enumerate(order if not side else order[::-1]):
                    yield [pair + side, d, window, index, case]


def record(plan_hash, event, identity, elapsed, output):
    payload = [event, identity, elapsed, output]
    return payload + [seal([plan_hash, payload])]


def verify_samples(plan, lines, locked_plan):
    require(seal(plan) == locked_plan, 'changed plan')
    stream = iter(lines)
    bins = defaultdict(list)
    for event in schedule(plan):
        row = next(stream, None)
        require(row is not None, f'missing sample {event}')
        rnd, day, window, _, code = event
        case = plan['cases'][code]
        ns = row[2]
        require(type(ns) is int and ns > 0, 'invalid timer')
        require(row == record(locked_plan, event, seal(case), ns, case['stdout']), 'sample binding')
        if rnd >= 0:
            bins[code, window].append(ns)
    require(next(stream, None) is None, 'unexpected sample')
    return bins


def partition(expected, passed, failed, skipped, excluded):
    flat = [k for group in (passed, failed, skipped, excluded) for k in group]
    require(expected and len(set(expected)) == len(expected)
            and len(set(flat)) == len(flat) and set(flat) == set(expected), 'invalid case partition')


def interval(values, family):
    # Exact two-sided sign interval, Bonferroni across all preselected pairs and windows.
    n = len(values)
    ordered = sorted(values)
    tail = 0
    k = 0
    for i in range(n // 2):
        tail += math.comb(n, i)
        if 40 * tail * family > 2 ** n:
            break
        k = i + 1
    require(k, 'insufficient rounds')
    return [ordered[k - 1], median(ordered), ordered[-k]]


def summary(plan, samples):
    rows = []
    cases = plan['cases']
    family = len(WINDOWS) * sum(c['profile'] != GENERAL for c in cases.values())
    for day in (1, 2, 5, 6, 7, 8, 10):
        pool = {k: v for k, v in cases.items() if v['day'] == day}
        general, = [k for k, v in pool.items() if v['profile'] == GENERAL]
        for code, case in pool.items():
            row = dict(key=case['key'], profile=case['profile'], executable=case['exe'])
            for w in WINDOWS:
                v = samples[code, w]
                row[w] = dict(ns=median(v), runs=len(v))
                if code != general:
                    row[w]['paired'] = interval([a / b for a, b in zip(samples[general, w], v)], family)
            rows.append(row)
    return rows
