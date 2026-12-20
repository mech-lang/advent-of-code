"""Recount the 352 decisions from event positions without the report or score functions."""
from collections import Counter, defaultdict
from functools import cache
from itertools import accumulate
from math import comb
from pathlib import Path
from statistics import median
import csv
import gzip
import hashlib
import json
import sys

import release_panel as release


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    data = json.dumps(value, separators=(',', ':'), sort_keys=True, allow_nan=False).encode('ascii')
    return hashlib.sha256(data).hexdigest()


@cache
def indices(n):
    tails = accumulate(comb(n, i) for i in range(n // 2))
    last = max(i for i, count in enumerate(tails) if 40 * 352 * count <= 2**n)
    return last, n - last - 1


def bounds(values):
    lo, hi = indices(len(values))
    ordered = sorted(values)
    return ordered[lo], median(ordered), ordered[hi]


def verdict(a, b):
    if max(a[2], b[2]) < 1:
        return 'win'
    if min(a[0], b[0]) > 1:
        return 'loss'
    return 'open'


def check_rows(rows, ratios):
    total = Counter()
    windows = defaultdict(Counter)
    for row in rows:
        key = (row['dataset'], int(row['day']), row['window'], row['peer'], row['order'])
        check(key in ratios, f'unexpected or duplicate row {key}')
        values = ratios.pop(key)
        check(len(values) == 1024, f'bad pair count {key}')
        a = bounds(values)
        b = bounds([median(values[j:j+32]) for j in range(0, 1024, 32)])
        for prefix, triple in (('', a), ('group_', b)):
            for name, value in zip(('low', 'median', 'high'), triple, strict=True):
                check(value == float(row[prefix+name]), f'{prefix}{name} differs {key}')
            check(verdict(triple, triple) == row[prefix+'outcome'], f'wrong decision {key}')
        result = verdict(a, b)
        windows[key[2]][result] += 1
        total[result] += 1
    check(not ratios and total.total() == 352, 'missing splits')
    for label, counts in sorted(windows.items()):
        print(label, dict(sorted(counts.items())))
    print('all', dict(sorted(total.items())))


def recount(root):
    # The sealed manifests supply the program identities. Derive relative order
    # directly from the physical order of timing records in each complete round.
    release.configure()
    plans = release.replay.schedule(root)
    pins = json.loads((root/'schedule.json').read_text())
    ratios = defaultdict(list)
    events = warm = 0
    with gzip.open(root/'samples.ndjson.gz', 'rb') as raw:
        for visit, plan in plans:
            check(pins[visit] == digest(plan), 'plan hash')
            roster = plan['cases']
            identities = {key: digest(case) for key, case in roster.items()}
            check((len(roster), plan['warmups'], plan['rounds']) == (34, 4, 256), 'protocol')
            for i in range(-4, 256):
                seen = {}
                cells = defaultdict(list)
                for j in range(68):
                    event, identity, ns, answer, seal = json.loads(next(raw))
                    rnd, day, window, pos, slot = event
                    case = roster[slot]
                    key = slot, window
                    check(type(ns) is int and ns > 0, 'invalid time')
                    check(rnd == i and day == case['day'] and window in ('launch','resident')
                          and key not in seen, 'wrong round or duplicate')
                    check(identity == identities[slot] and answer == case['stdout'], 'identity or output')
                    check(seal == digest([pins[visit], [event,identity,ns,answer]]), 'sample hash')
                    group = cells[day,window]
                    check(pos == len(group), 'wrong position in group')
                    group.append(slot)
                    seen[key] = (j, ns)
                    events += 1
                if i < 0:
                    warm += len(seen)
                    continue
                for (day, window), slots in cells.items():
                    mech, = [k for k in slots if roster[k]['lang'] == 'Mech']
                    place, elapsed = seen[mech,window]
                    for k in slots:
                        if k == mech:
                            continue
                        position, peer_time = seen[k,window]
                        order = 'mech_first' if place < position else 'peer_first'
                        ratios[plan['dataset'], day, window, roster[k]['key'], order].append(elapsed/peer_time)
        check(raw.read(1) == b'' and (events, warm) == (565760, 8704), 'wrong raw counts')
    print(f'{events} processes, {warm} warmup, {events-warm} scored')
    print('one-based interval ranks', {n: tuple(k+1 for k in indices(n)) for n in (1024,32)})
    with (root/'by-order.csv').open() as source:
        check_rows(csv.DictReader(source), ratios)


if __name__ == '__main__':
    recount(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent)
