"""Launch to exit plus per-process high water RSS for the public signal test."""
import csv
import json
import os
from pathlib import Path
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time
from programs import ARMS, digest, reference
from paired import interval, require

# Compare changes at the same record widths in balanced adjacent pairs.
SIZES = [1024, 65536, 1048576]
WIDTHS = [0, 79, 8]
N = 128
PROGRAM = "window-gt"
FIELDS = "size width round slot arm input output exe elapsed_ns rss_bytes".split()

def workload():
    rng = random.Random(349155227)
    for n in SIZES:
        letters = rng.randbytes(n).translate(bytes(b"ZXY"[i%3] for i in range(256)))
        for width in WIDTHS:
            lines = [letters] if not width else [letters[i:i+width] for i in range(0,n,width)]
            data = b"\r\n".join(lines) + b"\n"
            status,stdout,stderr = reference(PROGRAM,data)
            require(status == 0 and not stderr and len(stdout) < 64,"invalid reference")
            yield (n,width),(data,stdout)

def schedule():
    rng = random.Random(33007219)
    items = [(n,w) for n in SIZES for w in WIDTHS]
    for r in range(-4,N,2):
        for size, width in rng.sample(items,len(items)):
            order = rng.sample(ARMS,2)
            for off in (0,1):
                for slot,arm in enumerate(order[::1-2*off]):
                    yield size,width,r+off,slot,arm

def identity(root):
    return {arm:json.loads((root/(arm+".json")).read_bytes())[PROGRAM]["exe"] for arm in ARMS}

def run(root):
    require(sys.platform == "darwin","this protocol uses Darwin RSS bytes")
    cases = dict(workload())
    hashes = identity(root)
    w = csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(FIELDS)
    with tempfile.TemporaryDirectory(dir=root) as td:
        paths = {}
        for (size,width),(data,answer) in cases.items():
            p = Path(td)/f"{size}-{width}"
            p.write_bytes(data)
            p.chmod(0o444)
            paths[size,width] = p
        payload = {key:digest(data) for key,(data,_) in cases.items()}
        for size,width,r,pos,arm in schedule():
            exe = root/arm/PROGRAM
            p = paths[size,width]
            answer = cases[size,width][1]
            require(digest(exe.read_bytes()) == hashes[arm] and digest(p.read_bytes()) == payload[size,width],
                    "image or input changed")
            with p.open("rb") as stdin, tempfile.TemporaryFile(dir=td) as out, tempfile.TemporaryFile(dir=td) as err:
                start = time.perf_counter_ns()
                child = sp.Popen(["./"+PROGRAM],executable=exe,cwd=td,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},
                                 stdin=stdin,stdout=out,stderr=err)
                pid,code,usage = os.wait4(child.pid,0)
                elapsed = time.perf_counter_ns()-start
                child.returncode = os.waitstatus_to_exitcode(code)
                out.seek(0)
                err.seek(0)
                actual = out.read()
                require(pid == child.pid and child.returncode == 0 and actual == answer and not err.read(),
                        "wrong output")
            require(digest(exe.read_bytes()) == hashes[arm] and digest(p.read_bytes()) == payload[size,width],
                    "image or input changed after launch")
            require(elapsed > 0 and usage.ru_maxrss > 0, "invalid observation")
            w.writerow([size,width,r,pos,arm,payload[size,width],digest(actual),hashes[arm],elapsed,usage.ru_maxrss])

def report(root):
    refs = {k:(digest(data),digest(out)) for k,(data,out) in workload()}
    hashes = identity(root)
    entries = {}
    with (root/"times.csv").open() as source:
        reader = csv.reader(source)
        require(next(reader)==FIELDS,"unexpected fields")
        for row,plan in zip(reader,schedule(),strict=True):
            size,width,r,pos,arm=plan
            require(len(row)==10 and row[:8]==[str(size),str(width),str(r),str(pos),arm,
                    *refs[size,width],hashes[arm]],"unexpected sample")
            times = tuple(map(int,row[8:]))
            require(min(times)>0,"nonpositive measurement")
            if r>=0:
                entries[size,width,r,arm]=times
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("size width metric prior current paired_delta lower ratio upper".split())
    for size,width in refs:
        for i,measure in enumerate(("elapsed_ns","rss_bytes")):
            a,b=([entries[size,width,r,arm][i] for r in range(N)] for arm in ARMS)
            pairs=list(zip(a,b,strict=True))
            w.writerow([size,width,measure,median(a),median(b),median(y-x for x,y in pairs),
                        *interval([y/x for x,y in pairs],2*len(refs))])

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"run":run, "report":report}[sys.argv[1]](Path(sys.argv[2]).resolve())
