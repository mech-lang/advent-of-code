"""Compare a retained thin project against the pinned compiler, source and helper inventory."""
import argparse
import json
from pathlib import Path
import subprocess

if __package__:
    from .protocol import GENERAL, file_digest, require, seal
    from .admit import PLAN
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from qualification.protocol import GENERAL, file_digest, require, seal
    from qualification.admit import PLAN


def verify(case, compiler, config, source, executable):
    build = case['build']
    folder = executable.with_suffix('.project')
    manifest = folder / 'thin-bindings.json'
    report = json.loads(manifest.read_text())
    profile = report.get('codegen', {})
    require(profile.get('profile') == GENERAL and profile.get('backend') == 'cranelift',
            'missing restricted Cranelift evidence')
    artifacts = {'compiler': compiler, 'config': config, 'source': source,
                 'obj': folder / 'program.o', 'exe': executable, 'bindings': manifest,
                 'provenance': folder / 'source-provenance.json', 'host': folder / 'src/main.rs'}
    for name, path in artifacts.items():
        require(file_digest(path) == build[name], 'unreviewed ' + name)
    require(profile['object_sha256'] == build['obj'] and report['entry'] == build['entry'],
            'unexpected native entry')
    roots = json.loads(artifacts['provenance'].read_text())['roots']
    require(bytes(roots[0]['source_utf8_bytes']) == source.read_bytes(), 'source differs')
    imports = subprocess.check_output(['nm', '-u', artifacts['obj']], text=True)
    require(sorted(imports.splitlines()) == build['imports'], 'unexpected program helper')
    libs = subprocess.check_output(['otool', '-L', executable], text=True)
    require(sorted(s.strip() for s in libs.splitlines()[1:]) == case['dylibs'], 'unexpected linkage')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('day', type=int, choices=range(1, 13))
    for key in ('compiler', 'config', 'source', 'executable'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    plan = json.loads(Path(__file__).with_name('plan.json').read_text())
    require(seal(plan) == PLAN, 'unreviewed campaign')
    case, = [v for v in plan['cases'].values() if v['day'] == args.day and v['profile'] == GENERAL]
    verify(case, args.compiler, args.config, args.source, args.executable)
    print(case['key'], case['exe'])
