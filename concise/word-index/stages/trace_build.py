"""Measure read and write boundaries on copies of complete, validated release builds."""
from pathlib import Path
import os, sys, json, shutil, subprocess as sp, hashlib
from variants import host,sha

HERE=Path(__file__).resolve().parent

def build(work,template,output,keys):
    builds=json.loads((work/'builds.json').read_bytes())['cases']
    kinds={sha(p):p.stem[5:] for p in template.parent.glob('thin-*.o')}
    root=output/'base'
    root.mkdir(parents=True)
    for k in keys:
        entry=builds[k]
        wd=root/k
        wd.mkdir()
        kind=kinds[entry['prebuilt_host_sha256']]
        assert kind in ('small','line_small')
        host.days[k[:2]]=kind
        host.link(k[:2],wd,(template.parent/('thin-'+kind+'.o')).read_bytes(),work)
        assert sha(wd/'solver')==entry['exe']
        assert sha(wd/'app/program.o')==entry['obj']
        assert sha(wd/'host.o')==entry['prebuilt_host_sha256']
        sp.run([os.getenv('OBJCOPY','/opt/homebrew/opt/llvm/bin/llvm-objcopy'),
                '--redefine-sym=_read=_bench_input','--redefine-sym=_write=_bench_output',
                'host.o','monitor.o'],cwd=wd,check=True)
        args=['/usr/bin/cc','-O2','-Wall','-Wextra','-Werror','-std=c11','-arch','arm64',
              '-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load',
              '-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout']
        args+=['-Wl,-order_file,order','app/program.o','monitor.o'] if kind=='line_small' else ['monitor.o','app/program.o']
        sp.run(args+['-Wl,-e,_trace_main',HERE/'stages.c','-o','trace'],cwd=wd,check=True,
               env={'PATH':'/usr/bin:/bin','TMPDIR':str(wd)})
        (wd/'trace').chmod(0o555)
        print(k,sha(wd/'trace'))

if __name__=='__main__':
    build(*[Path(a).resolve() for a in sys.argv[1:4]], sys.argv[4:])
