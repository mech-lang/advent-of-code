"""Check a runtime with inline input and no invocation word pool."""
from variants import *
def change(s,arm,kind):
    path=host.host/kind/'build.rs'
    text=(template/kind/'build.rs').read_text()
    if 'stream' in arm:
        line='println!("cargo:rustc-cfg=mech_thin_scoped");'
        assert line in text
        path.write_text(text.replace(line,''))
        old='target_arch = "aarch64", mech_thin_inline_input, any(mech_thin_direct_line, mech_thin_scoped)'
        assert old in s
        s=s.replace(old,'target_arch = "aarch64", mech_thin_inline_input, any(mech_thin_prebuilt, mech_thin_direct_line, mech_thin_scoped)')
    else:
        path.write_text(text)
    return s
if __name__=='__main__':
    source,template,target=map(lambda s: Path(s).resolve(),sys.argv[1:])
    compile_group(source,template,target,['base','stream'],['small'],change)
