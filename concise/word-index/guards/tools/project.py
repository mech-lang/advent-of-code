"""Development ablation of the ASCII map helpers."""
from variants import *

def mapped(s, arm):
    if arm=='base':return s
    start=s.index('unsafe extern "C" fn mech_thin_map_ascii(')
    if 'local' in arm:
        s=s[:start]+s[start:].replace('let mut words = Vec::new();','let mut words = ctx.pool.vector();').replace('super::storage::adopt(words)','words')
    if 'batch' in arm:
        before='''        for &byte in bytes {
            let index = usize::from(byte);
            if index >= 128 || keys[index / 64] & (1u64 << (index % 64)) == 0 {
                return ctx.fail("map lookup did not find a key");
            }
            words.push(table[index]);
        }'''
        after='''        let old = words.len();
        for (&byte, slot) in bytes.iter().zip(&mut words.spare_capacity_mut()[..bytes.len()]) {
            let index = usize::from(byte);
            if index >= 128 || keys[index / 64] & (1u64 << (index % 64)) == 0 {
                return ctx.fail("map lookup did not find a key");
            }
            slot.write(table[index]);
        }
        // SAFETY: the reserve check above covers the slice, and each
        // output position has been written once after a successful lookup.
        unsafe { words.set_len(old + bytes.len()) };'''
        assert s.count(before)==1
        s=s.replace(before,after)
    return s

def stage(source,template,target,arms,kind):
    target.mkdir(mode=0o700)
    host.host=target/'template'
    shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
    cases=json.loads((source/'builds.json').read_bytes())['cases']
    anchor=template.parent/('thin-'+kind+'.o')
    for key,meta in cases.items():
        if meta['prebuilt_host_sha256']==sha(anchor):
            assert sha(source/key/'solver.project/program.o')==meta['obj']
            host.days[key[:2]]=kind
    assert host.days
    text=(template/'src/text.rs').read_text()
    for arm in arms:
        out=target/arm
        out.mkdir()
        (host.host/'src/text.rs').write_text(mapped(text,arm))
        obj=anchor.read_bytes() if arm=='base' else host.compile(kind,out)
        for day in sorted(host.days):
            wd=out/(day+'-short')
            wd.mkdir()
            host.link(day,wd,obj,source)

if __name__=='__main__':
    stage(*[Path(p).resolve() for p in sys.argv[1:4]],sys.argv[4:],'small')
