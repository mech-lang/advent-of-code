"""Same authorized direct output pipeline with alternative generic short transfer strategies."""
from variants import *
import text_arms
from pathlib import Path

def apply(s,arm):
    if arm=='system':
        s=s.replace('mech_thin_prebuilt, mech_thin_inline_input)))]','mech_thin_prebuilt, mech_thin_inline_input, not(mech_thin_direct_line)))]')
        return s.replace('        mech_thin_inline_input\n    ))]\n    mod transfers','        mech_thin_inline_input,\n        not(mech_thin_direct_line)\n    ))]\n    mod transfers')
    if arm in ['octets','quad','short']:
        test={'octets':8,'quad':4,'short':16}[arm]
        label={'octets':5,'quad':6,'short':4}[arm]
        before='_memcpy:\n    cmp x2, #4, lsl #12'
        assert s.count(before)==1
        s=s.replace(before,f'''_memcpy:
    mov x3, x0
    cmp x2, #{test}
    b.lo {label}f
    cmp x2, #4, lsl #12''')
        s=s.replace('windows.\n    mov x3, x0\n    cmp x2, #128','windows.\n    cmp x2, #128')
        if arm=='short':s=s.replace('    b.lo 4f\n    cmp x2, #4, lsl #12','    b.lo Lmech_short\n    cmp x2, #4, lsl #12').replace('    tbz x2, #3, 5f','Lmech_short:\n    tbz x2, #3, 5f',1)
        return s
    raise ValueError(arm)

def build(new,old,target):
    source=Path('streaming').resolve()
    case=target/'programs'/'transform-short'
    case.mkdir(parents=True)
    os.symlink(source/'frame.project',case/'solver.project')
    os.symlink(source/'frame',case/'solver')
    host.days['transform']='line_small'
    host.days['08']='line_small'
    host.host=target/'template'
    shutil.copytree(new,host.host,ignore=shutil.ignore_patterns('target'))
    pins={}
    for arm in text_arms.arms:
        out=target/arm
        out.mkdir()
        if arm in ['base','direct']:
            obj=((old if arm=='base' else new).parent/'thin-line_small.o').read_bytes()
        else:
            src=apply((new/'src/process.rs').read_text(),arm)
            assert src!=(new/'src/process.rs').read_text()
            (host.host/'src/process.rs').write_text(src)
            obj=host.compile('line_small',out)
        for k,d in [('transform',case.parent),('08',Path('frame').resolve())]:
            wd=out/(k+'-short')
            wd.mkdir()
            host.link(k,wd,obj,d)
            if arm=='direct':
                actual=source/'direct' if k=='transform' else Path('direct/08-short/solver')
                assert sha(actual)==sha(wd/'solver')
            if k=='transform':
                pins[arm]={'exe':sha(wd/'solver'),'obj':sha(wd/'app/program.o'),'host':sha(wd/'host.o')}
    (target/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
if __name__=='__main__':
    text_arms.arms=['base','direct','system','octets','quad','short']
    if sys.argv[1]=='build':
        build(*map(lambda v: Path(v).resolve(),sys.argv[2:]))
    else:
        getattr(text_arms,sys.argv[1])(Path(sys.argv[2]).resolve())
