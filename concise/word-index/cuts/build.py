"""Hold the original program and host fixed and change speculative exit placement."""
import check
import csv
import json
import os
import re
import runpy
import sys
import subprocess
from pathlib import Path
from types import SimpleNamespace

root,workspace=map(lambda s:Path(s).resolve(),sys.argv[1:3])
compiler=root/'compiler'
original=json.loads((root.parent/'early/builds.json').read_bytes())['cases']['08-short']
seven=runpy.run_path(str(check.QUAL / 'seven-days/check.py'))
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('variant instructions stack_refs fsqrt app_bytes exe_bytes obj exe'.split())
arms=[]
images=set()
for label in ['stock','select','lane','pair','split','halves']:
    work=root/label
    work.mkdir()
    os.environ['MECH_EXPERIMENT_CHECK']=label
    with check.contextlib.redirect_stdout(sys.stderr):
        meta=check.build(8,'short',SimpleNamespace(work=work,mech=compiler,workspace=workspace))
    if label=='stock':
        assert meta==original
    else:
        assert dict(original,exe=meta['exe'],obj=meta['obj'],object_sha256=meta['obj'])==meta
    app=work/'08-short'
    obj=app/'solver.project/program.o'
    exe=app/'solver'
    lines=subprocess.check_output(['/usr/bin/otool','-tv',obj],text=True).splitlines()
    ins=[s for s in lines if re.match('^[0-9a-f]{16}',s)]
    out.writerow([label,len(ins),sum('[sp' in s for s in ins),sum('fsqrt' in s for s in ins),
                  obj.stat().st_size,exe.stat().st_size,meta['obj'],meta['exe']])
    with check.contextlib.redirect_stdout(sys.stderr):
        seven['run'](exe,8,seven['password'],40)
    assert check.sha(exe.read_bytes())==meta['exe']
    record=dict(compiler=check.sha(compiler.read_bytes()),variant=label,cases={'08-short':meta})
    (work/'builds.json').write_text(json.dumps(record,indent=2)+'\n')
    if meta['exe'] not in images:
        arms.append(label)
    images.add(meta['exe'])
(root/'actors.txt').write_text(' '.join(arms)+'\n')
