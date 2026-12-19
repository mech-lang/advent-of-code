from pathlib import Path
import hashlib,json,re,subprocess,sys,struct
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def links(source,target,hostdir):
    cases=json.load(open(source/'builds.json'))['cases']
    hosts={digest(f):f for f in hostdir.glob('thin-*.o')}
    for k,c in cases.items():
        if c['day'] not in [1,2,3,4,11]: continue
        project=source/k/'solver.project'
        host=hosts[c['prebuilt_host_sha256']]
        native=(project/'src/main.rs').read_text()
        sizes=[int(re.findall(r'^const '+v+r': usize = (\d+);$', native,re.MULTILINE)[0]) for v in ('VALUE_SLOTS','OUTPUT_LINES','INLINE_TEXT_SLOTS')]
        layout=struct.pack('<3Q',*sizes)
        cluster=host.stem=='thin-line_small'
        line='line_' in host.name
        entry='_mech_standalone_line_entry' if line else '_mech_standalone_entry'
        obj=project/'program.o'
        assert c['obj']==digest(obj)
        for variant in ('base','lazy','classic','classic-lazy'):
            wd=target/variant/k
            wd.mkdir(parents=True,exist_ok=False)
            (wd/'layout').write_bytes(layout)
            (wd/'order').write_text('_main\n'+entry+'\n')
            (wd/'host.o').write_bytes(host.read_bytes())
            (wd/'app').mkdir()
            (wd/'app/program.o').write_bytes(obj.read_bytes())
            flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
                   '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols',
                   '-Wl,-sectcreate,__TEXT,__mech_layout,layout']
            if 'classic' in variant:flags+=['-Wl,-ld_classic']
            if 'lazy' in variant:flags[4]='-Wl,-dead_strip,-dead_strip_dylibs,-no_fixup_chains'
            if cluster or variant in ('front','both'):flags+=['-Wl,-order_file,order','app/program.o','host.o']
            else:flags+=['host.o','app/program.o']
            subprocess.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin'},check=True,cwd=wd)
            exe=(wd/'linked').rename(wd/'solver')
            exe.chmod(0o555)
            print(k,variant,digest(exe),exe.stat().st_size)
            if variant=='base':assert digest(exe)==c['exe']
if __name__=='__main__':links(*map(Path,sys.argv[1:]))
