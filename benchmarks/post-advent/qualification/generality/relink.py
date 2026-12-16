"""Verify and relink a retained prebuilt Mech executable on Apple Silicon."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import re
import struct
import subprocess


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def relink(binary, hosts, profile, expected):
    project = Path(str(binary) + '.project')
    report = json.loads((project / 'thin-bindings.json').read_text())
    code = report['codegen']
    require(code['backend'] == 'cranelift' and code['profile'] == profile, 'wrong backend or profile')
    require(digest(binary) == expected, 'wrong executable')
    program = project / 'program.o'
    require(digest(program) == code['object_sha256'], 'wrong program object')
    choices = [p for p in hosts.glob('thin-*.o') if digest(p) == code['prebuilt_host_sha256']]
    require(len(choices) == 1, 'expected exactly one matching host')
    source = (project / 'src/main.rs').read_text()
    sizes = []
    for key in ('VALUE_SLOTS', 'OUTPUT_LINES', 'INLINE_TEXT_SLOTS'):
        values = re.findall(r'^const ' + key + r': usize = ([0-9]+);$', source, re.MULTILINE)
        require(len(values) == 1, 'missing or ambiguous layout')
        sizes.append(int(values[0]))
    layout = report['memory_layout']
    require(sizes[:2] == [layout['value_slots'], layout['output_lines']], 'inconsistent layout')
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / 'app').mkdir()
        (root / 'host.o').write_bytes(choices[0].read_bytes())
        (root / 'app/program.o').write_bytes(program.read_bytes())
        (root / 'layout').write_bytes(struct.pack('<3Q', *sizes))
        subprocess.run([
            '/usr/bin/cc', '-arch', 'arm64', '-mmacosx-version-min=11.0.0',
            '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load',
            '-Wl,-x,-S,-no_exported_symbols', '-Wl,-sectcreate,__TEXT,__mech_layout,layout',
            'host.o', 'app/program.o', '-o', 'linked'
        ], check=True, cwd=root, env={'PATH': '/usr/bin:/bin'})
        require(digest(root / 'linked') == expected == digest(binary), 'relinked image differs')
    return dict(profile=profile, binary=binary.name, exe=expected, program=digest(program),
                host=choices[0].name, host_sha256=code['prebuilt_host_sha256'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable', type=Path)
    p.add_argument('host_directory', type=Path)
    p.add_argument('profile', choices=['standard', 'thin-general-indexed-v2'])
    p.add_argument('expected_sha256')
    args = p.parse_args()
    print(json.dumps(relink(args.executable, args.host_directory, args.profile, args.expected_sha256)))
