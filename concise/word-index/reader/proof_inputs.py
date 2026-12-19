"""Compile the actual linear optimization, definitions and unit tests against the release engine."""
from pathlib import Path
import sys,subprocess,tempfile
source,target=map(lambda p:Path(p).resolve(),sys.argv[1:])
program=source/'hosts/gpu/src/native_artifact/program'
body=(program/'thin.rs').read_text()
body=body[body.index('// Registers refer'):].replace('pub(super)','pub(crate)')
body=body[:body.index('impl Helper {')]+body[body.index('enum Step {'):]
opt=(program/'thin/optimize.rs').read_text()
deps=target/'release/deps'
engine,=deps.glob('libmech_engine-*.rlib')
with tempfile.TemporaryDirectory() as td:
    base=Path(td)
    (base/'optimize.rs').write_text(opt)
    (base/'test.rs').write_text('#![allow(dead_code)]\n'+body+'\nmod optimize;\n')
    subprocess.run(['rustc','--edition=2024','-Dwarnings','--test','test.rs','--extern',f'mech_engine={engine}',
                    '-L',f'dependency={deps}','-o','check'],cwd=base,check=True)
    subprocess.run(['./check','--test-threads=1'],cwd=base,check=True)
