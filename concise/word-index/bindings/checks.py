"""Check all four workloads plus I/O faults, including a readerless pipe."""
import csv
import errno
import os
from pathlib import Path
import subprocess as sp
import sys
from paired import inputs,pt,require,read
from screen import ARMS,DAYS

FAULTS={"bad-input":errno.EBADF,"bad-output":errno.EBADF,"no-reader":errno.EPIPE}
FIELDS="program arm exe condition input status output stderr".split()
ERRORS={"bad-input":b"Bad file descriptor\n","bad-output":b"Bad file descriptor\n",
        "no-reader":b"Broken pipe\n","bad-text":b"stdin is not valid UTF-8\n",
        "bad-spill":b"stdin is not valid UTF-8\n"}
INVALID={"bad-text":b"\xff","bad-spill":b" "*65536+b"\xff"}


def expected(img):
    workloads=inputs()
    for day in DAYS:
        name=f"{day:02}-short"
        for arm in ARMS:
            key=[name,arm,img[arm][name]["exe"]]
            for label,work in workloads.items():
                case=work[name]
                yield key+[label,case["input"],"0",case["stdout"],pt.digest(b"")]
            for label,err in ERRORS.items():
                source="invalid-fd" if label=="bad-input" else (
                    pt.digest(INVALID[label]) if label in INVALID else workloads["original"][name]["input"])
                yield key+[label,source,"1",pt.digest(b""),pt.digest(err)]


def run(src,daily):
    img=read(src/"trial"/"images.json")
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(FIELDS)
    for row in expected(img):
        name,arm,sha,label=row[:4]
        exe=src/arm/name/"solver"
        d=str(int(name[:2]))
        require(pt.file_digest(exe)==sha,"changed image")
        args={"timeout":12,"stderr":sp.PIPE,"stdout":sp.PIPE}
        rd,wr=os.pipe()
        os.close(rd)
        try:
            with open(os.devnull,"wb") as invalid_in,open(os.devnull,"rb") as invalid_out:
                if label=="bad-input":
                    args["stdin"]=invalid_in
                    digest="invalid-fd"
                else:
                    key="original" if label in FAULTS else label
                    data=INVALID[label] if label in INVALID else (daily/key/"input"/d).read_bytes()
                    args["input"]=data
                    digest=pt.digest(data)
                if label=="bad-output":
                    args["stdout"]=invalid_out
                elif label=="no-reader":
                    args["stdout"]=wr
                r=sp.run([exe],**args)
        finally:
            os.close(wr)
        actual=row[:4]+[digest,str(r.returncode),pt.digest(r.stdout or b""),pt.digest(r.stderr)]
        w.writerow(actual)
        require(actual==row and pt.file_digest(exe)==sha,str((name,arm,label,r.returncode,r.stderr[:100])))


def verify(root):
    with (root/"checks.csv").open() as f:
        rows=csv.reader(f)
        require(next(rows)==FIELDS,"check header")
        for actual,target in zip(rows,expected(read(root/"images.json")),strict=True):
            require(actual==target,"changed check")


if __name__=="__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
