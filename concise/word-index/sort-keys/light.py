"""Run the proof unit tests without building the unrelated full stdlib dev dependencies."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

def run(repo,engine):
    base=repo/'hosts/gpu/src/native_artifact/program'
    source=(base/'thin.rs').read_text()
    start=source.index('enum Arg {')
    first=source.rindex('#[derive(',0,start)
    last=source.index('\n}',source.index('struct WordRange {',start))+2
    unit=base/'thin/sort_keys.rs'
    code='#![allow(dead_code)]\n'+source[first:last]+'\n#[path='+json.dumps(str(unit))+']\nmod sort_keys;\n'
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/'suite.rs').write_text(code)
        subprocess.run(['rustc','--edition=2024','--test','-Dwarnings','--extern','mech_engine='+str(engine),
                        '-L','dependency='+str(engine.parent),str(path/'suite.rs'),'-o',str(path/'suite')],check=True)
        p=subprocess.run([path/'suite','--test-threads=1'],text=True,stdout=subprocess.PIPE,check=True)
        if p.stdout.count(' ... ok\n')!=3 or 'test result: ok. 3 passed; 0 failed' not in p.stdout:
            raise RuntimeError('unit test discovery')
        print(p.stdout,end='')

if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
