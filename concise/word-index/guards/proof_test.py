"""Run the compiler's integer relation pass and its real JIT tests against cached Cranelift."""
from hashlib import sha256
from itertools import product
import json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
cfg=Path(sys.argv[1]).resolve()/'hosts/gpu/src/native_artifact/program/codegen/cfg_cleanup'
deps=Path(sys.argv[2]).resolve()/'release/deps'
def read(name):
    f=cfg/name
    print(name,sha256(f.read_bytes()).hexdigest())
    return f.read_text()
words=read('word_ranges/mod.rs')
words=words[words.index('use cranelift_codegen::ir::'):words.index('#[cfg(test)]')]
masked=read('boolean_conditions/mod.rs').split('fn literal(')[0]
pred=read('current_predicates/mod.rs')
pred=pred[pred.index('fn incoming('):pred.index('pub(super) fn fold(')]
bounds=read('window_bounds/mod.rs')
bounds=bounds[bounds.index('use super::{masked_integer_comparison'):bounds.index('fn length_test(')]
relations=read('current_predicates/relations/mod.rs')
relations=relations.replace('use crate::native_artifact::codegen::compilation_inputs::CompilationInputs;','')
relations=relations[:relations.index('pub(in super::super) fn fold(')]+relations[relations.index('/// Run on sealed SSA'):relations.index('#[cfg(test)]')]
tests=read('current_predicates/relations/complement_tests.rs')
code="""#![allow(unused_imports,dead_code)]
mod native_artifact {pub mod program { mod cfg_cleanup {
mod word_ranges {
"""+words+"""
}
mod boolean_conditions {
"""+masked+"""
}
use boolean_conditions::masked_integer_comparison;
mod window_bounds {
"""+bounds+"""
}
mod current_predicates {
use cranelift_codegen::{flowgraph::ControlFlowGraph, ir::{Block,Function,InstructionData as Data,Value}};
"""+pred+"""
mod relations {
"""+relations+"""
mod complement_tests {
"""+tests+"""
}
}
}
}}}
"""
names=['cranelift_'+x for x in ('codegen','frontend','module','jit')]
libs=[sorted(deps.glob(f'lib{name}-*.rlib'),key=lambda p:-p.stat().st_mtime_ns) for name in names]
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.rs'
    path.write_text(code)
    for group in product(*libs):
        cmd=['rustc','--edition=2024','--test','-Copt-level=1','-L',f'dependency={deps}',str(path)]
        for name,p in zip(names,group,strict=True):
            cmd.extend(['--extern',f'{name}={p}'])
        result=subprocess.run([*cmd,'--emit=metadata'],cwd=tmp,capture_output=True)
        if result.returncode==0:break
    else:raise RuntimeError(result.stderr.decode()[:2000])
    for p in group:print(p.name,sha256(p.read_bytes()).hexdigest())
    binary=Path(tmp)/'proof'
    subprocess.run([*cmd,'-o',binary],cwd=tmp,check=True)
    output=subprocess.check_output([binary,'--test-threads=1'],cwd=tmp,text=True)
    print(output.rstrip())
    assert '1 passed; 0 failed; 0 ignored' in output
