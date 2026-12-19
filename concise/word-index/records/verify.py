"""Recompute the public transition runs and the separate Day 2 development comparison."""
import csv
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
for name in ("reader","stages"):
    sys.path.append(str(HERE.parent/name))
from paired import checks,compare,inventory,pt,read,require
from check import ROOT
import programs,measure


def check_programs(folder):
    names=dict(programs.sources())
    require(len(names)==14,"expected two retained programs and twelve variations")
    images={arm:read(folder/(arm+".json")) for arm in programs.ARMS}
    for arm,builds in images.items():
        require(list(builds)==list(names),"program set")
        compiler=read((folder.parent/"arena" if arm=="arena" else folder)/"builds.json")["compiler"]
        for name,meta in builds.items():
            require(meta["compiler"]==compiler and meta["source"]==pt.digest(names[name].encode()),"input source or compiler")
            require(meta["config"]==pt.file_digest(ROOT/"day-01/run.mcfg"),"configuration")
            require(("_mech_thin_map_ascii_lines" in meta["imports"])==(arm=="arena")
                    and ("_mech_thin_missing_map_key" in meta["imports"])==(arm=="scanned"),
                    "wrong array fallback")
    with (folder/"cases.csv").open() as f:
        reader=csv.reader(f)
        require(next(reader)=="program arm exe case input exit stdout stderr".split(),"check header")
        for arm,builds in images.items():
            for name,meta in builds.items():
                count=0
                for n,data,(code,out,err) in programs.checks(name):
                    require(next(reader)==[name,arm,meta["exe"],str(n),pt.digest(data),str(code),
                                            pt.digest(out),pt.digest(err)],"wrong answer, error or program")
                    count+=1
                require(count==200,"test count")
        require(next(reader,None) is None,"extra checking records")
    partial = (folder / "partial.csv").read_bytes()
    require(len(partial.splitlines()) == 1801 and
            (folder / "cases.csv").read_bytes().startswith(partial), "partial recovery")
    return images


def verify():
    if not __debug__:
        raise RuntimeError("assertions required")
    require(pt.file_digest(HERE/"plan.sha256")=="966b3d14c60bd3bb4f6f95d07e0145162e1e7a349900dee42b639a797bea7044",
            "pre-timing plan")
    for name in ("plan.sha256","binaries.sha256"):
        for row in (HERE/name).read_text().splitlines():
            sha,leaf=row.split("  ")
            require(pt.file_digest(HERE/leaf)==sha,"timing identity "+leaf)
    previous=inventory(HERE.parent/"arena")
    current=inventory(HERE)
    checks(HERE,current)
    key="02-short"
    for k,old in previous.items():
        new=current[k]
        require((old["obj"]!=new["obj"])==(k==key),"changed object set")
        require(dict(old,exe=new["exe"],obj=new["obj"],object_sha256=new["object_sha256"],
                     prebuilt_host_sha256=new["prebuilt_host_sha256"])==new,"changed source or configuration")
    check_programs(HERE)
    out=io.StringIO()
    with redirect_stdout(out):
        measure.report(HERE)
    require((HERE/"summary.csv").read_text()==out.getvalue(),"public paired comparisons")
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    writer.writerows(compare(HERE/"paired",2,{"base":previous[key],"scanned":current[key]}))

if __name__=="__main__":
    verify()
