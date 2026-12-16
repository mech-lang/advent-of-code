"""Hold back two rounds of same-size Advent inputs until the new build is frozen."""
from collections import defaultdict
from hashlib import sha256
from random import Random
import re

from changed_inputs import make

AUDITED = 'dfba00f547e1fcfc7b95eaa6cc780bb18627146c'
PREVIOUS = '5425a1e623b12153bd51f38e2dcc961c63c92406'
RESERVED = ('blind-a', 'blind-b')


def connectivity(rows):
    """Return the partition of the four openings in one floor diagram."""
    n = len(rows)
    cells = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == '.'}
    doors = sorted((x, y) for x, y in cells if x in (0, n-1) or y in (0, n-1))
    if len(doors) != 4:
        raise ValueError('expected four openings')
    seen = {}
    for i, door in enumerate(doors):
        if door in seen:
            continue
        work = [door]
        seen[door] = i
        for x, y in work:
            for p in ((x, y-1), (x, y+1), (x-1, y), (x+1, y)):
                if p in cells and p not in seen:
                    seen[p] = i
                    work.append(p)
    return tuple(seen[door] for door in doors)


def workshops(rows, seed, index):
    """Cycle mundane floors within a connectivity class, one direction per set."""
    groups = defaultdict(list)
    out = rows.copy()
    rng = Random(seed)
    for i, row in enumerate(rows):
        if row.startswith('Room "'):
            start = i + 1
            while not rows[start]:
                start += 1
            start += len(rows[start])
            while not rows[start]:
                start += 1
            n = len(rows[start])
            groups[n, connectivity(rows[start:start+n])].append(start)
    for (n, _), group in groups.items():
        rng.shuffle(group)
        for i, start in enumerate(group):
            other = group[(i + 1 + index) % len(group)]
            out[start:start+n] = rows[other:other+n]
    return out


def fresh(day, raw, label):
    index = RESERVED.index(label)
    prefix = 'paired-aoc-v1/' + AUDITED
    if day not in (5, 9, 12):
        return make(day, raw, prefix + '/' + label)
    seed = sha256(f'{prefix}/{day}'.encode('ascii')).digest()
    rows = raw.decode('ascii').splitlines()
    if day == 5:
        # Sample two different button changes without replacing the first changed case.
        buttons = rows[0].split()
        earlier = make(day, raw, PREVIOUS).decode('ascii').split()
        variants = [buttons[:i] + [f'[{v}]'] + buttons[i+1:] for i, b in enumerate(buttons)
                    if re.fullmatch(r'\[[0-9]\]', b)
                    for v in range(1, 10) if f'[{v}]' not in buttons]
        variants.remove(earlier)
        rows = [' '.join(Random(seed).sample(variants, 2)[index])]
    elif day == 9:
        if index == 0:
            rows = [r[::-1].translate(str.maketrans('F7LJ', '7FJL')) for r in rows]
        else:
            rows = [r.translate(str.maketrans('F7LJ', 'LJF7')) for r in reversed(rows)]
    else:
        rows = workshops(rows, seed, index)
    result = ('\n'.join(rows) + '\n').encode('ascii')
    if result == raw or len(result) != len(raw):
        raise ValueError('invalid reserved input')
    return result
