"""One revision-seeded, equal-byte-count perturbation per day."""
import hashlib
from random import Random
import re

from whole_gen import generated


def permute_ids(rows, rng, fixed=()):
    """Use the same byte width for every replacement."""
    ids = set(re.findall(r'[0-9]+', '\n'.join(rows))) - set(fixed)
    lookup = {}
    for width in sorted(set(map(len, ids))):
        group = sorted(v for v in ids if len(v) == width)
        lookup.update(zip(group, rng.sample(group, len(group)), strict=True))
    return [re.sub(r'[0-9]+', lambda m: lookup.get(m[0], m[0]), row) for row in rows]


def half_turn(rows):
    """Turn both square diagrams for every type. Preserve the blank separators."""
    out = rows[:]
    for i, row in enumerate(rows):
        if row.startswith('Room "'):
            start = i + 1
            for _ in range(2):
                while start < len(rows) and not rows[start]:
                    start += 1
                side = len(rows[start])
                tile = rows[start:start+side]
                if len(tile) != side or any(len(r) != side for r in tile):
                    raise ValueError('non-square diagram')
                out[start:start+side] = [r[::-1] for r in reversed(tile)]
                start += side
    return out


def make(day, raw, revision):
    seed = hashlib.sha256(f'mech-alternate-v1/{revision}/{day}'.encode('ascii')).digest()
    rng = Random(int.from_bytes(seed, 'big'))
    rows = raw.decode('ascii').splitlines()
    if day == 1:
        rows = permute_ids(rows, rng)
        rng.shuffle(rows)
    elif day == 2:
        rows = [''.join(rng.sample(rows[0], len(rows[0])))]
    elif day == 3:
        field = list(''.join(rows))
        rng.shuffle(field)
        width = len(rows[0])
        rows = [''.join(field[i:i+width]) for i in range(0, len(field), width)]
    elif day == 4:
        lengths = list(map(len, rows))
        rng.shuffle(lengths)
        n = sum(lengths)
        stripe = rng.choices('roygbv', k=rng.randrange(n//9, n//5))
        hidden = set(rng.sample(range(n), raw.count(b'?')))
        cells = iter('?' if i in hidden else stripe[i % len(stripe)] for i in range(n))
        rows = [''.join(next(cells) for _ in range(k)) for k in lengths]
    elif day == 5:
        buttons = rows[0].split()
        i = rng.choice([i for i, v in enumerate(buttons) if len(v) == 3])
        buttons[i] = rng.choice([f'[{d}]' for d in range(1, 10) if f'[{d}]' not in buttons])
        rows = [' '.join(buttons)]
    elif day == 6:
        rows = permute_ids(rows, rng, fixed={'1', '2', '3'})
    elif day == 7:
        rows = [re.sub(r'([+-]?\d+),([+-]?\d+)', r'\2,\1', row) for row in rows]
        rng.shuffle(rows)
    elif day == 8:
        label, word = rows[0].rsplit(' ', 1)
        rows[0] = label + ' ' + ''.join(rng.choices('abcdefghijklmnopqrstuvwxyz', k=len(word)))
    elif day == 9:
        turn = str.maketrans('F7LJ', 'JL7F')
        rows = [row[::-1].translate(turn) for row in reversed(rows)]
    elif day == 10:
        return generated(raw, int.from_bytes(seed[:8], 'big'))
    elif day == 11:
        rng.shuffle(rows)
    elif day == 12:
        rows = half_turn(rows)
    else:
        raise ValueError(day)
    result = ('\n'.join(rows)+'\n').encode('ascii')
    if len(result) != len(raw) or result == raw:
        raise ValueError(f'unexpected alternate input for {day}')
    return result
