"""Exercise both Day 8 hosts at text, input and traversal boundaries."""
from argparse import ArgumentParser
from hashlib import sha256
from math import isqrt
from pathlib import Path
import subprocess

from balanced_study import ROOT_DIR, check_plan, pt
from focus_study import FROZEN, validated


def password(seed, start, length):
    # Integer inverse of the cumulative copy count. No floating-point square root.
    def letter(i):
        while i > len(seed):
            offset = i - len(seed)
            step = (isqrt(8*(offset - 1) + 1) + 1)//2
            last = step*(step + 1)//2
            i = step + last - offset
        return seed[i-1]
    return ''.join(letter(i) for i in range(start, start+length))


def examples():
    for seed in ('ab', 'abcdefghijklmno', 'abcdefghijklmnop', 'abcdefghijklmnopq',
                 ('δ', 'e\u0301', '🐱', '七', '🧑‍🚀')):
        for count in (0, 1, 3, 4, 15, 16, 17, 63, 64, 65, 127, 128, 129, 513, 8193):
            k = count + 1
            start = len(seed) + k*(k+1)//2 + count % 3 - 1
            # Cross-check the inverse against explicit copies at small offsets.
            if count <= 65:
                text = list(seed)
                i = 1
                while len(text) < start + count:
                    text.extend(reversed(text[i-1:2*i-1]))
                    i += 1
                pt.require(''.join(text[start-1:start-1+count]) == password(seed, start, count),
                           'reference mismatch')
            raw = f'Seed: {"".join(seed)}\r\n\r\nPassword start: {start}\r\nPassword length: {count}\r\n'
            yield raw.encode(), (password(seed, start, count) + '\n'
                                 + password(seed, start+10**14, count) + '\n').encode()
    # Equal answers with the final concatenation fitting exactly, spilling by
    # one byte, or the input itself spilling to growable storage.
    base = b'Seed: abcde\nPassword start: 60\nPassword length: 8\n'
    for size in (16366, 16367, 16368, 16383, 16384, 16385, 65537):
        yield b'\n' * (size - len(base)) + base, b'dceacbed\nedebcaac\n'
    for bad in (base + b'\xff', base.replace(b'60', b'0'), base.replace(b'60', b'3x'),
                base.replace(b'8', b'18446744073709551616')):
        yield bad, None


def check(before, after):
    expected = [check_plan(ROOT_DIR)['cases']['08-short']['exe'],
                validated(FROZEN)[1]['08-short']['exe']]
    solvers = [before, after]
    pt.require([pt.file_digest(s) for s in solvers] == expected, 'changed solver')
    digest = sha256()
    passed = failed = 0
    for raw, answer in examples():
        digest.update(pt.canonical([pt.digest(raw), None if answer is None else pt.digest(answer)]))
        for solver in solvers:
            p = subprocess.run([solver], input=raw, capture_output=True, timeout=5)
            if answer is None:
                pt.require(p.returncode > 0 and not p.stdout, 'did not reject invalid input cleanly')
                failed += 1
            else:
                pt.require(p.returncode == 0 and not p.stderr and p.stdout == answer,
                           f'answer mismatch for {pt.digest(raw)} with {pt.file_digest(solver)}')
                passed += 1
    pt.require((passed, failed) == (164, 8), 'missing cases')
    print('Before and after', *expected)
    print('Ordered input and answer digest', digest.hexdigest())
    print(passed, 'correct answers and', failed, 'expected rejections')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    check(**vars(parser.parse_args()))
