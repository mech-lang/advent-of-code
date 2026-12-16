"""Compile the reading copies and compare their program objects to the timed objects."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import re
from subprocess import run, DEVNULL
import sys
from tempfile import TemporaryDirectory

from check import sha, source
from field_study import HOME, original


def tokens(data):
    # Whitespace inside quoted strings matters.
    return re.findall(rb'"(?:[^"\\]|\\.)*"|[^\s"]', data)


def check(cli, workspace, listings, plan):
    if sha(cli.read_bytes()) != plan['compiler']:
        raise ValueError('compiler mismatch')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('day', 'timed_lines', 'reading_lines', 'max_width', 'reading_sha256', 'object_sha256'))
    for day in (5, 9, 12):
        pretty = listings / f'day-{day:02}.mec'
        data = pretty.read_bytes()
        src = source(day)
        short = src.read_bytes()
        record = plan['cases'][f'{day:02}-short']['build']
        lines = data.decode().splitlines()
        width = max(map(len, lines))
        config = src.with_name('run.mcfg')
        if (width > 100 or sha(short) != record['source'] or tokens(data) != tokens(short)
                or sha(config.read_bytes()) != record['config']):
            raise ValueError(f'width, content or settings changed on Day {day}')
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'solver'
            run([cli, 'build', '--backend', 'cranelift', '--host', 'thin', '--offline',
                 '--keep-project', '--workspace-root', workspace, '--config', config,
                 '--out', dest, pretty], check=True, stdout=DEVNULL)
            project = Path(tmp) / 'solver.project'
            root, = json.loads((project / 'source-provenance.json').read_bytes())['roots']
            if (bytes(root['source_utf8_bytes']) != data or sha((project / 'program.o').read_bytes()) != record['obj']
                    or record['obj'] != record['object_sha256']):
                raise ValueError(f'the object for Day {day} changed')
        out.writerow((day, record['loc'], sum(bool(x.strip()) for x in lines), width, sha(data), record['obj']))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--mech', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--listings', type=Path, default=HOME/'reading')
    args = parser.parse_args()
    check(args.mech.resolve(), args.workspace.resolve(), args.listings.resolve(), original(HOME/'original'))
