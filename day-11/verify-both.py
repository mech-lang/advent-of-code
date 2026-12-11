"""Check both Day 11 answers using explicit inverse branches on small programs."""

from pathlib import Path
from random import Random
from subprocess import run
import sys

ITEM = 2026


def reference(program):
    rules = []
    for row in program.splitlines():
        if not row.strip():
            continue
        words = row.split()
        sign, x = (1, int(words[4])) if words[3] == '+' else (-1, int(words[2]))
        if len(words) == 5:
            test = lambda acc: True
        elif words[7] == '<':
            test = lambda acc, y=int(words[8]): acc < y
        else:
            test = lambda acc, y=int(words[8]): acc > y
        rules.append((sign, x, test))

    acc = ITEM
    for sign, x, test in rules:
        if test(acc):
            acc = sign * acc + x

    locations = {ITEM}
    for sign, x, test in reversed(rules):
        skipped = {v for v in locations if not test(v)}
        candidates = {sign * (v - x) for v in locations}
        locations = skipped | {v for v in candidates if test(v)}
    return acc, len(locations)


def cases():
    example = Path(__file__).with_name('example.txt').read_text()
    assert reference(example) == (3545, 40)
    yield example, (3545, 40)
    yield '', (ITEM, 1)
    yield 'acc = acc + 3000 if acc < 0', (ITEM, 2)  # -974 and 2026
    yield 'acc = acc + 1 if acc > 2025', (2027, 0)
    yield 'acc = 0 - acc if acc < 0', (ITEM, 2)
    yield 'acc = 4052 - acc if acc > 2026', (ITEM, 1)
    yield 'acc = acc + 0 if acc < 2027', (ITEM, 1)
    yield 'acc = acc + 9007199254740993\r\n\r\nacc = 9007199254740994 - acc', (-2025, 1)

    # Reversing each line doubles the interval of valid starting locations.
    powers = [2**i for i in reversed(range(56))]
    yield '\n'.join(f'acc = acc + {p} if acc < {ITEM + 1 - p}' for p in powers), (ITEM, 2**56)

    # Exercise the signed parser at both ends of the two-block decimal path,
    # including the long and non-ASCII whitespace fallbacks.
    for width in range(7, 18):
        value = '12345678901234567'[:width]
        for sign, separator in [('+', ' '), ('-', '\u2003')]:
            line = f'acc = acc + {sign}{value} if acc < +2027'.replace(' ', separator)
            data = '\r\n' + line + '\r\n\r\n' + '    ' * 17 + 'acc = 4052 - acc'
            yield data, reference(data)

    # Consecutive unconditional operations keep the current row alive in
    # the relative-coordinate solution. Vary the number between updates.
    for gap in range(8):
        steps = ['acc = acc + 1 if acc < 2027', *(['acc = 4052 - acc'] * gap),
                 'acc = acc + -1 if acc > 2025', 'acc = 4050 - acc if acc < 2026']
        data = '\n'.join(steps * 7)
        yield data, reference(data)

    rng = Random(20261102)
    for i in range(90):
        rows = []
        size = rng.randint(1, 15) if i < 60 else rng.randint(32, 128)
        for _ in range(size):
            x = rng.randint(-5000, 5000)
            expr = rng.choice([f'acc + {x}', f'{x} - acc'])
            y = rng.choice([rng.randint(-5000, 5000), ITEM - 1, ITEM, ITEM + 1])
            guard = rng.choice(['', f' if acc < {y}', f' if acc > {y}'])
            rows.append(f'acc = {expr}{guard}')
        data = '\n'.join(rows)
        yield data, reference(data)


def verify(command):
    for i, (data, expected) in enumerate(cases(), 1):
        result = run(command, input=data.encode(), capture_output=True, timeout=30)
        want = f'{expected[0]}\n{expected[1]}\n'.encode()
        if (result.returncode, result.stdout, result.stderr) != (0, want, b''):
            raise RuntimeError(f'Case {i} expected {want!r}, got {result!r}\n{data}')
    print(f'{i} programs passed for both parts')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Usage: python3 verify-both.py EXECUTABLE [ARG ...]')
    verify(sys.argv[1:])
