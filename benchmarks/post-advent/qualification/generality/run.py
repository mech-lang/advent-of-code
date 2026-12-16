"""Build the transfer programs and the real Day 12 solver in a fresh directory."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess

from relink import relink, require
from verify import NAMES, verify


HERE = Path(__file__).resolve().parent
CONFIG = dict(pairs=3, bitmap=3, readings=4, network=6, categories=7, flows=7, routes=12)


def build(args, source, config, binary):
    project = Path(str(binary) + '.project')
    require(not binary.exists() and not project.exists(), 'choose a fresh output directory')
    subprocess.run([
        args.cli, 'build', '--backend', 'cranelift', '--host', 'thin', '--keep-project',
        '--offline', '--workspace-root', args.workspace, '--config', config,
        '--out', binary, source
    ], check=True, stdout=subprocess.DEVNULL)
    code = json.loads((project / 'thin-bindings.json').read_text())['codegen']
    require(code['backend'] == 'cranelift' and code['profile'] == args.profile, 'wrong backend')
    program_hash = sha256((project / 'program.o').read_bytes()).hexdigest()
    require(program_hash == code['object_sha256'], 'wrong object')
    provenance = json.loads((project / 'source-provenance.json').read_text())
    require(bytes(provenance['roots'][0]['source_utf8_bytes']) == source.read_bytes(),
            'unexpected source')
    digest = sha256(binary.read_bytes()).hexdigest()
    if args.hosts:
        relink(binary, args.hosts, args.profile, digest)
    print(json.dumps(dict(name=binary.name, source=sha256(source.read_bytes()).hexdigest(),
                          exe=digest, **code)), flush=True)


def check_doors(exe, advent):
    # Each of the 3**9 rooms across the workshop has five floor cells.
    # The only west-to-east path lies in the second row of every tile.
    def workshop(row):
        return ('Room "T":\n\nTTT\nTTT\nTTT\n\n#####\n' + row + '\n#####\n#####\n#####\n').encode()

    tests = [
        ((advent / 'day-12/example.txt').read_bytes(), b'19472200\n'),
        (workshop('.....'), f'{5 * 3**9 - 1}\n'.encode()),
        (workshop('#####'), b'unreachable\n')
    ]
    for payload, want in tests:
        result = subprocess.run([exe], input=payload, timeout=120, capture_output=True)
        require((result.returncode, result.stdout, result.stderr) == (0, want, b''),
                f'doorway check failed for {want!r}')
    print('All three workshop cases passed')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cli', type=Path)
    p.add_argument('workspace', type=Path, help='Mech compiler checkout')
    p.add_argument('advent', type=Path, help='Advent 2026 checkout')
    p.add_argument('output', type=Path)
    p.add_argument('profile', choices=['standard', 'thin-general-indexed-v2'])
    p.add_argument('--hosts', type=Path, help='Directory containing the compiler build’s thin-*.o files')
    args = p.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    compiler = sha256(args.cli.read_bytes()).hexdigest()
    print('Compiler SHA-256', compiler)
    for name in NAMES:
        config = args.advent / f'day-{CONFIG[name]:02}/run.mcfg'
        build(args, HERE / (name + '.mec'), config, args.output / name)
        verify(name, args.output / name, 32)
    day = args.advent / 'day-12'
    build(args, day / 'compact.mec', day / 'run.mcfg', args.output / 'workshop')
    check_doors(args.output / 'workshop', args.advent)
    require(compiler == sha256(args.cli.read_bytes()).hexdigest(), 'compiler changed')
