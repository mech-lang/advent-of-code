"""Fresh test cases for frozen images. No timing from these probes enters the charts."""
import json
import random
import subprocess
from pathlib import Path

from protocol import ENV, COMMAND, digest, file_digest, render, require, validate
from oracles import inventory, forest, robot


def password(raw):
    seed, position, length = [x.split()[-1] for x in raw.decode('ascii').splitlines()]
    position, length = int(position), int(length)
    text = seed
    n = 1
    while len(text) < position + length:
        text += text[n-1:2*n-1][::-1]
        n += 1

    def letter(i):
        while i > len(seed):
            offset = i - len(seed)
            low, high = 1, offset
            while low < high:
                n = (low + high) // 2
                if n * (n + 1) // 2 < offset:
                    low = n + 1
                else:
                    high = n
            i = low + low * (low + 1) // 2 - offset
        return seed[i-1]

    return text[position-1:position-1+length], ''.join(
        letter(i + 10**14) for i in range(position, position + length))


def generate(seed, count=60):
    rng = random.Random(seed)
    for _ in range(count):
        ids = rng.sample(range(1, 999), rng.randint(6, 22))
        raw = ''.join(f'{i}\n' for i in ids + rng.choices(ids, k=rng.randrange(240))).encode()
        yield 1, raw, inventory(raw)
        raw = bytes(rng.choices(b'roygbv', k=rng.randint(1, 745))) + b'\n'
        yield 2, raw, robot(raw)
        w, h, p = rng.randint(2, 17), rng.randint(2, 18), rng.random()
        raw = b''.join(bytes(35 if rng.random() < p else 46 for x in range(w)) + b'\n' for y in range(h))
        yield 3, raw, forest(raw)
        text = ''.join(rng.choices('abcdefghijklmnop', k=rng.randint(4, 13)))
        first, length = rng.randint(1, 4012), rng.randint(1, 49)
        raw = f'Seed: {text}\nPassword start: {first}\nPassword length: {length}\n'.encode()
        yield 8, raw, password(raw)


def probe(name, exe, case, data, oracle):
    path = Path(name) / 'solver'
    require(file_digest(path) == exe, 'changed probe image')
    result = dict(case=case, program=name, binary=exe, input=digest(data), expected=digest(oracle))
    try:
        p = subprocess.run(COMMAND, input=data, capture_output=True, cwd=name, env=ENV, timeout=6)
        result.update(stdout=digest(p.stdout), status=p.returncode, stderr=digest(p.stderr))
        validate(p.stdout, p.stderr, p.returncode, oracle)
        result['passed'] = True
    except (ValueError, subprocess.TimeoutExpired) as e:
        result.update(passed=False, error=str(e))
    require(file_digest(path) == exe, 'probe image changed during execution')
    print(json.dumps(result, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    plan = json.loads(Path('plan.json').read_text())
    cases = plan['cases']
    extra = json.loads(Path('rewrites.json').read_text())
    for k, c in cases.items():
        data = Path('audit', str(c['day'])).read_bytes()
        probe(k, c['exe'], 'alternate', data, Path('alternate', k).read_bytes())
    for k, c in extra.items():
        d = str(c['day'])
        probe(k, c['exe'], 'puzzle', Path('input', d).read_bytes(), Path('answers', 'g'+d.zfill(2)).read_bytes())
    for i, (day, data, values) in enumerate(generate(2718281828)):
        for k, c in (cases | extra).items():
            if k.startswith(('g', 'r')) and c['day'] == day:
                probe(k, c['exe'], f'generated-{i//4}', data, render(day, list(values)))
