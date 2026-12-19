from pathlib import Path
import os, subprocess as sp, re, json, sys, struct, shutil, hashlib
root=Path(__file__).resolve().parent
host=root/'host'
days={}
def compile(name,out):
    env={k:v for k,v in os.environ.items() if not k.startswith(('RUST', 'CARGO_')) or k in ('RUSTUP_HOME', 'CARGO_HOME')}
    env['CARGO_ENCODED_RUSTFLAGS']='--remap-path-prefix='+str(host)+'=/mech/thin-runtime'
    with (out/(name+'.log')).open('wb') as log:
        sp.run(['rustup','run','nightly-2026-03-03','cargo','build','--offline','--locked','--release','--manifest-path',host/'Cargo.toml','--lib','-p',name],cwd='/',env=env,stdout=log,stderr=log,check=True)
    lib=host/'target/release'/('lib'+name+'.a')
    member,=[x for x in sp.check_output(['/usr/bin/ar','-t',lib],text=True).splitlines() if x.startswith(name+'-') and x.endswith('.rcgu.o')]
    return sp.check_output(['/usr/bin/ar','-p',lib,member])
def link(d,wd,obj,images):
    n=days[d]
    project=images/(d+'-short')/'solver.project'
    src=(project/'src/main.rs').read_text()
    sizes=[int(re.findall(r'^const '+v+r': usize = (\d+);$',src,re.MULTILINE)[0]) for v in ('VALUE_SLOTS','OUTPUT_LINES','INLINE_TEXT_SLOTS')]
    (wd/'layout').write_bytes(struct.pack('<3Q',*sizes))
    (wd/'host.o').write_bytes(obj)
    (wd/'app').mkdir()
    (wd/'app/program.o').write_bytes((project/'program.o').read_bytes())
    flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout']
    if n=='line_small':
        (wd/'order').write_text('_main\n_mech_standalone_line_entry\n')
        flags+=['-Wl,-order_file,order','app/program.o','host.o']
    else:flags+=['host.o','app/program.o']
    sp.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin'},check=True,cwd=wd,stderr=sp.PIPE)
    exe=(wd/'linked').rename(wd/'solver')
    exe.chmod(0o555)
    old=project.parent/'solver'
    print(wd.parent.name,d,hashlib.sha256(exe.read_bytes()).hexdigest(),exe.read_bytes()==old.read_bytes(),flush=True)
    if wd.parent.name=='base':assert exe.read_bytes()==old.read_bytes()
if __name__=='__main__':
    root=Path('dispatch').resolve()
    host=root/'host'
    template=Path(sys.argv[1]).resolve()
    images=Path('bytes')
    manifest=json.loads((images/'builds.json').read_text())
    hosts={hashlib.sha256(p.read_bytes()).hexdigest():p.stem.removeprefix('thin-')
           for p in template.parent.glob('thin-*.o')}
    for d in os.environ.get('DAYS','12').split(','):
        days[d]=hosts[manifest['cases'][d+'-short']['prebuilt_host_sha256']]
    if not host.exists():shutil.copytree(template,host,ignore=shutil.ignore_patterns('target'))
    code=['flow','process','line_heap','line_small','small','stack']
    for arm in sys.argv[2:]:
        out=root/'links'/arm
        out.mkdir(parents=True,exist_ok=False)
        for f in code:
            path=root/arm/(f+'.rs')
            (host/'src'/(f+'.rs')).write_bytes((path if path.exists() else template/'src'/(f+'.rs')).read_bytes())
        for d in os.environ.get('DAYS','12').split(','):
            wd=out/(d+'-short')
            wd.mkdir()
            link(d,wd,compile(days[d],out),images)
