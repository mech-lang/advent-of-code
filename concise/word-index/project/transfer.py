"""Independent range and frequency queries over generated data, with no ranking."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
from random import Random
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
ARMS = ("base","project")
SOURCES = ("readings","endpoints")


def digest(b):
    return sha256(b).hexdigest()


def build(folder, before, after, workspace, config):
    records = {}
    for arm, compiler in zip(ARMS,(before,after),strict=True):
        root = folder / arm
        root.mkdir(parents=True)
        for name in SOURCES:
            source = HERE / (name+".mec")
            exe = root / name
            sp.run([compiler,"build","--backend","cranelift","--host","thin","--keep-project",
                    "--offline","--workspace-root",workspace,"--config",config,
                    "--out",exe,source],check=True)
            obj = exe.with_suffix(".project")
            meta = json.loads((obj/"thin-bindings.json").read_bytes())["codegen"]
            imports = sorted(sp.check_output(["nm","-u",obj/"program.o"],text=True).split())
            assert meta["backend"] == "cranelift"
            assert digest((obj/"program.o").read_bytes()) == meta["object_sha256"]
            assert ("_mech_thin_unique_u64" in imports) == (name=="readings")
            assert "_mech_thin_sort_indices" not in imports
            records[f"{arm}/{name}"] = dict(source=digest(source.read_bytes()),config=digest(config.read_bytes()),
                    compiler=digest(compiler.read_bytes()),exe=digest(exe.read_bytes()),
                    host=meta["prebuilt_host_sha256"],obj=meta["object_sha256"],imports=imports)
    verify_images(records)
    (folder/"independent.json").write_text(json.dumps(records,indent=2)+"\n")


def verify_images(records):
    assert set(records)=={f"{arm}/{src}" for arm in ARMS for src in SOURCES}
    for name in SOURCES:
        base,new = (records[f"{arm}/{name}"] for arm in ARMS)
        assert base["source"] == digest((HERE/(name+".mec")).read_bytes())
        assert dict(base, compiler=new["compiler"], obj=new["obj"], exe=new["exe"]) == new
        for x in ("obj","exe"):
            assert (base[x]!=new[x]) == (name=="readings")


def cases(seed):
    rng = Random(seed)
    for i in range(192):
        n = (1, 32, 255, 256, 257, 513, 1023, 4096, 8192, 32767, 65535, 65536)[i//16]
        base = (0, 1<<63, (1<<64)-2048, rng.randrange(1<<51)<<11)[i%4]
        domain = [base+v for v in rng.sample(range(2048), (1, 8, 31, 32, 33, 117, 512, 2048)[i%8])]
        if i%16 >= 8:
            domain += [base-1 if base else 2048]
        values = [rng.choice(domain) for _ in range(n)]
        if len(domain)>1 and n>1:
            values[:2]=domain[:1]+domain[-1:]
        counts = Counter(values)
        low,high = min(counts), max(counts)
        expected = f"{low}\n{high}\n{counts[low]}\n{counts[high]}\n".encode()
        lines = list(map(str,values))
        if i%3==0:
            lines[1:1] = ["", "-9", "18446744073709551616", "n/a"]
        sep = ("\n","\r\n")[i%2]
        raw = (sep.join(lines)+(sep if i%5 else "")).encode()
        yield i, n, raw, expected


def run(folder, seed):
    manifest = json.loads((folder/"independent.json").read_text())
    verify_images(manifest)
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("id valid program image input expected actual".split())
    for i, n, data, answer in cases(int(seed)):
        for key, meta in manifest.items():
            exe = folder / key
            assert digest(exe.read_bytes()) == meta["exe"]
            proc = sp.run([exe],input=data,capture_output=True,timeout=20)
            writer.writerow([i,n,key,meta["exe"],digest(data),digest(answer),digest(proc.stdout)])
            assert proc.returncode==0 and proc.stdout==answer and not proc.stderr,(i,key,proc.returncode)
            assert digest(exe.read_bytes()) == meta["exe"]


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if sys.argv[1]=="build":
        build(*(Path(x).resolve() for x in sys.argv[2:]))
    elif sys.argv[1]=="run":
        run(Path(sys.argv[2]).resolve(),sys.argv[3])
    else:
        raise ValueError("build or run")
