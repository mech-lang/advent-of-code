"""Test loader and allocator tradeoffs on each small-host client."""
from variants import *
import variants
sys.path.insert(0,str(Path(host_replay.__file__).resolve().parent.parent/'screen'))
from loader import late
def change(s, arm):
    if arm=='base':return s
    if 'arena' not in arm:
        s=customize(s,'system')
        if 'free' in arm:
            s=s.replace('allocator_api::free(address.cast())','deferred::free(address.cast())')
        if 'dynamic' in arm:
            s=s.replace('libc::realloc(address.cast(), size)','deferred::realloc(address.cast(), size)')
    if 'late' in arm:
        s=late(s)
    if 'finish' in arm:
        s=s.replace('        super::run().into()', '        deferred::exit(super::run().into())')
    return s
if __name__=='__main__':
    root,template,images,fixtures=[Path(p).resolve() for p in sys.argv[1:5]]
    arms=sys.argv[5:]
    variants.customize=change
    prepare(root,template,images,arms)
    with (root/'timing.csv').open('x') as out:
        subprocess.run([sys.executable,'-B',H/'linker/trial.py',root,fixtures,*arms],stdout=out,check=True)
