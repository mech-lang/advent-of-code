"""Rebuild all seven programs and verify their native images against the sealed study."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'generality'))
from relink import relink, require


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    opt=argparse.ArgumentParser(description=__doc__)
    opt.add_argument('compiler',type=Path)
    opt.add_argument('workspace',type=Path)
    opt.add_argument('hosts',type=Path)
    opt.add_argument('output',type=Path)
    args=opt.parse_args()
    dst=args.output.resolve()
    dst.mkdir(parents=True,exist_ok=False)
    cli=args.compiler.resolve()
    plan=json.loads((here/'replay/plan.json').read_text())
    advent=here.parents[3]
    extra=json.loads((here/'slice01/plan.json').read_text())['cases']['s01']
    for code,c in sorted(plan['cases'].items())+[('slice',extra)]:
        if not code.startswith('s'):
            continue
        b=c['build']
        require(digest(cli)==b['compiler'],'compiler changed')
        day=c['day']
        folder=here/'programs'/f'day-{day:02}'
        src,=(f for f in folder.glob('*.mec') if digest(f)==b['source'])
        # Day 5 imports the project namespace from its original directory.
        if day==5:
            src=advent/'day-05'/'fast.mec'
        cfg=folder/'run.mcfg'
        require(digest(src)==b['source'] and digest(cfg)==b['config'],'changed source or configuration')
        exe=dst/('m1-fast' if code=='slice' else f'm{day}-final')
        command=[cli,'build','--backend','cranelift','--host','thin','--offline','--keep-project',
                 '--workspace-root',args.workspace.resolve(),'--config',cfg,'--out',exe,src]
        subprocess.run(command,check=True,cwd=advent,stdout=subprocess.DEVNULL,
                       env=dict(os.environ,RUSTUP_TOOLCHAIN='1.98.0',CARGO_NET_OFFLINE='true'))
        project=exe.with_suffix('.project')
        meta=json.loads((project/'source-provenance.json').read_bytes())
        require(bytes(meta['roots'][0]['source_utf8_bytes'])==src.read_bytes(),'source provenance')
        result=relink(exe,args.hosts.resolve(),'standard',b['exe'])
        require(result['program']==b['obj'] and result['host_sha256']==b['prebuilt_host_sha256'],'relink mismatch')
        print(code,result['exe'])
    subprocess.run([sys.executable,'-B',here/'check.py',dst],check=True)
    sys.path.insert(0,str(here))
    from check import inventory, trials, run
    for fn in (inventory,trials):
        run(dst/'m1-fast',1,fn,40)


if __name__=='__main__':
    main()
