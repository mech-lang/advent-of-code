"""Check independent rank descents against scalar evaluation with checked arithmetic."""
from hashlib import sha256
import csv
import json
import math
from pathlib import Path
import random
import subprocess
import sys

MAX = 2**64-1
DIVISORS = (1, 2, 3, 4, 7, 8)
FIELDS = "divisor arm exe input status stdout stderr".split()


def digest(data):
    return sha256(data).hexdigest()


def image(path):
    return digest(path.read_bytes())


def oracle(labels, start, count, gap, divisor):
    answer = []
    for i in range(start, start+count):
        pos = i
        while True:
            if not 0 <= pos <= MAX:
                return 1, b"", b"arithmetic overflow\n"
            root = int(math.sqrt(float(pos))) // divisor
            parent = root-gap if root >= 4 else root+1
            if parent < 0:
                return 1, b"", b"arithmetic overflow\n"
            if pos <= len(labels):
                if not pos:
                    return 1, b"", b"thin text position is out of range\n"
                answer.append(labels[pos-1])
                break
            pos = parent
    return 0, ("".join(answer)+"\n"+labels+"\n").encode(), b""


def workload(seed, divisor):
    rng = random.Random(seed+divisor)
    threshold = (4*divisor)**2
    for i in range(128):
        n = rng.choice([4,5,6,7,8,9,31,32,63,64,65,255,256,257,1025])
        labels = rng.choice(["ABCD", "abcd0123", "rotating", "雪ΖΘ☀"])
        start = [threshold-rng.randrange(0, min(threshold, n)), 2**53+rng.randrange(-256,256),
                 MAX-n+1+rng.randrange(-2,3), rng.randrange(1,MAX-n), 0, rng.randrange(1,10000),
                 rng.randrange(1,200), rng.randrange(threshold,threshold*4)][i%8]
        gap = rng.choice([0,1,2,3,4,5,6,MAX]) if i%3 else 3
        data = f"{labels}\n{start}\n{n}\n{gap}\n".encode()
        yield data, oracle(labels, start, n, gap, divisor)


def check(directory, before, after, tree, config, seed):
    directory.mkdir()
    source = (tree/"tests/canonical_native_build.rs").read_text().split(
        "fn public_thin_host_checks_independent_cursor_pairs()",1)[1].split('r#"',1)[1].split('"#;',1)[0]
    assert source.count("DIVISOR")==1
    identities = {}
    for div in DIVISORS:
        src = directory/f"tier-{div}.mec"
        src.write_text(source.replace("DIVISOR",str(div)))
        for arm, compiler in [("scalar",before),("release",after)]:
            dest = directory/f"{arm}-{div}"
            subprocess.run([compiler,"build","--backend","cranelift","--host","thin","--offline",
                "--profile","release","--keep-project","--workspace-root",tree,
                "--config",config,"--out",dest,src],check=True,stdout=sys.stderr)
            obj = dest.with_suffix(".project")/"program.o"
            asm = subprocess.check_output(["/usr/bin/otool","-tv",obj],text=True)
            n = sum("fsqrt" in s and ".2d" in s for s in asm.splitlines())
            identities[dest.name] = dict(compiler=image(compiler), source=image(src), obj=image(obj),
                                        exe=image(dest), vector_sqrt=n)
    (directory/"identities.json").write_text(json.dumps(identities,indent=2)+"\n")
    (directory/"seed.txt").write_text(str(seed)+"\n")
    failures = 0
    with (directory/"generated.csv").open("x") as log:
        rows = csv.writer(log,lineterminator="\n")
        rows.writerow(FIELDS)
        for div in DIVISORS:
            for data, expected in workload(seed,div):
                for arm in ("scalar","release"):
                    exe = directory/f"{arm}-{div}"
                    key = identities[exe.name]["exe"]
                    assert image(exe)==key
                    p = subprocess.run([exe],input=data,capture_output=True,timeout=10)
                    assert image(exe)==key
                    rows.writerow([div,arm,key,digest(data),p.returncode,digest(p.stdout),digest(p.stderr)])
                    failures += (p.returncode,p.stdout,p.stderr)!=expected
    print(failures,"unexpected results",file=sys.stderr)
    return failures != 0


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    sys.exit(check(*(Path(p).resolve() for p in sys.argv[1:-1]),int(sys.argv[-1])))
