"""Prepare an off/on compiler experiment from the unchanged base tree."""
from pathlib import Path
import difflib,sys

ROOT=Path(__file__).resolve().parent
C=Path(sys.argv[1])
SRC=Path("hosts/gpu/src/native_artifact/program/thin")

def patch(name, transform):
    file=SRC/name
    old=(C/file).read_text()
    new=transform(old)
    assert new!=old
    print("".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
                                      "a/"+str(file),"b/"+str(file))),end="")

def expose(text):
    return text.replace("    ops: Vec<u32>,\n    source: Id,", "    pub(super) ops: Vec<u32>,\n    pub(super) source: Id,")

def emit(text):
    a=text.index("        let mut all = f.body.b.ins()")
    b=text.index("        let remaining = f.body.b.use_var(fuel);",a)
    return text[:a]+'''        let (all,failed,indices) = if self.supports_pairs(f)
            && std::env::var_os("MECH_TEST_LANE_PAIRS").is_some() {
            self.paired(f,&states)?
        } else {
'''+text[a:b]+'''            (all,failed,indices)
        };
'''+text[b:]+"\n"+(ROOT/"pairs.rs").read_text()

patch("flow_numeric_bounds.rs",expose)
patch("flow_join_batches.rs",emit)
