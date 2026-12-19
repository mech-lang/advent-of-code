"""Compare documented final-image linker options without changing objects."""
from variants import *
def build(source, dest, arms):
    for arm in arms:
        for wd in sorted(source.glob('*-short')):
            out=dest/arm/wd.name
            out.mkdir(parents=True)
            for f in ['layout','order','host.o']:
                if (wd/f).exists():shutil.copyfile(wd/f,out/f)
            shutil.copytree(wd/'app',out/'app')
            flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout']
            if arm in ('functions','lean'):flags+=['-Wl,-no_function_starts']
            if arm in ('code','lean'):flags+=['-Wl,-no_data_in_code_info']
            if (out/'order').exists():flags+=['-Wl,-order_file,order','app/program.o','host.o']
            else:flags+=['host.o','app/program.o']
            sp.run(flags+['-o','linked'],cwd=out,env={'PATH':'/usr/bin:/bin'},check=True,stderr=sp.PIPE)
            exe=(out/'linked').rename(out/'solver')
            exe.chmod(0o555)
            print(arm,wd.name,sha(exe),exe.stat().st_size)
            if arm=='base':assert sha(exe)==sha(wd/'solver')
if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
