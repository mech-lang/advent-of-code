"""Run the production image predicate and unit test with cached release dependencies."""
from pathlib import Path
import sys,subprocess as sp,itertools,tempfile
source=(Path(sys.argv[1])/'src/cli/commands/link_thin.rs').read_text()
libs=Path(sys.argv[2]).absolute()/'release/deps'
with tempfile.TemporaryDirectory() as root:
    d=Path(root)
    code=source[source.index('fn read_only_image('):source.index('pub(super) fn link(')]
    tests=source[source.index('#[cfg(test)]\n#[test]\nfn frame_choice_checks_final_permissions'):]
    (d/'probe.rs').write_text("use std::{fs,process::Command};\n"+code+tests)
    for dep,tf in itertools.product(libs.glob('libobject-*.rlib'),libs.glob('libtempfile-*.rlib')):
        r=sp.run(['rustc','--test','--edition=2024','-L',f'dependency={libs}','--extern',f'object={dep}','--extern',f'tempfile={tf}','probe.rs'],cwd=d,capture_output=True)
        if r.returncode==0: break
        if b'E0514' not in r.stderr:print(r.stderr.decode(),file=sys.stderr)
    else:
        print(r.stderr.decode(),file=sys.stderr)
        raise SystemExit(1)
    sp.run(['./probe'],check=True,cwd=d)
