"""Build both published hosts and their two cross combinations around one fixed object."""
from argparse import ArgumentParser
import os
from pathlib import Path
import re
import shutil
import struct
from subprocess import check_output, run

from focus_text import examples
from window_study import ARCHIVE, KEY, REVISION, previous, pt, read

VARIANTS = ('neither', 'newline', 'allocator', 'both')
TEMPLATE = 'src/cli/commands/templates/thin_{}.rs.in'
TOOLCHAIN = 'nightly-2026-03-03'


def template(repo, revision, name):
    return check_output(['git', 'show', revision+':'+TEMPLATE.format(name)], cwd=repo)


def verify(solver):
    sha = pt.file_digest(solver)
    good = bad = 0
    checks = []
    for data, answer in examples():
        proc = run([solver], input=data, capture_output=True, timeout=5)
        if answer is None:
            pt.require(proc.returncode == 1 and not proc.stdout and proc.stderr, 'invalid case accepted')
            bad += 1
        else:
            pt.require(proc.returncode == 0 and not proc.stderr and proc.stdout == answer, 'answer mismatch')
            good += 1
        checks.append([pt.digest(data), None if answer is None else pt.digest(answer)])
    pt.require((good, bad) == (82, 4) and pt.file_digest(solver) == sha, 'incomplete checks or changed image')
    return dict(exe=sha, valid=good, invalid=bad, fixtures=pt.seal(checks))


def compile_host(root, host, name):
    env = {k:v for k, v in os.environ.items() if not k.startswith(('RUST', 'CARGO_')) or k in ('RUSTUP_HOME', 'CARGO_HOME')}
    env['CARGO_ENCODED_RUSTFLAGS'] = '--remap-path-prefix='+str(host)+'=/mech/thin-runtime'
    with (root/(name+'.log')).open('wb') as log:
        run(['rustup', 'run', TOOLCHAIN, 'cargo', 'build', '--offline', '--locked', '--release',
             '--manifest-path', host/'Cargo.toml', '--lib', '-p', 'line_small'],
            cwd='/', env=env, stdout=log, stderr=log, check=True)
    lib = host/'target/release/libline_small.a'
    member, = [x for x in check_output(['/usr/bin/ar', '-t', lib], text=True).splitlines()
               if x.startswith('line_small-') and x.endswith('.rcgu.o')]
    return check_output(['/usr/bin/ar', '-p', lib, member])


def link(folder, obj, runtime, layout):
    folder.mkdir()
    (folder/'host.o').write_bytes(runtime)
    (folder/'program.o').write_bytes(obj)
    (folder/'layout').write_bytes(layout)
    (folder/'order').write_text('_main\n_mech_standalone_line_entry\n')
    run(['/usr/bin/cc', '-arch', 'arm64', '-mmacosx-version-min=11.0.0',
         '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load', '-Wl,-x,-S,-no_exported_symbols',
         '-Wl,-sectcreate,__TEXT,__mech_layout,layout', '-Wl,-order_file,order',
         'program.o', 'host.o', '-o', 'linked'], cwd=folder, env={'PATH':'/usr/bin:/bin'}, check=True)
    exe = (folder/'linked').rename(folder/'solver')
    exe.chmod(0o555)
    return exe


def build(repo, runtime, project, root):
    pt.require(root.is_relative_to('/private/tmp'), 'private scratch required')
    root.mkdir(mode=0o700)
    host = root/'runtime'
    shutil.copytree(runtime, host, ignore=shutil.ignore_patterns('target'))
    old = read(previous.ARCHIVE, 'builds.json')['cases'][KEY]
    new = read(ARCHIVE, 'builds.json')['cases'][KEY]
    obj = (project/'program.o').read_bytes()
    pt.require(pt.digest(obj) == old['obj'] == new['obj'], 'different program object')
    src = (project/'src/main.rs').read_text()
    sizes = []
    for var in ('VALUE_SLOTS', 'OUTPUT_LINES', 'INLINE_TEXT_SLOTS'):
        val, = re.findall(r'^const '+var+r': usize = (\d+);$', src, re.MULTILINE)
        sizes.append(int(val))
    layout = struct.pack('<3Q', *sizes)
    # Preserve the generated ABI constants verbatim. The only variable
    # compilation units are the two source templates in the host diff.
    main = host/'src/line_small.rs'
    process = host/'src/process.rs'
    base = template(repo, REVISION, 'main')
    pt.require(main.read_bytes().startswith(base) and process.read_bytes() == template(repo, REVISION, 'process'),
               'unexpected runtime source')
    suffix = main.read_bytes()[len(base):]
    # Build directories may contain orphaned files from older Cargo
    # workspaces. Fingerprint the declared host inputs only.
    modules = re.findall(r'^mod (\w+);$', base.decode(), re.MULTILINE)
    fixed = ['Cargo.toml', 'Cargo.lock', 'line_small/Cargo.toml', 'line_small/build.rs', 'src/layout.rs']
    fixed += [f'src/{unit}.rs' for unit in modules if unit not in ('process', 'layout')]
    common = {f:pt.file_digest(host/f) for f in fixed}
    common['abi'] = pt.digest(suffix)
    out = {}
    for name in VARIANTS:
        line = REVISION if name in ('newline', 'both') else previous.REVISION
        heap = REVISION if name in ('allocator', 'both') else previous.REVISION
        main.write_bytes(template(repo, line, 'main')+suffix)
        process.write_bytes(template(repo, heap, 'process'))
        binary = compile_host(root, host, name)
        solver = link(root/name, obj, binary, layout)
        check = verify(solver)
        image = dict(new, exe=check['exe'], prebuilt_host_sha256=pt.digest(binary))
        if name in ('neither', 'both'):
            pt.require(image == (old if name == 'neither' else new), 'published build did not reproduce')
        out[name] = dict(build=image, main=line, process=heap, checks=check,
                         runtime_inputs=pt.seal(common), toolchain=TOOLCHAIN,
                         program_layout=pt.digest(layout), size=solver.stat().st_size)
        print(name, check, flush=True)
    pt.require(len({c['build']['exe'] for c in out.values()}) == 4, 'unexpected image alias')
    (root/'variants.json').write_bytes(pt.canonical(out)+b'\n')
    print('manifest', pt.seal(out))


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    for arg in ('repo', 'runtime', 'project', 'root'):
        parser.add_argument(arg, type=lambda p:Path(p).resolve())
    build(**vars(parser.parse_args()))
