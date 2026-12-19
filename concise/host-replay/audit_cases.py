"""Reuse the December 17 review's independent input generators and answer checks, with new images."""
import os
from pathlib import Path
import subprocess
import sys

from daily_panel import BUILD, ROOT_DIR, pt, read

CHECKS = {
    'additional.txt':'eb3861d77a6fa8c66a5172e73a63bfea625e60ab369c4c7547c10c0dddce7c87',
    'base.py':'ce06942a32d10b14b4dd72b6a5c62618a41ed0fe95dc05aeef437b426659619f',
    'extra_checks.py':'a7d950bec581403f2d9b6711ea90bc97df60e48be80df972959045d2bfb2ad50',
}


def run(audit, build):
    for name, expected in CHECKS.items():
        pt.require(pt.file_digest(audit/name) == expected, 'different review file '+name)
    pt.require(pt.file_digest(build/'builds.json') == BUILD, 'wrong candidate')
    cases = read(build/'builds.json')['cases']
    os.environ['ADVENT'] = str(ROOT_DIR.parents[1])
    sys.path.insert(0, str(audit))
    import extra_checks as review
    rows = []
    for day in range(1,13):
        key = f'{day:02}-short'
        binary = build/key/'solver'
        pt.require(pt.file_digest(binary) == cases[key]['exe'], 'wrong image')
        tests = []
        for index, (data, result) in enumerate(review.entries(day)):
            expected = result if isinstance(result,bytes) else ''.join(f'{x}\n' for x in result).encode()
            r = subprocess.run([binary],input=data,capture_output=True,timeout=40)
            pt.require((r.returncode,r.stdout,r.stderr) == (0,expected,b''), f'mismatch day {day} case {index}')
            tests.append((pt.digest(data),pt.digest(expected)))
        rows.append(f'{day} {len(tests)} checks 0 failures {pt.seal(tests)}')
        pt.require(pt.file_digest(binary) == cases[key]['exe'], 'image changed')
    rows.append('811 total 0 failures')
    text = '\n'.join(rows)+'\n'
    pt.require(text.encode() == (audit/'additional.txt').read_bytes(), 'different count or case digests')
    print(text,end='')


if __name__ == '__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
