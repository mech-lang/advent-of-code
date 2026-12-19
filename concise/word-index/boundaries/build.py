"""Link timestamp probes against the unchanged application and prebuilt host."""
from pathlib import Path
import json
import os
import re
import subprocess as sp
import sys
from variants import host, sha

HERE = Path(__file__).resolve().parent
KEYS = ("01-short", "02-short", "08-short")
TYPES = {"u64": "uint64_t", "Handle": "uint64_t", "usize": "size_t",
         "i32": "int32_t", "i64": "int64_t", "u8": "uint8_t",
         "&mut Context": "void *", "&Context": "const void *"}


def ctype(t):
    if t.startswith(("*const ", "*mut ")):
        q, typ = t.split(" ", 1)
        item = "uint64_t" if typ == "[u64; 2]" else TYPES[typ]
        return ("const " if q == "*const" else "") + item + " *"
    return TYPES[t]


def wrapper(source, name, number):
    definition = re.search(r"fn " + name + r"\((.*?)\) -> ([^{]+)\{", source, re.S)
    args, result = definition.groups()
    result = ctype(result.strip())
    types = [ctype(item.split(":", 1)[1].strip()) for item in args.split(",") if item.strip()]
    params = ", ".join(t + " v" + str(i) for i, t in enumerate(types))
    values = ", ".join("v" + str(i) for i in range(len(types)))
    return f"""
extern {result} {name}({params});
{result} trace_{name}({params}) {{
    uint64_t begin = stamp();
    {result} value = {name}({values});
    record({number}, begin, stamp());
    return value;
}}
"""


def build(work, stock, dest):
    controls = json.loads((work / "builds.json").read_text())["cases"]
    kinds = {sha(p):p for p in stock.parent.glob("thin-*.o")}
    probes = {}
    objcopy = os.getenv("OBJCOPY", "/opt/homebrew/opt/llvm/bin/llvm-objcopy")
    for key in KEYS:
        case = controls[key]
        path = dest / key
        path.mkdir(parents=True)
        obj = kinds[case["prebuilt_host_sha256"]]
        kind = obj.stem[5:]
        assert kind in {"small", "stream", "line_small"}
        host.days[key[:2]] = kind
        host.link(key[:2], path, obj.read_bytes(), work)
        assert sha(path/"solver") == case["exe"] and sha(path/"app/program.o") == case["obj"]
        assert sha(path/"host.o") == case["prebuilt_host_sha256"]
        data = "\n".join(p.read_text() for p in sorted((stock/"src").glob("*.rs"))
                         if p.stem == kind or p.stem not in host.days.values())
        assert "type Handle = u64;" in data
        imports = sp.check_output(["nm", "-u", path/"app/program.o"], text=True).split()
        names = sorted(n[1:] for n in imports if n.startswith("_mech_thin_"))
        assert set(imports) <= {"_memset"} | {"_"+name for name in names}
        c = (HERE/"measure.c").read_text()
        c += "".join(wrapper(data, name, i+1) for i, name in enumerate(names))
        (path/"trace.c").write_text(c)
        sp.run([objcopy, "--redefine-sym=_read=_trace_input", "--redefine-sym=_write=_trace_output",
                "host.o", "runtime.o"], cwd=path, check=True)
        sp.run([objcopy, *(f"--redefine-sym=_{n}=_trace_{n}" for n in names),
                "app/program.o", "object.o"], cwd=path, check=True)
        order = ["-Wl,-order_file,order","object.o","runtime.o"] if kind == "line_small" else ["runtime.o","object.o"]
        sp.run(["/usr/bin/cc","-O2","-Wall","-Wextra","-Werror","-std=c11","-arch","arm64",
                "-mmacosx-version-min=11.0.0","-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load",
                "-Wl,-x,-S,-no_exported_symbols","-Wl,-sectcreate,__TEXT,__mech_layout,layout",
                *order,"-Wl,-e,_trace_main","trace.c","-o","trace"], cwd=path, check=True,
               env={"PATH":"/usr/bin:/bin","TMPDIR":str(path)})
        (path/"trace").chmod(0o555)
        probes[key] = dict(release=case["exe"], image=sha(path/"trace"),
                           original=case["obj"], host=sha(obj), c=sha(path/"trace.c"), labels=names)
    (dest/"images.json").write_text(json.dumps(probes, indent=2)+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*(Path(x).resolve() for x in sys.argv[1:]))
