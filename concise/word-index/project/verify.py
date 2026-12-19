"""Reconstruct both screens, isolated tests, probes and the original development comparison."""
import csv
from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"stages"))
from paired import checks,compare,inventory,pt,read,require
from check import ROOT
import check_index
import transfer

spec=importlib.util.spec_from_file_location("projection_trace",HERE/"trace.py")
trace=importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def pinned(root):
    manifest=root/"plan.sha256"
    require(pt.file_digest(manifest)=="bcec095be776a28ecfce78e236d4c5eb18c107be0c74f5521c8a06cdb85c47b8",
            "experiment plan changed")
    for line in manifest.read_text().splitlines():
        digest,leaf=line.split("  ")
        require(pt.file_digest(root/leaf)==digest,"changed "+leaf)


def queries(root):
    builds=read(root/"independent.json")
    transfer.verify_images(builds)
    prior=read(HERE.parent/"records"/"builds.json")
    current=read(root/"builds.json")
    for name,meta in builds.items():
        compiler=prior if name.startswith("base/") else current
        require(meta["compiler"]==compiler["compiler"] and
                meta["config"]==pt.file_digest(ROOT/"day-01/run.mcfg"), "query toolchain")
    seed=int((root/"seed.txt").read_text())
    with (root/"independent.csv").open() as f:
        r=csv.reader(f)
        require(next(r)=="id valid program image input expected actual".split(),"query header")
        for i,n,data,answer in transfer.cases(seed):
            x,y=pt.digest(data),pt.digest(answer)
            for name,meta in builds.items():
                require(next(r,None)==[str(i),str(n),name,meta["exe"],x,y,y],"query observation")
        require(next(r,None) is None,"extra query")


def summary(root,file,fn,*args):
    buf=io.StringIO()
    with redirect_stdout(buf):
        fn(root,*args)
    require(buf.getvalue()==(root/file).read_text(), "summary mismatch "+file)


def verify():
    if not __debug__:
        raise RuntimeError("assertions required")
    pinned(HERE)
    previous=inventory(HERE.parent/"records")
    current=inventory(HERE)
    checks(HERE,current)
    key="01-short"
    for k,old in previous.items():
        new=current[k]
        require((old["obj"]!=new["obj"])==(k==key) and (old["exe"]!=new["exe"])==(k==key),
                "changed set of programs")
        require(dict(old,exe=new["exe"],obj=new["obj"],object_sha256=new["object_sha256"])==new,
                "changed source, host or configuration")
    queries(HERE)
    for study in check_index.ARMS:
        summary(HERE,study+"-summary.csv",check_index.report,study)
    summary(HERE,"probe-summary.csv",trace.report)
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    writer.writerows(compare(HERE/"paired",1,{"base":previous[key],"project":current[key]}))


if __name__=="__main__":
    verify()
