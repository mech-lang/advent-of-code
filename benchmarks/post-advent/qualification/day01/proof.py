"""Check an exact retained project before admitting a Day 1 executable."""
import json
import subprocess
import sys
from pathlib import Path

from verify_day import ROOT, PINS, file_digest, require, seal


def verify(compiler, config, source, executable):
    folder = executable.with_suffix('.project')
    plan = json.loads((ROOT / 'short/daily.json').read_text())
    require(seal(plan) == PINS['short'][0], 'unreviewed run')
    case = plan['cases']['v05']
    expected = case['build']
    metadata = json.loads((folder / 'thin-bindings.json').read_text())
    require(metadata['codegen']['profile'] == 'thin-general-indexed-v2'
            and metadata['codegen']['backend'] == 'cranelift'
            and metadata['codegen']['object_sha256'] == expected['obj']
            and metadata['entry'] == expected['entry'], 'unexpected build')
    paths = {'compiler': compiler, 'config': config, 'source': source, 'exe': executable,
             'bindings': folder / 'thin-bindings.json', 'obj': folder / 'program.o',
             'provenance': folder / 'source-provenance.json', 'host': folder / 'src/main.rs'}
    for name, file in paths.items():
        require(file_digest(file) == expected[name], 'changed ' + name)
    root = json.loads(paths['provenance'].read_text())['roots'][0]
    require(bytes(root['source_utf8_bytes']) == source.read_bytes(), 'source does not match object provenance')
    nm = subprocess.check_output(['nm', '-u', paths['obj']], text=True)
    require(sorted(nm.splitlines()) == expected['imports'], 'different import set')
    libs = subprocess.check_output(['otool', '-L', executable], text=True)
    require(sorted(s.strip() for s in libs.splitlines()[1:]) == case['dylibs'], 'different linkage')
    print('Pinned Day 1 project verified', expected['exe'])


if __name__ == '__main__':
    verify(*(Path(p).resolve() for p in sys.argv[1:]))
