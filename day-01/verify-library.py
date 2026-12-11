"""Check the Day 1 histogram implementations against independent numeric counts."""

import argparse
from collections import Counter
from pathlib import Path
from random import Random
from subprocess import run

DAY = Path(__file__).resolve().parent


def cases():
    yield (DAY / 'example.txt').read_bytes()
    yield b'007\n7\n25\n8\n3\n2\n99\n6\n9\n01\n\n'
    yield b'2\n1\n2\n9\n10\n100\n200\n0\nmalformed\n18446744073709551616\n'
    rng = Random(261)
    for _ in range(50):
        ids = rng.sample(range(400), rng.randint(3, 22))
        rows = [str(x).zfill(rng.randrange(1, 6)) for x in ids for _ in range(rng.randint(1, 6))]
        rows.extend(['1.0', 'bad', '', '-7', '18446744073709551616'])
        rng.shuffle(rows)
        yield ('\r\n'.join(rows) + '\r\n').encode()


def expected(data):
    counts = Counter(int(row) for row in data.splitlines() if row.isdigit() and int(row) < 2**64)
    ids = sorted(counts, key=lambda x: (-counts[x], x))
    if len(ids) < 3:
        raise ValueError('At least three distinct valid IDs are required')
    most = ids[0] * ids[1] * ids[2]
    least = ids[-1] * ids[-2] * ids[-3]
    return f'{most}\n'.encode(), f'{least}\n'.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('mech', 'thin', 'managed', 'managed-both', 'input'):
        parser.add_argument('--' + flag, type=Path)
    args = parser.parse_args()
    programs = {}
    if args.mech:
        for name in ('library', 'library-both'):
            programs[name] = ([args.mech.resolve(), 'run', '--config', DAY / 'run.mcfg',
                               '--quiet', DAY / (name + '.mec')], name == 'library')
    if args.thin:
        programs['thin'] = ([args.thin.resolve()], False)
    for name, binary in [('managed', args.managed), ('managed-both', args.managed_both)]:
        if binary:
            programs[name] = ([binary.resolve(), DAY / 'launch.json', '-', '--'], name == 'managed')
    if not programs:
        parser.error('Specify at least one executable')
    inputs = list(cases())
    if args.input:
        inputs.append(args.input.read_bytes())
    for index, data in enumerate(inputs):
        first, second = expected(data)
        for name, (cmd, part_one) in programs.items():
            result = run(cmd, input=data, cwd=DAY.parent, capture_output=True, timeout=30)
            answer = first if part_one else first + second
            if (result.returncode, result.stdout, result.stderr) != (0, answer, b''):
                raise RuntimeError(f'{name} case {index} expected {answer!r}, got {result!r}')
    print(f'{len(inputs)} cases passed for each of {len(programs)} Day 1 programs')


if __name__ == '__main__':
    main()
