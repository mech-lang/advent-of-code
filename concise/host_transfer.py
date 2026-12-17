"""Package pinned private Day 8 inputs and binaries locally, or stage them on a second Mac."""
from argparse import ArgumentParser
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from host_study import (ARCHIVE, BUILD, KEY, PEER, VARIANTS, WINDOWS, collect, prior_plans,
                        previous, pt, read, schedule, stage)
from host_report import report

PREFLIGHT = 'a027489ad57f7dd2a2d75bbce49c50afb059d5aedf2c4761b760b2a9ef51d648'


def base_visits():
    for slot, plan in prior_plans(WINDOWS):
        if plan['study'] == 'after':
            yield slot, plan


def store(payload, prior, builds):
    # No symlinks, case directories, hidden files or unlisted solver files
    # are included. Blobs containing private data stay outside the repository.
    pt.require(payload.is_relative_to('/private/tmp'), 'private scratch required')
    specs = read(builds, 'variants.json')
    pt.require(pt.seal(specs) == BUILD, 'different builds')
    payload.mkdir(mode=0o700)

    def insert(file, digest):
        if not (payload/digest).exists():
            pt.require(file.is_file() and not file.is_symlink() and pt.file_digest(file) == digest, 'changed blob')
            shutil.copyfile(file, payload/digest)

    for name in VARIANTS:
        insert(builds/name/'solver', specs[name]['build']['exe'])
    for slot, plan in base_visits():
        pair = prior/slot
        for tool, digest in plan['tools'].items():
            insert(pair/tool, digest)
        c = plan['cases'][PEER]
        insert(pair/PEER/'solver', c['exe'])
        insert(pair/'input/8', c['input'])
        insert(pair/'answers'/KEY, c['stdout'])


def unpack(payload, work):
    def copy(digest, output, mode=0o400):
        src = payload/digest
        pt.require(src.is_file() and not src.is_symlink() and pt.file_digest(src) == digest, 'missing or changed blob')
        output.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, output)
        output.chmod(mode)

    builds = work/'builds'
    builds.mkdir()
    specs = read(ARCHIVE, 'variants.json')
    pt.require(pt.seal(specs) == BUILD, 'different builds')
    shutil.copyfile(ARCHIVE/'variants.json', builds/'variants.json')
    for name in VARIANTS:
        copy(specs[name]['build']['exe'], builds/name/'solver', 0o555)
    prior = work/'prior'
    for slot, plan in base_visits():
        pair = prior/slot
        for tool, digest in plan['tools'].items():
            copy(digest, pair/tool)
        c = plan['cases'][PEER]
        copy(c['exe'], pair/PEER/'solver', 0o555)
        for alias in c['stdin_aliases']:
            pt.require(not Path(alias).is_absolute() and '..' not in Path(alias).parts, 'invalid alias')
            link = pair/PEER/alias
            link.parent.mkdir(exist_ok=True, parents=True)
            link.symlink_to('/dev/stdin')
        copy(c['input'], pair/'input/8')
        for key, case in plan['cases'].items():
            copy(case['stdout'], pair/'answers'/key)
    return prior, builds


def prepare(payload, root, worker_pin, challenge):
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        prior, builds = unpack(payload, Path(tmp))
        stage(root, prior, builds, challenge, worker_pin)


def inspect(root, worker_pin, challenge):
    # Check scripts before invoking any staged process. The collector also
    # rechecks the actual harness, executables and input at measurement.
    visits = schedule(root, worker_pin, challenge)
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        policy = Path(tmp)/'case.sb'
        previous.policy(Path(tmp))
        expected = policy.read_text().replace(tmp, str(root))
        pt.require((root/'case.sb').read_text() == expected, 'different process restrictions')
    for name, _, plan in visits:
        case = root/name
        pt.require(pt.seal(read(case, 'plan.json')) == pt.seal(plan), 'changed visit')
        tools = dict(plan['tools'])
        if not plan['block']:
            tools['preflight.py'] = PREFLIGHT
        for path, digest in tools.items():
            file = case/path
            pt.require(not file.is_symlink() and pt.file_digest(file) == digest, 'different staged tool')


def export(root, seal, tables):
    # Export only the data needed to reconstruct the tables. The payload,
    # solver directories, cleartext inputs and expected answers stay private.
    with ZipFile(root/'evidence.zip', 'x', compression=ZIP_DEFLATED) as archive:
        for name in ('run_id', 'worker.json', 'variants.json', 'preflight.ndjson', 'samples.ndjson', *tables):
            path = root/name
            pt.require(path.is_file() and not path.is_symlink(), 'missing or linked evidence')
            archive.write(path, name)
        archive.writestr('seal', seal+'\n')


def execute(root, worker_pin, challenge):
    inspect(root, worker_pin, challenge)
    collect(root, worker_pin, challenge)
    seal, tables = report(root, worker_pin, challenge, save=True)
    export(root, seal, tables)
    print('Evidence', pt.file_digest(root/'evidence.zip'))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    pack = sub.add_parser('pack')
    for name in ('payload', 'prior', 'builds'):
        pack.add_argument(name, type=lambda p: Path(p).resolve())
    for action in ('prepare', 'execute'):
        cmd = sub.add_parser(action)
        if action == 'prepare':
            cmd.add_argument('payload', type=lambda p: Path(p).resolve())
        cmd.add_argument('root', type=lambda p: Path(p).resolve())
        cmd.add_argument('--worker-pin', required=True)
        cmd.add_argument('--challenge', required=True)
    args = vars(parser.parse_args())
    task = args.pop('action')
    {'pack':store, 'prepare':prepare, 'execute':execute}[task](**args)
