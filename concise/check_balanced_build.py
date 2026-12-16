"""Check the compiler source roots, solver builds and reference scripts against Git."""
from argparse import ArgumentParser
from pathlib import Path
from subprocess import check_output

from balanced_study import REVISION, ROOT, check_plan, pt
from check import QUAL, source

TRIAL = '39f6be2ca2571ec82492acdb144ce303dbc9121c'


def inspect(repository, path, commit, roots, endings):
    tree = check_output(['git', 'ls-tree', '-r', '-z', commit, '--', *roots], cwd=repository)
    objects = {}
    for entry in tree.split(b'\0'):
        if entry:
            meta, raw = entry.split(b'\t', 1)
            name = raw.decode()
            if name.endswith(endings):
                objects[name] = meta.split()[-1]
    pt.require(objects, 'no source files discovered')
    paths = ''.join(f'{path/name}\n' for name in objects)
    actual = check_output(['git', 'hash-object', '--no-filters', '--stdin-paths'],
                          cwd=repository, input=paths.encode()).splitlines()
    for name, digest in zip(objects, actual, strict=True):
        pt.require(objects[name] == digest, 'changed source ' + name)
    print(commit, len(objects), 'source and build files match Git')


def check(workspace, repo, build, mech):
    plan = check_plan(build/'trial')
    pt.require(pt.file_digest(mech) == plan['compiler'], 'unexpected compiler')
    inspect(repo, workspace, REVISION, ['src', 'hosts', 'crates', 'Cargo.lock', 'Cargo.toml', 'build.rs', '.cargo'],
            ('.rs', '.in', '.toml', '.lock', '.mec', '.c', '.h', '.S', '.s', '.json', '.wit', '.sh'))
    parts = [QUAL/'oracles.py', QUAL/'protocol.py', QUAL/'reader.c', QUAL/'seven-days/confirmation/collect.py']
    for day in range(1, 13):
        key = f'{day:02}-short'
        file = source(day)
        meta = plan['cases'][key]['build']
        pt.require(pt.file_digest(file) == meta['source'] and pt.file_digest(file.with_name('run.mcfg')) == meta['config']
                   and pt.file_digest(build/key/'solver') == meta['exe']
                   and pt.file_digest(build/key/'solver.project/program.o') == meta['obj'], 'different build ' + key)
        parts.extend([file, file.with_name('run.mcfg')])
        if day >= 5:
            parts.append(QUAL.parent/f'day-{day:02}/reference.py')
    inspect(ROOT, ROOT, TRIAL, [p.relative_to(ROOT) for p in parts], ('.py', '.c', '.mcfg', '.mec'))
    for key, c in plan['cases'].items():
        pt.require(pt.file_digest(build/'trial'/key/'solver') == c['exe'], 'image changed ' + key)
    print('12 solver objects and 34 solver images match the frozen trial')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('build', type=Path)
    parser.add_argument('--repository', type=Path, help='Git object store, if different from workspace')
    args = parser.parse_args()
    ws = args.workspace.resolve()
    check(ws, args.repository or ws, args.build.resolve(), ws/'target/release/mech')
