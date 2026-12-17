"""Check both Day 8 binaries against the independent integer oracle and invalid inputs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess

from focus_text import examples
from launch_study import KEY, plans, pt


def check(root, before, after, visits=plans):
    pins = {p['study']: p['cases'][KEY]['exe'] for _, p in visits(root)}
    for name, solver in [('before', before), ('after', after)]:
        pt.require(pt.file_digest(solver) == pins[name], 'unexpected binary')
        digest = sha256()
        passed = failed = 0
        for raw, answer in examples():
            digest.update(pt.canonical([pt.digest(raw), None if answer is None else pt.digest(answer)]))
            run = subprocess.run([solver], input=raw, capture_output=True, timeout=5)
            if answer is None:
                pt.require(run.returncode == 1 and not run.stdout and run.stderr, 'expected rejection')
                failed += 1
            else:
                pt.require(run.returncode == 0 and run.stdout == answer and not run.stderr, 'wrong output')
                passed += 1
        pt.require((passed, failed) == (82, 4), 'incomplete text checks')
        print(name, pins[name], passed, 'correct', failed, 'invalid inputs rejected', digest.hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('root', 'before', 'after'):
        parser.add_argument(arg, type=Path)
    check(**vars(parser.parse_args()))
