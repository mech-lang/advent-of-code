"""Compare ordinary Mach-O link orders for inline prebuilt hosts."""
import hashlib,json,os,shutil,subprocess as sp,sys
from pathlib import Path
from variants import host,sha

flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout']
arms=['base','entry','imports','runtime']
def main(old,lib,dest):
    meta=json.loads((old/'builds.json').read_bytes())
    hosts={sha(p):p for p in lib.glob('thin-*.o')}
    data={}
    for key,record in meta['cases'].items():
        head=key[:2]
        kind=hosts[record['prebuilt_host_sha256']].stem[5:]
        if kind not in ('small','line_small','stream'):continue
        host.days[head]=kind
        base=dest/'base'/key
        base.mkdir(parents=True)
        host.link(head,base,hosts[record['prebuilt_host_sha256']].read_bytes(),old)
        program=base/'app/program.o'
        assert sha(program)==record['obj'] and sha(base/'solver')==record['exe']
        entry=json.loads((old/key/'solver.project/thin-bindings.json').read_bytes())['entry']
        refs=sp.check_output(['nm','-u',str(program)],text=True).splitlines()
        helpers=sorted({r.strip() for r in refs if r.strip().startswith('_mech_thin_')})
        data[key]={'host':kind,'entry':entry,'helpers':helpers,'base':record['exe']}
        for arm in arms[1:]:
            wd=dest/arm/key
            wd.mkdir(parents=True)
            for p in ['layout','host.o','app/program.o']:
                (wd/p).parent.mkdir(exist_ok=True)
                shutil.copyfile(base/p,wd/p)
            order=['_main','_'+entry]
            if arm=='imports':order+=helpers
            if arm=='runtime':order=['_main']+helpers+['_'+entry]
            (wd/'order').write_text('\n'.join(order)+'\n')
            objects=['app/program.o','host.o'] if kind=='line_small' else ['host.o','app/program.o']
            sp.run(flags+['-Wl,-order_file,order',*objects,'-o','linked'],cwd=wd,env={'PATH':'/usr/bin:/bin'},check=True,stderr=sp.PIPE)
            image=(wd/'linked').rename(wd/'solver')
            image.chmod(0o555)
            data[key][arm]=sha(image)
        print(key,kind,[(arm,data[key][arm][:12]) for arm in arms])
    (dest/'images.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
