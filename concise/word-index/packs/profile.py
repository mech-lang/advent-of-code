"""Use the published process and public-transfer probes on the two objects."""
from pathlib import Path
import sys
from contextlib import redirect_stdout
import json
import shutil
import csv
from statistics import median

HERE=Path(__file__).resolve().parent
for name in ("cuts","stages","joins","arena"):
    sys.path.insert(0,str(HERE.parent/name))
import trace_positions as day
import trace_build,monitor,probes,boundaries
from paired import read,require,pt,interval

KEY="08-short"
ARMS=["stock","packed"]
day.ARMS=ARMS
probes.ARMS=ARMS
probes.PAIRS=[tuple(ARMS)]


def build(root,template):
    day.bind(root,template)
    src=root/"staged"
    probes_by_arm={}
    for arm in ARMS:
        folder=src/arm
        wd=folder/KEY
        wd.mkdir(parents=True)
        shutil.copyfile(root/arm/"direct",wd/"solver")
        (wd/"solver").chmod(0o555)
        shutil.copytree(root/arm/"direct.project",wd/"solver.project")
        meta=read(wd/"solver.project"/"thin-bindings.json")["codegen"]
        app=wd/"solver.project"/"program.o"
        require(meta["object_sha256"]==pt.file_digest(app),"direct object")
        info=dict(meta,exe=pt.file_digest(wd/"solver"),obj=pt.file_digest(app))
        (folder/"builds.json").write_text(json.dumps({"cases":{KEY:info}},indent=2))
        out=src/"traces"/arm
        trace_build.build(folder,template,out,[KEY])
        probes_by_arm[arm]={k:pt.file_digest(out/"base"/KEY/k) for k in
                             ("solver","host.o","app/program.o","monitor.o","trace")}
    (src/"ids.json").write_text(json.dumps(probes_by_arm,indent=2))
    with (src/"checks.csv").open("x") as log,redirect_stdout(log):
        probes.check(src)
    monitor.rebuild(src,root/"transfer")


def transfer(root):
    images=read(root/"ids.json")
    require(list(images)==ARMS,"program roster")
    for key,count in (("trace",2),("solver",2),("app/program.o",2),("host.o",1)):
        require(len({meta[key] for meta in images.values()})==count,"build mismatch "+key)
    sizes=list(boundaries.stream())
    require(len(sizes)==331,"boundaries")
    with (root/"checks.csv").open() as f:
        rows=csv.reader(f)
        for arm in ARMS:
            for case in sizes:
                require(next(rows)==[arm,images[arm]["solver"],*boundaries.identity(*case)],"boundary")
        require(next(rows,None) is None,"extra check")
    work=dict(probes.tests())
    times={}
    with (root/"raw.csv").open() as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames==probes.FIELDS,"fields")
        for (r,pos,label,arm),sample in zip(probes.schedule(work),reader,strict=True):
            require((int(sample["round"]),int(sample["position"]),sample["dataset"],sample["arm"])==
                    (r,pos,label,arm),"schedule")
            x,y=work[label]
            require(sample["exe"]==images[arm]["solver"] and sample["probe"]==images[arm]["trace"]
                    and sample["input"]==pt.digest(x) and sample["output"]==pt.digest(y),"case identity")
            t={k:int(sample[k]) for k in probes.STAMPS+["start","end"]}
            require(t["start"]<=t["birth"]<=t["entry"]<=t["first_start"]<=t["first_done"]<=t["last_input"]
                    <=t["eof"]<t["before_output"]<=t["written"]<=t["leave"]<=t["end"]
                    and t["bytes"]==len(x) and t["reads"]>=2 and t["writes"]>=1
                    and min(t["instructions"],t["cycles"])>0,"events")
            if r>=0:
                times[label,arm,r]=t["before_output"]-t["eof"]
    out=csv.writer(sys.stdout,lineterminator="\n")
    out.writerow("case base_ns packed_ns delta_ns lower ratio upper".split())
    for label in work:
        x,y=([times[label,arm,r] for r in range(probes.N)] for arm in ARMS)
        out.writerow([label,median(x),median(y),median(b-a for a,b in zip(x,y)),
                     *interval([b/a for a,b in zip(x,y)],len(work))])


if __name__=="__main__":
    if not __debug__: raise RuntimeError("assertions required")
    {"build":build,"day":day.run,"report":day.report,"transfer":probes.run,
     "transfer-report":transfer}[sys.argv[1]](*(Path(p).resolve() for p in sys.argv[2:]))
