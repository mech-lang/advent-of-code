"""Benchmark complete Day 10 source-to-executable builds. Runs jobs serially."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import run, Popen
import sys
from tempfile import TemporaryDirectory, gettempdir
from time import perf_counter_ns, sleep, time_ns


def sha256(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('day', 'mech-root', 'nim', 'nim-repo', 'input', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--nim-driver', type=Path)
    parser.add_argument('--standalone', type=Path)
    parser.add_argument('--python-source', type=Path)
    parser.add_argument('--rounds', type=int, default=5)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error('Use a positive number of rounds')
    args.output = args.output.resolve()
    day, root, nim, repo = (x.resolve() for x in (args.day, args.mech_root, args.nim, args.nim_repo))
    src = day / 'benchmarks'
    inputs = [(day.joinpath('example.txt').read_bytes(), b'48384\n11424\n'),
              (args.input.read_bytes(), b'36457574400\n745915392\n')]
    programs = {'Mech compact': day / 'compact.mec', 'Mech generic': day / 'generic.mec',
                'Nim single': src / 'both10.nim', 'Nim parallel': src / 'both10.nim',
                'Rust priority': src / 'row_search.rs', 'Rust scan': src / 'row_search.rs'}
    if args.nim_driver:
        programs['Nim single'] = programs['Nim parallel'] = args.nim_driver.resolve()
    if args.standalone:
        programs['Mech previous fast'] = args.standalone.resolve()
    if args.python_source:
        programs['Python bytecode'] = args.python_source.resolve()
    samples = {k: [] for k in programs}
    report = {'rounds': args.rounds, 'shuffle_seed': 20261211,
              'puzzle_sha256': hashlib.sha256(inputs[1][0]).hexdigest(),
              'source_sha256': {k: sha256(f) for k, f in programs.items()},
              'samples_ms': samples}
    rng = Random(report['shuffle_seed'])
    for r in range(args.rounds):
        order = list(programs)
        rng.shuffle(order)
        for name in order:
            source = programs[name]
            with TemporaryDirectory(prefix='d10-') as work:
                w = Path(work)
                env = os.environ.copy()
                binary = w / name.lower().replace(' ', '-')
                is_mech = name.startswith('Mech')
                if is_mech:
                    cmd = [root / 'target/release/mech', 'build', '--offline', '--backend', 'cranelift',
                           '--host', 'thin', '--workspace-root', root, '--config', day / 'run.mcfg',
                           '--out', binary, source]
                    env['RUSTUP_TOOLCHAIN'] = '1.98.0'
                elif name.startswith('Nim'):
                    cmd = [nim, 'c', '--hints:off', '--mm:orc', '--threads:on', '-d:danger']
                    if name.endswith('single'):
                        cmd.append('-d:single')
                    cmd += ['--path:' + str(repo / d) for d in ('src', 'vis', 'vis/core')]
                    cmd += ['--nimcache:' + str(w / 'nimcache'), '--out:' + str(binary), source]
                elif name.startswith('Rust'):
                    copyfile(source, w / source.name)
                    cmd = ['rustc', '+1.98.0', '-O']
                    if name.endswith('scan'):
                        cmd += ['--cfg', 'scan']
                    cmd += [source.name, '-o', binary]
                else:
                    copyfile(source, w / source.name)
                    cmd = [sys.executable, '-m', 'py_compile', source.name]
                print('Round',r+1, name, flush=True)
                temp = Path(gettempdir())
                prefix = 'mech-canonical-aot-*'
                existing = set(temp.glob(prefix)) if is_mech else set()
                with (w / 'build.log').open('wb') as log:
                    stamp = None
                    wall = time_ns()
                    start = perf_counter_ns()
                    child = Popen(cmd, cwd=w, env=env, stdout=log, stderr=log)
                    if is_mech:
                        while child.poll() is None:
                            for directory in set(temp.glob(prefix)) - existing:
                                obj = directory / 'app/program.o'
                                try:
                                    state = obj.stat()
                                except FileNotFoundError:
                                    continue
                                if state.st_size and state.st_mtime_ns >= wall:
                                    stamp = state.st_mtime_ns
                                    break
                            if stamp or perf_counter_ns() - start > 30_000_000_000:
                                break
                            sleep(0.01)
                    code = child.wait()
                    elapsed = (perf_counter_ns() - start) / 1e6
                if code:
                    raise RuntimeError((w / 'build.log').read_text()[-2500:])
                sample = {'total': elapsed}
                if is_mech and stamp is not None:
                    sample['to_object'] = (stamp - wall) / 1e6
                    sample['after_object'] = elapsed - sample['to_object']
                if name.startswith('Python'):
                    binary, = (w / '__pycache__').glob('*.pyc')
                    launch = [sys.executable, binary]
                else:
                    launch = [binary]
                print('  ', {k: round(v, 3) for k, v in sample.items()},
                      binary.stat().st_size, sha256(binary)[:12], flush=True)
                for data, expected in inputs:
                    result = run(launch, input=data, capture_output=True, timeout=30)
                    if (result.returncode, result.stdout, result.stderr) != (0, expected, b''):
                        raise RuntimeError(f'Failed output check {name} {result!r}')
                samples[name].append(sample)
                args.output.write_text(json.dumps(report, indent=2) + '\n')
    report['medians_ms'] = {
        k: {label: median(row[label] for row in vals)
            for label in set.intersection(*(set(row) for row in vals))}
        for k, vals in samples.items()
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['medians_ms'], indent=2))


if __name__ == '__main__':
    main()
