"""Screen alternative allocation policies at fixed program ABI and capacity."""
from variants import *
def change(source,arm,kind):
    if kind=='line_small':
        return edit(source,arm,kind)
    assert kind=='stack'
    if arm in ('base','heap'):return edit(source,arm,kind)
    b=host.host/'stack'/'build.rs'
    extra='println!("cargo:rustc-cfg=mech_thin_inline_input");\n'
    if 'pool' in arm:extra+='println!("cargo:rustc-cfg=mech_thin_scoped");\n'
    initial=b.read_text().split('println!("cargo:rustc-cfg=mech_thin_prebuilt");')[0]
    b.write_text(initial+'println!("cargo:rustc-cfg=mech_thin_prebuilt");\n'+extra+'}\n')
    source=source.replace('mech_thin_inline_input, any(mech_thin_direct_line, mech_thin_scoped)','mech_thin_inline_input')
    if 'direct' in arm:
        source=source.replace('all(mech_thin_inline_input, not(mech_thin_direct_line)), mech_thin_pair','mech_thin_pair')
    if 'system' in arm:
        source=source.replace('mech_thin_prebuilt, mech_thin_inline_input, not(mech_thin_direct_line)','mech_thin_prebuilt, mech_thin_inline_input, mech_thin_direct_line')
        source=source.replace('mech_thin_inline_input,\n        not(mech_thin_direct_line)\n','mech_thin_inline_input,\n        mech_thin_direct_line\n')
    return source

if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),change)
