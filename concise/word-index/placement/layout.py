"""Move the generated entry and its statically referenced runtime helpers together."""
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loader'))
import link
import trial

trial.ARMS = trial.KINDS = ('base','cluster')
trial.SEED = 2026121922
trial.N = 512


def order(obj):
    symbols = sp.check_output(['nm','-j',obj],text=True).splitlines()
    entries = sorted(s for s in symbols if s in ('_mech_standalone_entry', '_mech_standalone_line_entry'))
    assert len(entries)==1
    calls = {}
    for line in sp.check_output(['otool','-rV',obj],text=True).splitlines():
        parts = line.split()
        if len(parts)<2 or not re.fullmatch('[0-9a-fA-F]{8}',parts[0]):
            continue
        symbol=parts[-1]
        if re.fullmatch('_mech_thin_[a-z0-9_]+',symbol):
            calls[symbol]=min(calls.get(symbol,2**64),int(parts[0],16))
    # Dead branches may leave declared symbols without a relocation.
    assert calls and set(calls).issubset(symbols)
    return ['_main',*entries,*sorted(calls,key=lambda s:(calls[s],s))]


def build(source, dest):
    dest.mkdir(mode=0o700)
    inventory=trial.read(source/'builds.json')['cases']
    images={a:{} for a in trial.ARMS}
    for key,case in inventory.items():
        base=source/key
        if not base.is_dir():
            continue
        assert link.sha(base/'solver')==case['exe']
        assert link.sha(base/'app/program.o')==case['obj']==case['object_sha256']
        assert link.sha(base/'host.o')==case['prebuilt_host_sha256']
        for a in trial.ARMS:
            wd=dest/a/key
            shutil.copytree(base,wd,ignore=shutil.ignore_patterns('solver'))
            flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
                   '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load',
                   '-Wl,-x,-S,-no_exported_symbols',
                   '-Wl,-sectcreate,__TEXT,__mech_layout,layout']
            objects=['app/program.o','host.o'] if (base/'order').exists() else ['host.o','app/program.o']
            if a=='cluster':
                names=order(wd/'app/program.o')
                (wd/'order').write_text(''.join(n+'\n' for n in names))
            if (wd/'order').exists():
                flags+=['-Wl,-order_file,order']
            sp.run(flags+objects+['-o','linked'],cwd=wd,env={'PATH':'/usr/bin:/bin'},check=True,stderr=sp.PIPE)
            exe=(wd/'linked').rename(wd/'solver')
            exe.chmod(0o555)
            assert link.metadata(exe)==link.metadata(base/'solver')
            digest=link.sha(exe)
            assert (digest==case['exe'])==(a=='base')
            images[a][key]=dict(case,exe=digest)
            print(key,a,digest,exe.stat().st_size,link.sha(wd/'order') if (wd/'order').exists() else '-')
    for a in trial.ARMS:
        assert set(images[a])=={f"{day:02}-short" for day in trial.DAYS}
        (dest/a/'builds.json').write_text(json.dumps(images[a],indent=2)+'\n')


if __name__=='__main__':
    if not __debug__: raise RuntimeError("assertions required")
    {'build':build,'prepare':trial.prepare,'collect':trial.collect,'report':trial.report}[sys.argv[1]](
        *(Path(p).resolve() for p in sys.argv[2:]))
