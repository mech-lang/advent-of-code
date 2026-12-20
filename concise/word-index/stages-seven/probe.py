"""Probe matrix and projection calls in a separate process after checking the baseline link."""
from pathlib import Path
import json
import os
import re
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "boundaries"))
import build
import profile_calls as times

KEY = "07-short"
times.KEYS = (KEY,)
times.PRIOR = ROOT.parent / "bounds"


def compile_probe(apps, runtime, dest):
    control = times.inventory(times.PRIOR)[KEY]
    obj = runtime.parent / "thin-stack.o"
    path = dest / KEY
    path.mkdir(parents=True)
    build.host.days["07"] = "stack"
    build.host.link("07", path, obj.read_bytes(), apps)
    baseline = {field: build.sha(path / name) for field, name in (
        ("exe", "solver"), ("obj", "app/program.o"), ("prebuilt_host_sha256", "host.o"))}
    assert all(control[k] == v for k, v in baseline.items())
    src = runtime / "src"
    matrix = (src / "matrix.rs").read_text()
    data = "\n".join(p.read_text() for p in sorted(src.glob("*.rs")))
    for suffix in ("add", "subtract", "multiply_elements"):
        name = "mech_thin_matrix_" + suffix
        assert "binary!(" + name + "," in matrix
        data += matrix.split("macro_rules! binary {")[1].split("binary!(")[0].replace("$name", name)
    imports = sp.check_output(["nm","-u",path/"app/program.o"], text=True).split()
    names = sorted(n[1:] for n in imports if re.match(
        r"_mech_thin_(matrix_|flow_stdin_span|flow_string_distinct_matrix|text_row_column|flow_stdout)", n))
    build.TYPES.update({"[u64; 3]":"uint64_t","[u64; 4]":"uint64_t"})
    c = (build.HERE / "measure.c").read_text()
    c += "".join(build.wrapper(data,name,i+1) for i,name in enumerate(names))
    (path / "trace.c").write_text(c)
    copy = os.getenv("OBJCOPY", "/opt/homebrew/opt/llvm/bin/llvm-objcopy")
    sp.run([copy,"--redefine-sym=_read=_trace_input","--redefine-sym=_write=_trace_output",
            "host.o","runtime.o"], cwd=path,check=True)
    sp.run([copy,*(f"--redefine-sym=_{n}=_trace_{n}" for n in names),"app/program.o","object.o"],
           cwd=path,check=True)
    sp.run(["/usr/bin/cc","-O2","-Wall","-Wextra","-Werror","-std=c11","-arch","arm64",
            "-mmacosx-version-min=11.0.0","-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load",
            "-Wl,-x,-S,-no_exported_symbols","-Wl,-sectcreate,__TEXT,__mech_layout,layout",
            "runtime.o","object.o","-Wl,-e,_trace_main","trace.c","-o","trace"],
           cwd=path,check=True,env={"PATH":"/usr/bin:/bin","TMPDIR":str(path)})
    (path / "trace").chmod(0o555)
    probe = dict(release=baseline["exe"], image=build.sha(path / "trace"),
                 original=baseline["obj"],host=build.sha(obj),c=build.sha(path/"trace.c"),labels=names)
    (dest / "images.json").write_text(json.dumps({KEY:probe},indent=2)+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"build":compile_probe,"run":times.collect,"report":times.report}[sys.argv[1]](
        *(Path(a).resolve() for a in sys.argv[2:]))
