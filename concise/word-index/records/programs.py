"""Build related programs and check exact streams for valid and invalid signals."""
import csv
import json
import operator
from pathlib import Path
import subprocess as sp
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent/"reader"))
import signal_tests

def digest(raw):
    return sha256(raw).hexdigest()

ARMS = ["arena","scanned"]
COMPARISONS = {"gt":">", "ge":">=", "lt":"<", "le":"<=", "eq":"==", "ne":"!="}
LEVELS = {"window":(4,7,1), "wide":(235,123,255)}


def sources():
    original = (HERE / "transitions.mec").read_text()
    for mode, levels in LEVELS.items():
        mapping = ", ".join(f'"{k}": {v}' for k, v in zip("XYZ", levels, strict=True))
        source = original.replace('"X": 4, "Y": 7, "Z": 1',mapping)
        for key, symbol in COMPARISONS.items():
            yield f"{mode}-{key}",source.replace("samples[i] > samples", f"samples[i] {symbol} samples")
    for name in ("peaks","literal"):
        yield name,(HERE.parent/"reader"/(name+".mec")).read_text()


def reference(name, data):
    if name in ("peaks","literal"):
        return signal_tests.reference(data,name=="literal")
    mode, op = name.split("-")
    compare = getattr(operator,op)
    level = dict(zip(b"XYZ",LEVELS[mode],strict=True))
    try:
        data.decode("utf8")
    except UnicodeDecodeError:
        return 1,b"",b"stdin is not valid UTF-8\n"
    last = level[ord("X")]
    count = 0
    for key in data.replace(b"\r\n",b"").replace(b"\n",b""):
        if key not in level:
            return 1,b"",b"map lookup did not find a key\n"
        current = level[key]
        count += compare(current,last)
        last = current
    return 0,f"{count}\n{last}\n".encode(),b""


def checks(name):
    for i, data in enumerate(signal_tests.examples()):
        yield i,data,reference(name,data)


def build(root, arm, compiler, workspace, config):
    dest = root/arm
    dest.mkdir(parents=True)
    builds = {}
    for name, source in sources():
        exe = dest/name
        src = dest/(name+".mec")
        src.write_text(source)
        sp.run([compiler,"build","--backend","cranelift","--host","thin","--keep-project",
                "--offline","--workspace-root",workspace,"--config",config,
                "--out",exe,src],check=True)
        project = exe.with_suffix(".project")
        code = json.loads((project/"thin-bindings.json").read_bytes())["codegen"]
        obj = project/"program.o"
        assert code["backend"]=="cranelift" and code["object_sha256"]==digest(obj.read_bytes())
        refs = sp.check_output(["nm","-u",obj],text=True).split()
        builds[name] = dict(source=digest(src.read_bytes()),compiler=digest(compiler.read_bytes()),
                exe=digest(exe.read_bytes()),obj=code["object_sha256"],imports=sorted(refs),
                host=code["prebuilt_host_sha256"],config=digest(config.read_bytes()))
    (root/(arm+".json")).write_text(json.dumps(builds,indent=2)+"\n")


def check(root):
    w = csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("program arm exe case input exit stdout stderr".split())
    for arm in ARMS:
        builds = json.loads((root/(arm+".json")).read_bytes())
        for name,_ in sources():
            exe = root/arm/name
            ref = builds[name]["exe"]
            for n,data,expected in checks(name):
                assert digest(exe.read_bytes())==ref
                result = sp.run([exe],input=data,capture_output=True,env={},timeout=10)
                assert digest(exe.read_bytes())==ref
                actual = result.returncode,result.stdout,result.stderr
                if actual!=expected:
                    raise ValueError((name,arm,n,actual[0],actual[1][:60],actual[2][:60],expected[0]))
                w.writerow([name,arm,ref,n,digest(data),actual[0],digest(actual[1]),digest(actual[2])])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    root = Path(sys.argv[2]).resolve()
    if sys.argv[1]=="check":
        check(root)
    else:
        assert sys.argv[1]=="build" and sys.argv[3] in ARMS
        build(root,sys.argv[3],*(Path(p).resolve() for p in sys.argv[4:]))
