"""Development only. Relink every small host consumer from the same release."""
import csv, json, hashlib
from pathlib import Path
import shutil, subprocess, sys
from profile import make_trace
import host_replay

H = Path(host_replay.__file__).resolve().parents[2] / "host-replay"
sys.path.insert(0, str(H / "dispatch"))
import host

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def customize(source,arm):
    if arm=='base':
        return source
    # Remove the fixed arena and symbol caches. Exercise libSystem allocation.
    s=source.replace("mech_thin_inline_input, mech_thin_direct_line","mech_thin_inline_input")
    s=s.replace("all(mech_thin_inline_input, not(mech_thin_direct_line)), mech_thin_pair, mech_thin_byte_entry,","mech_thin_pair, mech_thin_byte_entry,")
    if arm in ('fill','size','heap-fill'):
        s=s.replace('            if malloc_layout(layout) {\n                return unsafe { allocator_api::calloc(1, layout.size()) }.cast();\n            }\n','')
    if arm in ('heap','heap-fill'):
        a=s.index('                if STACK_IO {')
        s=s[:a]+s[s.index('                return unsafe { allocator_api::malloc',a):]
    if arm not in ('system','fill','size','heap','heap-fill'):
        raise ValueError(arm)
    return s

def prepare(root,template,images,variants):
    assert root.is_relative_to('/private/tmp')
    root.mkdir(mode=0o700)
    host.host=root/'template'
    shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
    manifest=json.loads((images/'builds.json').read_bytes())
    for k,c in manifest['cases'].items():
        if c['prebuilt_host_sha256']==host_replay.NEW:
            host.days[k[:2]]='small'
            assert digest(images/k/'solver.project/program.o')==c['obj']
    assert len(host.days)==5
    defaults=(template/'Cargo.toml').read_text()
    source=(template/'src/process.rs').read_text()
    for arm in variants:
        out=root/arm
        out.mkdir()
        (host.host/'src/process.rs').write_text(customize(source,arm))
        (host.host/'Cargo.toml').write_text(defaults+ ('\n[profile.release.package.small]\nopt-level = "s"\n' if arm=='size' else ''))
        obj = (template.parent/'thin-small.o').read_bytes() if arm=='base' else host.compile('small',out)
        for day in sorted(host.days):
            wd=out/(day+'-short')
            wd.mkdir()
            host.link(day,wd,obj,images)
        test=out/'01-short'
        make_trace(test,root/('trace-'+arm),Path(__file__).resolve().parent/'entry.c')
        subprocess.run(['size',test/'solver'],check=True)
        subprocess.run(['nm','-u',test/'solver'],check=True)

if __name__=='__main__':
    root,template,images,fixtures=[Path(p).resolve() for p in sys.argv[1:5]]
    arms=sys.argv[5:]
    prepare(root,template,images,arms)
    with (root/'timing.csv').open('x') as out:
        subprocess.run([sys.executable,'-B',H/'linker/trial.py',root,fixtures,*arms],stdout=out,check=True)
