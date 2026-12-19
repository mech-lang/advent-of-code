"""Instrument the host's linked read/write calls and its deferred writev call."""
from pathlib import Path
import json,os,shutil,subprocess as sp,sys
from variants import sha
import trace_build

HERE=Path(__file__).resolve().parent
KEY='08-short'
def rebuild(old,root):
    root.mkdir(parents=True)
    previous=json.loads((old/'ids.json').read_bytes())
    updated={}
    for arm,data in previous.items():
        source=old/'traces'/arm/'base'/KEY
        dest=root/'traces'/arm/'base'/KEY
        dest.mkdir(parents=True)
        for name in ('solver','host.o','order','layout','app/program.o'):
            if name in data:
                assert sha(source/name)==data[name]
            (dest/name).parent.mkdir(exist_ok=True)
            shutil.copyfile(source/name,dest/name)
        sp.run([os.getenv('OBJCOPY','/opt/homebrew/opt/llvm/bin/llvm-objcopy'),
                '--redefine-sym=_read=_bench_input','--redefine-sym=_write=_bench_output',
                '--redefine-sym=_dlsym=_bench_lookup','host.o','monitor.o'],cwd=dest,check=True)
        args=['/usr/bin/cc','-O2','-Wall','-Wextra','-Werror','-std=c11','-arch','arm64',
              '-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load',
              '-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout',
              '-Wl,-order_file,order','app/program.o','monitor.o','-Wl,-e,_trace_main',
              '-I',trace_build.HERE,HERE/'vectors.c','-o','trace']
        sp.run(args,cwd=dest,check=True,env={'PATH':'/usr/bin:/bin','TMPDIR':str(dest)})
        updated[arm]={k:sha(dest/k) for k in data}
        for name in ('solver','host.o','app/program.o'):
            assert updated[arm][name]==data[name]
    shutil.copyfile(old/'checks.csv',root/'checks.csv')
    (root/'ids.json').write_text(json.dumps(updated,indent=2)+'\n')
if __name__=='__main__':rebuild(*(Path(p).resolve() for p in sys.argv[1:]))
