"""Resolution is explicit and does not look up errno after a failure."""
from variants import *

def change(s,arm,kind):
    if arm=='base': return s
    getter='''
    // Test copy, using only the same Darwin symbols as the old executable.
    type Read = unsafe extern "C" fn(libc::c_int,*mut libc::c_void,usize) -> libc::ssize_t;
    type Write = unsafe extern "C" fn(libc::c_int,*const libc::c_void,usize) -> libc::ssize_t;
    type Sig = unsafe extern "C" fn(libc::c_int,*const libc::sigaction,*mut libc::sigaction)->libc::c_int;
    fn binding(name: &core::ffi::CStr) -> *mut libc::c_void {
        let raw=unsafe{libc::dlsym(libc::RTLD_DEFAULT, name.as_ptr())};
        if raw.is_null(){deferred::exit(1);}
        raw
    }
    fn reader()->Read { unsafe { core::mem::transmute(binding(c"read")) } }
    fn writer()->Write { unsafe { core::mem::transmute(binding(c"write")) } }
    fn action()->Sig { unsafe { core::mem::transmute(binding(c"sigaction")) } }
'''
    s=s.replace('    fn read_chunk(',getter+'    fn read_chunk(')
    if 'read' in arm:
        s=s.replace('fn read_chunk(spare:', 'fn read_chunk(read_call:Read, spare:').replace('libc::read(STDIN, spare.as_mut_ptr()', 'read_call(STDIN, spare.as_mut_ptr()')
        s=s.replace('        input.extend_from_slice(prefix);','        input.extend_from_slice(prefix);\n        let input_fn=reader();').replace('= read_chunk(input.spare_capacity_mut())','= read_chunk(input_fn, input.spare_capacity_mut())')
        s=s.replace('        let mut length = 0;\n        while length < buffer.len()', '        let mut length = 0;\n        let input_fn=reader();\n        while length < buffer.len()').replace('= read_chunk(&mut buffer[length..])','= read_chunk(input_fn, &mut buffer[length..])')
    if 'sig' in arm:
        s=s.replace('libc::sigaction(libc::SIGPIPE','action()(libc::SIGPIPE')
    if 'write' in arm:
        s=s.replace('libc::write(', 'writer()(')
    return s

if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),change)
