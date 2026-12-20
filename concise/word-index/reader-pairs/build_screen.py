"""Historical diagnostic variants. The shipped change is built in build_hosts.py."""
from variants import host,sha
from pathlib import Path
import os,shutil,sys,subprocess as sp,json
source,template=map(lambda p: Path(p).resolve(),sys.argv[1:3])
target=Path('dev').resolve()
target.mkdir(exist_ok=True)
host.host=target/'template'
if not host.host.exists():shutil.copytree(template,host.host,ignore=shutil.ignore_patterns('target'))
cases=json.loads((source/'builds.json').read_bytes())['cases']
host.days.update({'01':'small','08':'line_small'})
def edit(s,arm,f):
    if arm in ('split','both'):
        if f=='small.rs':
            s=s.replace('    let compare = |&left: &u64, &right: &u64| {','    #[inline(never)]\n    fn compare(order: &[(&[u64], bool)], left:u64, right:u64) -> Ordering {')
            s=s.replace('indices.sort_unstable_by(compare);','indices.sort_unstable_by(|&l,&r| compare(order,l,r));')
        if f=='flow.rs':
            s=s.replace('#[inline]\nfn next_ascii_line', '#[inline(never)]\nfn next_ascii_line')
            for name in ['ascii_decimal_suffix','last_ascii_word']:
                s=s.replace('#[inline]\nfn '+name,'fn '+name)
                s=s.replace('fn '+name+'(', '#[inline(never)]\nfn '+name+'(')
    if arm in ('cold','lean','boundary'):
        if f in ('small.rs','line_small.rs'):
            s=s.replace('    fn fail(&mut self, reason:', '    #[cold]\n    #[inline(never)]\n    fn fail(&mut self, reason:')
        if f=='process.rs':
            s=s.replace('    fn system_error(errno:', '    #[cold]\n    #[inline(never)]\n    fn system_error(errno:')
    if arm in ('flat','lean') and f=='layout.rs':
        s=s.replace('if cfg!(mech_thin_pair) { 0 }', 'if cfg!(any(mech_thin_pair, mech_thin_inline_input)) { 0 }')
        s=s.replace('#[cfg(mech_thin_pair)]','#[cfg(any(mech_thin_pair, mech_thin_inline_input))]').replace('#[cfg(not(mech_thin_pair))]','#[cfg(not(any(mech_thin_pair, mech_thin_inline_input)))]')
    if arm in ('scan','boundary') and f in ('small.rs','line_small.rs'):
        assert s.count('let ascii = bytes.is_ascii();')==1
        s=s.replace('let ascii = bytes.is_ascii();','let ascii = bytes.iter().fold(0u8, |bits, &b| bits | b).is_ascii();')
    return s
import inspect
old=host.compile
for arm in sys.argv[3:]:
    out=target/arm
    out.mkdir()
    host.compile=old
    if arm in ('outline','both','sized'):
        flag='-Copt-level=s' if arm=='sized' else '-Cllvm-args=-enable-machine-outliner=always'
        src=inspect.getsource(old)
        marker="=/mech/thin-runtime'"
        assert src.count(marker)==1
        exec(src.replace(marker,"=/mech/thin-runtime\\x1f"+flag+"'"),vars(host))
    for d, kind in host.days.items():
        for f in [kind+'.rs','flow.rs','storage.rs','process.rs','decimal_lines.rs','layout.rs']:
            s=(template/'src'/f).read_text()
            (host.host/'src'/f).write_text(edit(s,arm,f))
        obj=host.compile(kind,out)
        wd=out/(d+'-short')
        wd.mkdir()
        host.link(d,wd,obj,source)
        if arm in ('flat','lean'):assert (wd/'layout').read_bytes()[16:]==bytes(8)
        print((wd/'solver').stat().st_size,sha(wd/'host.o')==cases[wd.name]['prebuilt_host_sha256'],flush=True)
        print(sp.check_output(['size',wd/'solver'],text=True).splitlines()[-1][:48],flush=True)
