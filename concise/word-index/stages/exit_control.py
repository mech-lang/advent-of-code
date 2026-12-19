from pathlib import Path
import sys,hashlib,subprocess as sp,shutil
here=Path(__file__).resolve().parent
source,out=map(lambda p:Path(p).resolve(),sys.argv[1:3])
for d in sorted(source.iterdir()):
    for arm in ('base','call','libc','quick'):
        wd=out/arm/d.name
        wd.mkdir(parents=True)
        flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
               '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load',
               '-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout']
        flags+=['-Wl,-order_file,order','app/program.o','host.o'] if (d/'order').exists() else ['host.o','app/program.o']
        if arm!='base': flags+=['-Wl,-e,_diagnostic_entry','-O2','-D'+arm.upper(),here/'stop.c']
        sp.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin','TMPDIR':str(wd)},cwd=d,check=True,stderr=sp.PIPE)
        exe=(d/'linked').rename(wd/'solver')
        exe.chmod(0o555)
        if arm=='base': assert exe.read_bytes()==(d/'solver').read_bytes()
        print(d.name,arm,hashlib.sha256(exe.read_bytes()).hexdigest())
