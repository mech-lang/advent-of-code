"""Relink the whole invocation-local family and check both images before collection."""
from pathlib import Path
import json
import shutil
import subprocess as sp
import sys
from variants import host, sha

ARMS = ('base', 'chains')


def metadata(path):
    header = sp.check_output(['otool', '-l', path], text=True)
    load = [s.strip() for s in header.splitlines() if s.strip().startswith(('minos ', 'segname ', 'initprot ', 'maxprot '))]
    assert 'minos 11.0' in load
    imports = sp.check_output(['nm', '-u', path], text=True).split()
    sp.run(['codesign', '--verify', path], check=True)
    return load, sorted(imports), 'LC_DYLD_CHAINED_FIXUPS' in header


def build(source, outdir, dest):
    flavors = {sha(f): f for f in outdir.glob('thin-*.o')}
    dest.mkdir(mode=0o700)
    builds = {a:{} for a in ARMS}
    for key, case in json.loads((source/'builds.json').read_bytes())['cases'].items():
        library = flavors[case['prebuilt_host_sha256']]
        kind = library.stem[5:]
        if kind not in ('small', 'stream', 'line_small'):
            continue
        host.days[key[:2]] = kind
        base = dest/'base'/key
        base.mkdir(parents=True)
        host.link(key[:2],base,library.read_bytes(),source)
        assert sha(base/'app/program.o') == case['obj']
        assert sha(base/'solver') == case['exe']
        builds['base'][key] = case
        wd = dest/'chains'/key
        shutil.copytree(base,wd,ignore=shutil.ignore_patterns('solver'))
        flags = ['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
                 '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols',
                 '-Wl,-sectcreate,__TEXT,__mech_layout,layout','-Wl,-fixup_chains']
        if kind == 'line_small':
            flags.extend(['-Wl,-order_file,order','app/program.o','host.o'])
        else:
            flags.extend(['host.o','app/program.o'])
        sp.run(flags+['-o','linked'],cwd=wd,env={'PATH':'/usr/bin:/bin'},check=True,stderr=sp.PIPE)
        alt = (wd/'linked').rename(wd/'solver')
        alt.chmod(0o555)
        load, imports, chains = metadata(base/'solver')
        assert not chains and metadata(alt) == (load, imports, True)
        builds['chains'][key] = dict(case,exe=sha(alt))
        print(kind,key,sha(alt),len(imports),'imports', (base/'solver').stat().st_size,alt.stat().st_size)
    for a in ARMS:
        (dest/a/'builds.json').write_text(json.dumps(builds[a],indent=2)+'\n')


if __name__ == '__main__':
    if not __debug__: raise RuntimeError('assertions required')
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
