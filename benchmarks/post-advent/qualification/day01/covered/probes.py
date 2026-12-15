"""Reject false inferences of coverage, especially for a projection on the query side."""
from pathlib import Path
import hashlib, subprocess, sys, random, json

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def check(folder):
    rng = random.Random(3411025)
    for name in ('probe-self', 'probe-subset', 'probe-inverse'):
        image = folder / name
        sha = digest(image.read_bytes())
        if sha != json.loads(image.with_suffix('.build').read_text())['exe']:
            raise ValueError('swapped image')
        for i in range(128):
            top = (1 << 64) - 1
            base = [0, top-4095, 1<<48, 300][i % 4]
            width = [1, 11, 31, 4096][i // 4 % 4]
            size = [2,3,4,5,6,7,8,9,19,20,21,22,100,253,1024,1347][i // 2 % 16]
            values = [base + rng.randrange(width) for _ in range(size)]
            if i%3 == 0:
                values[0] = top if base == 0 else 0
            if i%3 == 1:
                values[0] = values[-1]
            keys = values[1:] if name == 'probe-subset' else values
            probes = values[1:] if name == 'probe-inverse' else values
            raw = ('\n'.join(str(v) for v in values)+'\n').encode()
            expected = f'{keys.count(probes[0])}\n{keys.count(probes[-1])}\n'.encode()
            p = subprocess.run([image], input=raw, capture_output=True, timeout=4)
            if p.stdout != expected or p.stderr or p.returncode:
                raise ValueError((name,i,p.stdout,p.stderr[:100],expected))
            print(json.dumps([name,i,sha,digest(raw),digest(expected),digest(p.stdout)]))

if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
