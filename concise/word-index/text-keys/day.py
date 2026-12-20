"""Check the private Day 7 images before timing and reproduce the retained estimates."""
import csv,json,subprocess as sp,sys
from pathlib import Path
from link import ARMS,ROOT
from paired import inputs,inventory,compare,pt,require,read

KEY = "07-short"


def prep(arms,daily):
    meta={}
    for arm in ARMS:
        folder=arms/arm
        case=read(folder/"builds.json")["cases"][KEY]
        exe=folder/KEY/"solver"
        require(pt.file_digest(folder/KEY/"host.o")==case["prebuilt_host_sha256"],"runtime")
        checks={}
        for label,cases in inputs().items():
            test=cases[KEY]
            raw=(daily/label/"input"/"7").read_bytes()
            require(pt.file_digest(exe)==case["exe"] and test["input"]==pt.digest(raw),"image or input")
            r=sp.run([exe],input=raw,capture_output=True,timeout=10,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
            require(r.returncode==0 and not r.stderr and pt.digest(r.stdout)==test["stdout"],"invalid output")
            checks[label]=pt.digest(r.stdout)
        meta[arm]=dict(build=case,outputs=checks)
    print(json.dumps(meta,indent=2))


def pin():
    base=inventory(ROOT.parent/"bounds")[KEY]
    old=read(ROOT.parent/"stages-seven/controls.json")
    controls=read(ROOT/"controls.json")
    require(tuple(controls)==ARMS,"arm list")
    for arm,rec in controls.items():
        case=rec["build"]
        require(rec["outputs"]=={k:v[KEY]["stdout"] for k,v in inputs().items()},"changed answers")
        require(case==dict(base,exe=case["exe"],prebuilt_host_sha256=case["prebuilt_host_sha256"]),"changed build")
        if arm in old:
            require(rec==old[arm],"old control changed")
    require(len({rec["build"]["exe"] for rec in controls.values()})==len(ARMS),"duplicate image")
    return {a:r["build"] for a,r in controls.items()}


def report():
    for line in (ROOT/"PLAN.sha256").read_text().splitlines():
        h,f=line.split("  ",1)
        require(pt.file_digest(ROOT/f)==h,"changed plan")
    rows=list(compare(ROOT/"paired",7,pin()))
    require(len(rows)==16,"missing timing")
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("study input window arm base_us candidate_us delta_us low ratio high".split())
    writer.writerows(rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        prep(*(Path(a).resolve() for a in sys.argv[1:]))
    else:
        report()
