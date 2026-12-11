"""Verify a Day 11 executable against examples and generated instruction streams."""

from pathlib import Path
from random import Random
from subprocess import run
import sys

DAY = Path(__file__).resolve().parent


def cases():
    yield (DAY / 'example.txt').read_bytes(), 3545
    yield b'', 2026
    yield b'\n\r\n', 2026
    yield b'acc = acc + -3\nacc = 93 - acc', -1930
    yield b'acc = 10 - acc if acc < 2026\nacc = acc + 4 if acc > 2026\n', 2026
    yield b'acc = -1 - acc\r\n\r\nacc = acc + -5 if acc < -2000\r\n', -2032
    yield b'acc = acc + 9223372036854775807 if acc > 2026\n', 2026
    yield b'acc = acc + -9223372036854775808\n', -9223372036854773782
    yield b'acc = acc + 9007199254740993\nacc = 9007199254740994 - acc\n', -2025

    rng = Random(202611)
    for size in [1, 2, 10, 100, 1000] * 10:
        acc = 2026
        program = []
        for _ in range(size):
            x = rng.randint(-5000, 5000)
            if rng.choice([True, False]):
                instruction, result = f'acc = acc + {x}', acc + x
            else:
                instruction, result = f'acc = {x} - acc', x - acc
            condition = rng.choice(['', '<', '>'])
            if condition:
                limit = acc + rng.choice([-1, 0, 1])
                instruction += f' if acc {condition} {limit}'
                if (condition == '<' and acc < limit) or (condition == '>' and acc > limit):
                    acc = result
            else:
                acc = result
            program.append(instruction)
        yield ('\n'.join(program) + '\n').encode(), acc


def verify(command):
    for i, (data, expected) in enumerate(cases(), 1):
        result = run(command, input=data, capture_output=True, timeout=30)
        if (result.returncode, result.stdout, result.stderr) != (0, f'{expected}\n'.encode(), b''):
            raise RuntimeError(f'Case {i} expected {expected}, got {result!r}')
    invalid = [
        b'acc = acc + 9223372036854775808\n',
        b'acc = acc + bad\n',
        b'acc = acc + 2 if acc < broken\n',
    ]
    for data in invalid:
        result = run(command, input=data, capture_output=True, timeout=30)
        if not result.returncode or result.stdout:
            raise RuntimeError(f'Expected rejection of {data!r}, got {result!r}')
    print(f'{i} programs passed and {len(invalid)} malformed programs were rejected')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Usage: python3 verify.py EXECUTABLE [ARG ...]')
    verify(sys.argv[1:])
