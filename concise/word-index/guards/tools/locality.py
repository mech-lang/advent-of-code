"""Linking-only study. No section, header, input, or safety patching."""
from variants import *
def run(source,template,target,names,arms):
    hosts={sha(p):p for p in template.parent.glob('thin-*.o')}
    for key,meta in json.loads((source/'builds.json').read_bytes())['cases'].items():
        obj=hosts[meta['prebuilt_host_sha256']]
        kind=obj.stem[5:]
        if kind not in names: continue
        day=key[:2]
        host.days[day]=kind
        wd=target/'base'/key
        wd.mkdir(parents=True)
        host.link(day,wd,obj.read_bytes(),source)
        symbols=[s for s in sp.check_output(['nm','-u',wd/'app/program.o'],text=True).split() if s.startswith('_mech_thin_')]
        entry='_mech_standalone_line_entry' if kind.startswith('line_') else '_mech_standalone_entry'
        for arm in arms[1:]:
            out=target/arm/key
            shutil.copytree(wd,out,ignore=shutil.ignore_patterns('solver'))
            minos={'recent':'26.0','compat':'12.0','recent-eager':'26.0'}.get(arm,'11.0.0')
            flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min='+minos,'-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout','-Wl,-map,map']
            if arm=='recent-eager':
                flags+=['-Wl,-no_fixup_chains']
            if arm.startswith('cluster') or kind=='line_small':
                extra=[]
                if arm.startswith('cluster'):
                    extra=sorted(symbols,key=lambda s: (not 'stdin' in s,s))
                (out/'order').write_text('\n'.join(['_main',entry]+extra)+'\n')
                flags+=['-Wl,-order_file,order']
            flags+=['app/program.o','host.o'] if kind=='line_small' or arm=='cluster' else ['host.o','app/program.o']
            sp.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin'},check=True,cwd=out,stderr=sp.PIPE)
            exe=(out/'linked').rename(out/'solver')
            exe.chmod(0o555)
            print(arm,day,sha(exe),exe.stat().st_size)
if __name__=='__main__':
    source,template,target=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    run(source,template,target,sys.argv[4].split(','),sys.argv[5:])
