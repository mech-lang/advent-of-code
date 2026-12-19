"""Build experimental variants of the unchanged Mech comprehension. Only the constant placement or ILP setting varies."""
from pathlib import Path
from types import SimpleNamespace
import json, sys, subprocess as sp, runpy, os, re, csv, hashlib
import check
V=Path(sys.argv[1])
C=Path(sys.argv[2])
one=V/'compiler-lanes'
case='08-short'
baseline=json.loads((V/'frame/builds.json').read_bytes())['cases'][case]
seven=runpy.run_path(str(check.QUAL / 'seven-days/check.py'))
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('name lanes alignment entry_instructions stack_refs fsqrts app_obj_size executable_size program_object exe'.split())
for label,lanes,alignment in [('lanes',4,'default'),('twowide',2,'default'),('scalar',1,'default'),('octet',8,'default'),('row',4,'row'),('page',4,'page')]:
    work=V/label
    if label!='lanes':
        os.environ.update(EXPERIMENTAL_BATCH_WIDTH=str(lanes),EXPERIMENTAL_TABLE_ALIGN=alignment)
        work.mkdir()
        with check.contextlib.redirect_stdout(sys.stderr):
            meta=check.build(8,'short',SimpleNamespace(work=work,mech=one,workspace=C))
        (work/'builds.json').write_text(json.dumps(dict(cases={case:meta},compiler=check.sha(one.read_bytes()),lanes=lanes,alignment=alignment),indent=2)+'\n')
    else:
        meta=json.loads((work/'builds.json').read_bytes())['cases'][case]
        assert meta==baseline
    allowed={'exe','object_sha256','obj'}
    assert all(k in allowed or v==baseline[k] for k,v in meta.items()),meta
    exe=work/case/'solver'
    obj=work/case/'solver.project/program.o'
    ins=[line for line in sp.check_output(['/usr/bin/otool','-tv',obj],text=True).splitlines() if re.match('^[0-9a-f]{16}',line)]
    out.writerow([label,lanes,alignment,len(ins),sum('[sp' in x for x in ins),sum('fsqrt' in x for x in ins),obj.stat().st_size,exe.stat().st_size,meta['obj'],meta['exe']])
    with check.contextlib.redirect_stdout(sys.stderr):
        seven["run"](exe,8,seven["password"],40)
    assert check.sha(exe.read_bytes())==meta['exe']
