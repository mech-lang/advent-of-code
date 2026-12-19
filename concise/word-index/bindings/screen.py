"""Single pinned schedule with mirrored positions for each host variant."""
from collections import defaultdict
import csv
from pathlib import Path
import json
import gzip
import secrets
import shutil
from statistics import median
import subprocess as sp
import sys
from balanced_inputs import baseline
from balanced_report import events,interval
from balanced_study import ROOT_DIR,pt
from focus_study import script
from field_study import policy,write
from paired import inputs,read,require
from prototype import ARMS

HERE=Path(__file__).resolve().parent
DAYS=(1,2,3,4,8,11)
CODE=script(1).replace(b"set(groups) == {1}",b"set(groups) == {1,2,3,4,8,11}")
assert b"set(groups) == {1,2,3,4,8,11}" in CODE
REF=baseline(ROOT_DIR)
N=256
W=4
SEED=207791
RANKS=("launch","resident")
KINDS=("base","direct","error","calls","signals")


def plan(uid,images):
    require(tuple(ARMS)==KINDS and set(images)==set(ARMS),"arms")
    work=inputs()["original"]
    cases={}
    for d in DAYS:
        key=f"{d:02}-short"
        before=images["base"][key]
        for arm in ARMS:
            entry=images[arm][key]
            require(dict(before,exe=entry["exe"],prebuilt_host_sha256=entry["prebuilt_host_sha256"])==entry,
                    "changed application")
            name=f"d{d:02}-{arm}"
            cases[name]=dict(REF["cases"][key],key=name,exe=entry["exe"],build=entry,**work[key])
    tools=dict(REF["tools"],**{"protocol.py":pt.digest(CODE)})
    return dict(REF,run_id=uid,seed=SEED,tools=tools,study="development",compiler=None,
                checks=None,dataset="original",cases=cases,rounds=N,warmups=W)


def prepare(src,trial,private,dest):
    require(dest.is_relative_to("/private/tmp"),"private scratch")
    dest.mkdir(mode=0o700)
    policy(dest)
    wd=dest/"run"
    (wd/"answers").mkdir(parents=True)
    (wd/"input").mkdir()
    images={arm:read(src/arm/"builds.json") for arm in ARMS}
    old=read(HERE.parent/"records"/"builds.json")["cases"]
    require(images["base"]=={f"{d:02}-short":old[f"{d:02}-short"] for d in DAYS},"base")
    p=plan(secrets.token_hex(16),images)
    srcdata=private/"daily"/"original"
    for d in DAYS:
        key=f"{d:02}-short"
        shutil.copyfile(srcdata/"input"/str(d),wd/"input"/str(d))
        for arm in ARMS:
            name=f"d{d:02}-{arm}"
            meta=p["cases"][name]
            image=src/arm/key
            folder=wd/name
            folder.mkdir()
            shutil.copy(image/"solver",folder/"solver")
            shutil.copyfile(srcdata/"answers"/key,wd/"answers"/name)
            b=meta["build"]
            require(pt.file_digest(folder/"solver")==b["exe"] and pt.file_digest(image/"host.o")==b["prebuilt_host_sha256"]
                    and pt.file_digest(image/"app/program.o")==b["obj"]==b["object_sha256"],"images")
            require(pt.file_digest(wd/"answers"/name)==meta["stdout"]
                    and pt.file_digest(wd/"input"/str(d))==meta["input"],"workload")
    for leaf,pin in p["tools"].items():
        (wd/leaf).write_bytes(CODE if leaf=="protocol.py" else (trial/leaf).read_bytes())
        require(pt.file_digest(wd/leaf)==pin,"tool")
    write(dest/"images.json",images)
    write(wd/"plan.json",p)
    (dest/"pin").write_text(pt.seal(p)+"\n")


def collect(dest):
    wd=dest/"run"
    p=read(wd/"plan.json")
    require(p==plan(p["run_id"],read(dest/"images.json")) and pt.seal(p)==(dest/"pin").read_text().strip(),"run plan")
    with (dest/"samples.ndjson").open("xb") as out:
        sp.run(["/usr/bin/sandbox-exec","-f","../case.sb",sys.executable,"-B","collect.py",pt.seal(p)],
               cwd=wd,stdout=out,check=True)


def report(root):
    p=read(root/"plan.json")
    expected=plan(p["run_id"],read(root/"images.json"))
    seal=(root/"pin").read_text().strip()
    require(p==expected and pt.seal(p)==seal and p["warmups"]==W,"trial changed")
    ns={}
    exec(CODE,ns)
    n=len(DAYS)*len(ARMS)*(N+W)*len(pt.WINDOWS)
    with gzip.open(root/"samples.ndjson.gz","rb") as f:
        bins=ns["verify_samples"](p,events(f,n,defaultdict(list)),seal)
        require(not f.read(1),"extra records")
    wr=csv.writer(sys.stdout,lineterminator="\n")
    wr.writerow("day window arm base_us arm_us paired_delta_us lower ratio upper".split())
    family=len(DAYS)*(len(ARMS)-1)*len(pt.WINDOWS)
    for d in DAYS:
        for w in pt.WINDOWS:
            a=bins[f"d{d:02}-base",w]
            for arm in ARMS[1:]:
                b=bins[f"d{d:02}-{arm}",w]
                require(len(a)==len(b)==N and min(a+b)>0,"samples")
                pairs=list(zip(a,b,strict=True))
                bounds=interval([y/x for x,y in pairs],family)
                wr.writerow([d,w,arm,median(a)/1000,median(b)/1000,median(y-x for x,y in pairs)/1000,*bounds])


if __name__=="__main__":
    if not __debug__: raise RuntimeError("assertions required")
    {"prepare":prepare,"collect":collect,"report":report}[sys.argv[1]](*(Path(a).resolve() for a in sys.argv[2:]))
