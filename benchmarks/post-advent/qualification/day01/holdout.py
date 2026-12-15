"""Generate solver tests from a seed derived from the frozen build. No puzzle file needed."""
import hashlib
import json
import random
from collections import Counter
from math import prod
from pathlib import Path
import subprocess
import sys


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(root):
    binary = root / 'm1'
    seal = sha(binary.read_bytes())
    if seal != json.loads((root / 'm1.build').read_text())['exe']:
        raise ValueError('mismatched executable')
    rng = random.Random('format-perturbations-v1/' + seal)
    for width in range(1, 23):
        for n in [10, 100, 1_000, 10_000]:
            # Keep the products representable. Wider fields use zero padding.
            k = min(n, 10**width, 3000)
            keys = rng.sample(range(min(10**width, 2_000_000)), k=k)
            data = keys + rng.choices(keys, k=n - k)
            rng.shuffle(data)
            expected = Counter(data)
            ranked = sorted(expected, key=lambda x: (-expected[x], x))
            out = f'{prod(ranked[:3])}\n{prod(ranked[-3:])}\n'.encode()
            records = [str(x).zfill(width) for x in data]
            for mode in ['uniform', 'mismatch', 'crlf']:
                lines = records.copy()
                if mode == 'mismatch':
                    lines[len(lines)//2] = '0' + lines[len(lines)//2]
                    lines.insert(-1, 'xxx')
                sep = '\r\n' if mode == 'crlf' else '\n'
                raw = (sep.join(lines) + (sep if mode == 'uniform' else '')).encode()
                r = subprocess.run([binary], input=raw, capture_output=True, timeout=10)
                if r.stdout != out or r.stderr or r.returncode:
                    raise ValueError((width, n, mode, r.stdout, out))
                print(json.dumps([width, n, mode, seal, sha(raw), sha(out), sha(r.stdout)]))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
