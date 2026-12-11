"""Time two-answer Day 10 executables with the same input and measurement windows."""

import argparse
import hashlib
import json
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
from subprocess import run
import sys

DAY = Path(__file__).resolve().parent
HARNESS = run_path(str(DAY.parent / 'day-01/benchmark.py'))
WINDOWS = {'stdin_to_answers': HARNESS['stdin_to_answer'], 'launch_to_exit': HARNESS['timed_run']}


def verify(command, payload, answers):
    result = run(command, input=payload, capture_output=True, timeout=30)
    if result.returncode or result.stderr or result.stdout != answers + b'\n':
        raise RuntimeError(f'Incorrect result from {command} ({result!r})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--answers', nargs=2, required=True, metavar=('PART1', 'PART2'))
    parser.add_argument('--program', nargs=2, action='append', required=True, metavar=('NAME', 'PATH'))
    parser.add_argument('--rounds', type=int, default=21)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    programs = {}
    for name, path in args.program:
        if name in programs or args.rounds < 1:
            parser.error('Use distinct program names and a positive round count')
        path = Path(path).resolve(strict=True)
        programs[name] = [sys.executable, path] if path.suffix == '.py' else [path]
    payload = args.input.read_bytes()
    expected = '\n'.join(args.answers).encode('ascii')
    example = (DAY / 'example.txt').read_bytes()
    results = {}
    for name, command in programs.items():
        verify(command, example, b'48384\n11424')
        verify(command, payload, expected)
        results[name] = {window: [] for window in WINDOWS}
    rng = Random(20261210)
    jobs = [(name, window) for name in programs for window in WINDOWS]
    for i in range(args.rounds):
        rng.shuffle(jobs)
        for name, window in jobs:
            ms = WINDOWS[window](programs[name], payload, expected)
            results[name][window].append(ms)
        print(f'Round {i + 1} of {args.rounds}', flush=True)
    report = {
        'input_bytes': len(payload),
        'input_sha256': hashlib.sha256(payload).hexdigest(),
        'answers': args.answers,
        'rounds': args.rounds,
        'shuffle_seed': 20261210,
        'median_ms': {name: {k: median(v) for k, v in times.items()} for name, times in results.items()},
        'samples_ms': results,
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('Program | stdin to both answers (ms) | launch to exit (ms)')
    for name, times in report['median_ms'].items():
        print(name, *(f'{times[window]:.4f}' for window in WINDOWS), sep=' | ')


if __name__ == '__main__':
    main()
