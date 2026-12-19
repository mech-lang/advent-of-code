"""Separate the initial allocation path from growth, release and bulk transfers."""
from variants import *
import variants
def change(s,arm):
    if arm=='base':return s
    alloc,_,growth=arm.partition('-')
    s=customize(s,'heap' if alloc=='m' else 'system')
    if 'f' in growth:
        s=s.replace('allocator_api::free(address.cast())','deferred::free(address.cast())')
    if 'r' in growth:
        s=s.replace('allocator_api::realloc(address.cast(), new_size)','deferred::realloc(address.cast(), new_size)')
    if 's' in growth:
        s=s.replace('libc::sigaction(libc::SIGPIPE','deferred::sigaction(libc::SIGPIPE')
        s=s.replace('        deferred_function!(memcpy,','        deferred_function!(sigaction, c"sigaction", (sig: libc::c_int, new: *const libc::sigaction, old: *mut libc::sigaction) -> libc::c_int);\n        deferred_function!(memcpy,')
    return s
if __name__=='__main__':
    root,template,images,fixtures=[Path(p).resolve() for p in sys.argv[1:5]]
    arms=sys.argv[5:]
    variants.customize=change
    prepare(root,template,images,arms)
    with (root/'timing.csv').open('x') as out:
        subprocess.run([sys.executable,'-B',H/'linker/trial.py',root,fixtures,*arms],stdout=out,check=True)
