"""Build isolated Darwin host variants against the same application objects."""
from pathlib import Path
import json
import shutil
import subprocess as sp
import sys
from variants import host,sha

KINDS=("small","stream","line_small")
ARMS=("base","direct","error","calls","signals")

IO=r'''
    type ErrorSlot = unsafe extern "C" fn() -> *mut libc::c_int;
    type Reader = unsafe extern "C" fn(libc::c_int,*mut libc::c_void,usize) -> libc::ssize_t;
    type Writer = unsafe extern "C" fn(libc::c_int,*const libc::c_void,usize) -> libc::ssize_t;
    type Action = unsafe extern "C" fn(libc::c_int,*const libc::sigaction,*mut libc::sigaction) -> libc::c_int;

    fn find(name: &core::ffi::CStr) -> *mut libc::c_void {
        let addr = unsafe { libc::dlsym(libc::RTLD_DEFAULT, name.as_ptr()) };
        if addr.is_null() { deferred::exit(1); }
        addr
    }
    fn writer() -> Writer {
        WRITER
    }
    #[derive(Clone,Copy)]
    pub(crate) struct Io {
        error: ErrorSlot,
        read: Reader,
        write: Writer,
    }
    impl Io {
        #[inline]
        pub(crate) fn open() -> Self {
            Self {
                error: ERROR_FN,
                read: READER,
                write: writer(),
            }
        }
        fn errno(&self) -> i32 {
            // Only the accessor is shared. Query this thread after the failed syscall.
            unsafe { *(self.error)() }
        }
    }

'''

def rewrite(text,arm):
    late=arm in ("calls","signals")
    def func(active,sym,abi):
        if active:
            return f'unsafe {{ core::mem::transmute::<*mut libc::c_void,{abi}>(find(c"{sym}")) }}'
        return 'libc::'+sym
    bindings=(IO.replace("ERROR_FN",func(arm!="direct","__error","ErrorSlot"))
                .replace("READER",func(late,"read","Reader"))
                .replace("WRITER",func(late,"write","Writer")))
    s=text[:text.index('    fn errno()')]+bindings+text[text.index('    #[cold]\n    fn system_error'):]
    s=s.replace('pub(super) use platform::{read_bytes,', 'pub(crate) use platform::Io;\npub(super) use platform::{read_bytes,')
    s=s.replace('libc::write(STDERR,','writer()(STDERR,')
    s=s.replace('libc::sigaction(libc::SIGPIPE', '('+func(arm=="signals","sigaction","Action")+')(libc::SIGPIPE')
    s=s.replace('let error = errno();','let error = io.errno();')
    s=s.replace('libc::read(STDIN, spare.as_mut_ptr()', '(io.read)(STDIN, spare.as_mut_ptr()')
    s=s.replace('libc::write(fd, bytes.as_ptr()', '(io.write)(fd, bytes.as_ptr()')
    s=s.replace('read_chunk(', 'read_chunk(io, ').replace('fn read_chunk(io, ', 'fn read_chunk(io: Io, ')
    s=s.replace('read_prefixed(', 'read_prefixed(io, ').replace('fn read_prefixed(io, ', 'fn read_prefixed(io: Io, ')
    s=s.replace('read_prefixed(io, &[], 0)','read_prefixed(Io::open(), &[], 0)')
    s=s.replace('fn read_input_with_capacity(requested:', 'fn read_input_with_capacity(io: Io, requested:')
    s=s.replace('fn capture_bytes(\n','fn capture_bytes(io: Io,\n')
    s=s.replace('platform::write_all(STDERR,', 'platform::write_all(Io::open(), STDERR,')
    s=s.replace('fn output(bytes:', 'fn output(io: Io, bytes:').replace('fn text_line(text:', 'fn text_line(io: Io, text:')
    s=s.replace('write_all(STDOUT,','write_all(io, STDOUT,').replace('output(&inline', 'output(io, &inline')
    s=s.replace('write_line(STDOUT,', 'write_line(io, STDOUT,')
    s=s.replace('write_all(fd,', 'write_all(io, fd,')
    s=s.replace('fn write_all(fd:', 'fn write_all(io: Io, fd:').replace('fn write_line(fd:', 'fn write_line(io: Io, fd:')
    return s

def main_source(text):
    s=text.replace('struct Context {\n','struct Context {\n    io: process::Io,\n')
    s=s.replace('let mut ctx = Context {\n','let mut ctx = Context {\n        io: process::Io::open(),\n')
    s=s.replace('process::read_input_with_capacity(capacity)','process::read_input_with_capacity(ctx.io,capacity)')
    s=s.replace('process::capture_bytes(unsafe','process::capture_bytes(ctx.io,unsafe')
    a,b=s.split('    fn words(&self, handle:',1)
    for fn in ('output','text_line'):
        a=a.replace('process::'+fn+'(', 'process::'+fn+'(self.io, ')
        b=b.replace('process::'+fn+'(', 'process::'+fn+'(ctx.io, ')
    return a+'    fn words(&self, handle:'+b

def build(src,template,dest):
    manifest=json.loads((src/'builds.json').read_bytes())
    kinds={sha(p):p.stem[5:] for p in template.parent.glob('thin-*.o')}
    selected={k:kinds[c['prebuilt_host_sha256']] for k,c in manifest["cases"].items() if kinds[c['prebuilt_host_sha256']] in KINDS}
    assert set(selected.values())==set(KINDS)
    host.days={key[:2]:kind for key,kind in selected.items()}
    host.host=dest/'template'
    if not host.host.is_dir():
        shutil.copytree(template,host.host,ignore=shutil.ignore_patterns("target"))
    work=host.host/'src'
    def get(f):
        return (template/'src'/f).read_text()
    for arm in ARMS:
        target=dest/arm
        if (target/'builds.json').exists():
            continue
        target.mkdir(exist_ok=True)
        out={}
        for kind in KINDS:
            if arm=="base":
                obj=(template.parent/('thin-'+kind+'.o')).read_bytes()
            else:
                (work/'process.rs').write_text(rewrite(get('process.rs'),arm))
                (work/(kind+'.rs')).write_text(main_source(get(kind+'.rs')))
                (work/'flow.rs').write_text(get('flow.rs').replace('let mut child = Context {','let mut child = Context {\n            io: crate::process::Io::open(),'))
                obj=host.compile(kind,target)
            for key,selected_kind in selected.items():
                if kind!=selected_kind:continue
                info=manifest["cases"][key]
                path=target/key
                path.mkdir()
                host.link(key[:2],path,obj,src)
                imports=sp.check_output(['nm','-u',path/'solver'],text=True).split()
                print(kind,key,arm,imports,flush=True)
                assert sha(path/'app/program.o')==info['obj']
                out[key]=dict(info,exe=sha(path/'solver'),prebuilt_host_sha256=sha(path/'host.o'))
        (target/"builds.json").write_text(json.dumps(out,indent=2)+'\n')


if __name__=="__main__":
    build(*(Path(x).resolve() for x in sys.argv[1:]))
