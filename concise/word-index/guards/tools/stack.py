"""Measure the coupled cost of input prefix and vector storage. Development only."""
from inline import change,host,compile_group,Path,sys
def apply(s,arm,kind):
    if arm=='base':return s
    s=change(s,'inline-pool-direct',kind)
    main=host.host/'src/stack.rs'
    storage=host.host/'src/storage.rs'
    if 'reader' in arm:
        main.write_text(main.read_text().replace('INLINE_STDIN_BYTES: usize = 16 * 1024','INLINE_STDIN_BYTES: usize = 64 * 1024'))
    if 'buffer' in arm:
        storage.write_text(storage.read_text().replace('const BYTES: usize = 64 * 1024','const BYTES: usize = 256 * 1024'))
    if 'mem' in arm:
        s=s.replace('mech_thin_prebuilt, mech_thin_inline_input, not(mech_thin_direct_line)','mech_thin_prebuilt, mech_thin_inline_input, mech_thin_direct_line')
        s=s.replace('mech_thin_inline_input,\n        not(mech_thin_direct_line)\n','mech_thin_inline_input,\n        mech_thin_direct_line\n')
    return s
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),apply)
