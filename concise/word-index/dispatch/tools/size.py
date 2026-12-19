"""Runtime code size on the released stack-host ABI; no change to user code."""
from variants import *
def change(src,arm,kind):
    manifest=host.host/'Cargo.toml'
    text=(template/'Cargo.toml').read_text()
    if kind!='line_small':
        text+=f'\n[profile.release.package.{kind}]\nopt-level = 2\n'
    if arm!='base':
        before,after=text.split(f'[profile.release.package.{kind}]\n')
        after=after.split('\n',1)[1]
        level='3' if 'speed' in arm else '"z"' if 'compact' in arm else '"s"' if 'smaller' in arm else '2'
        text=before+f'[profile.release.package.{kind}]\nopt-level = '+level+'\n'+after
    manifest.write_text(text)
    if 'heap' in arm and kind=='line_small':
        src=edit(src,arm,kind)
    if 'cold' in arm:
        path=host.host/'src'/(kind+'.rs')
        path.write_text(path.read_text().replace('#[inline]\nfn stdin_text','#[inline(always)]\nfn stdin_text'))
        src=src.replace('    fn read_prefixed(', '    #[cold]\n    #[inline(never)]\n    fn read_prefixed(')
    return src
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    compile_group(source,template,target,sys.argv[5:],sys.argv[4].split(','),change)
