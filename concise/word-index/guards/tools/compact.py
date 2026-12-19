"""Gate on absence of text reservations and compare shorter stack prefixes."""
from variants import *
def change(src,arm,kind):
    root=host.host/'src'
    base=template/'src'
    layout=(base/'layout.rs').read_text()
    if 'bare' in arm:
        layout=layout.replace('cfg!(mech_thin_pair) { 0 }','true { 0 }').replace('cfg(mech_thin_pair)','cfg(all())').replace('cfg(not(mech_thin_pair))','cfg(any())')
    (root/'layout.rs').write_text(layout)
    if 'pad' in arm:
        main=root/(kind+'.rs')
        main.write_text(main.read_text().replace('INLINE_STDIN_BYTES: usize = 16 * 1024','INLINE_STDIN_BYTES: usize = 4 * 1024'))
    if 'heap' in arm and kind=='line_small':
        src=edit(src,arm,kind)
    return src
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    for p in source.glob('*/solver.project/src/main.rs'):
        assert 'const INLINE_TEXT_SLOTS: usize = 0;' in p.read_text()
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),change)
