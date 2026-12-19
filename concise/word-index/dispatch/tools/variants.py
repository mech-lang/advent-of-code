"""Build host-only diagnostic variants. Program objects stay identical."""
from pathlib import Path
import sys, json, hashlib, subprocess as sp, shutil, os
import host_replay
dispatch=Path(host_replay.__file__).resolve().parents[2]/'host-replay'/'dispatch'
sys.path.insert(0,str(dispatch))
import host

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def edit(s, arm, kind):
    if arm=='base':
        return s
    if 'errors' in arm:
        s=s.replace('unsafe { *libc::__error() }','unsafe { *deferred::last_error() }').replace('        deferred_function!(writev,','        deferred_function!(last_error, c"__error", () -> *mut libc::c_int);\n        deferred_function!(writev,')
    if 'heap' in arm:
        s=s.replace('all(mech_thin_inline_input, not(mech_thin_direct_line)), mech_thin_pair, mech_thin_byte_entry,','mech_thin_inline_input, mech_thin_pair, mech_thin_byte_entry,')
        s=s.replace('if SMALL_ARENA_SIZE > INITIAL_ARENA && input.len()', 'if !STACK_IO && SMALL_ARENA_SIZE > INITIAL_ARENA && input.len()')
        if kind=='stack':
            a=s.index('    const STACK_IO: bool')
            s=s[:a]+'    const STACK_IO: bool = true;\n'+s[s.index('    fn malloc_layout',a):]
    if 'copy' in arm:
        s=s.replace('mech_thin_inline_input, not(mech_thin_direct_line)))]','mech_thin_inline_input))]').replace('mech_thin_inline_input,\n        not(mech_thin_direct_line)\n','mech_thin_inline_input\n')
    return s

def compile_group(source, template, target, arms, names, change=edit):
    target.mkdir(mode=0o700)
    host.host=target/'template'
    shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
    hosts={sha(p):p.stem[5:] for p in template.parent.glob('thin-*.o')}
    cases=json.loads((source/'builds.json').read_bytes())['cases']
    for key,meta in cases.items():
        kind=hosts[meta['prebuilt_host_sha256']]
        if kind in names:
            assert sha(source/key/'solver.project/program.o')==meta['obj']
            host.days[key[:2]]=kind
    assert set(host.days.values())==set(names)
    for arm in arms:
        out=target/arm
        out.mkdir()
        for kind in names:
            for f in [kind+'.rs','storage.rs','flow.rs','process.rs']:
                src=(template/'src'/f).read_text()
                if f=='process.rs':
                    src=change(src,arm,kind)
                (host.host/'src'/f).write_text(src)
            if arm=='base':
                obj=(template.parent/('thin-'+kind+'.o')).read_bytes()
            else:
                obj=host.compile(kind,out)
            for day in sorted(k for k,v in host.days.items() if v==kind):
                wd=out/(day+'-short')
                wd.mkdir()
                host.link(day,wd,obj,source)
                print(sp.check_output(['nm','-u',wd/'solver'],text=True).split(),flush=True)
    return target

if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','))
