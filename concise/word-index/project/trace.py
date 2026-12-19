"""Time the generated projection between its two adjacent external calls."""
import csv
import importlib.util
from pathlib import Path
import gzip
import json
from random import Random
import struct
import subprocess as sp
import sys
from statistics import median
from paired import require, pt, inputs, read, interval

HERE = Path(__file__).resolve().parent
LABELS = ("original", "changed", "blind-a", "blind-b")
KEY = "01-short"
ARMS = ("base","project")
N = 128


def builder():
    path = HERE.parent / "boundaries" / "build.py"
    spec = importlib.util.spec_from_file_location("probes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.KEYS = (KEY,)
    return module


def build(folder, prior, candidate, stock):
    module = builder()
    for arm, apps in zip(ARMS, (prior,candidate), strict=True):
        module.build(apps, stock, folder / arm)
    probes = {arm:read(folder / arm / "images.json")[KEY] for arm in ARMS}
    (folder / "traces.json").write_text(json.dumps(probes,indent=2)+"\n")


def schedule():
    r = Random(290870)
    for i in range(-4,N,2):
        for label in r.sample(LABELS,len(LABELS)):
            first = r.sample(ARMS,2)
            for r0 in range(i,i+2):
                for j,arm in enumerate(first[::1-2*(r0-i)]):
                    yield r0,label,j,arm


def identity(root):
    refs, probes = inputs(),read(root / "traces.json")
    base = read(HERE.parent / "boundaries" / "images.json")[KEY]
    require(base == probes["base"] and set(probes)==set(ARMS), "probes changed")
    other = probes["project"]
    require(dict(base,original=other["original"],release=other["release"],image=other["image"]) == other,
            "diagnostic host or callback layout changed")
    return refs,probes


def collect(folder, daily):
    refs,probes = identity(folder)
    w = csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("round label slot arm image input output stamps".split())
    for i,label,j,arm in schedule():
        info = refs[label][KEY]
        path = folder/arm/KEY
        image = probes[arm]["image"]
        data = (daily/label/"input"/"1").read_bytes()
        out = (daily/label/"answers"/KEY).read_bytes()
        require(pt.digest(data)==info["input"] and pt.digest(out)==info["stdout"],"changed workload")
        require(pt.file_digest(path/"trace")==image,"wrong executable")
        result = sp.run(["./trace"],cwd=path,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},
                        start_new_session=True,input=data,capture_output=True,timeout=12)
        require(result.returncode==0 and result.stdout==out and pt.file_digest(path/"trace")==image,"execution")
        stamps = [str(t) for (t,) in struct.iter_unpack("<Q",result.stderr)]
        w.writerow((i,label,j,arm,image,info["input"],info["stdout"]," ".join(stamps)))


def report(root):
    refs,probes = identity(root)
    obs = {}
    builds = read(root / "builds.json")["cases"][KEY]
    other = probes["project"]
    require((builds["obj"],builds["exe"]) == (other["original"],other["release"]), "candidate identity")
    with gzip.open(root / "stamps.csv.gz","rt") as f:
        reader = csv.reader(f)
        require(next(reader)=="round label slot arm image input output stamps".split(),"trace fields")
        for (i,label,j,arm),row in zip(schedule(),reader,strict=True):
            info = refs[label][KEY]
            require(row[:-1]==[str(i),label,str(j),arm,probes[arm]["image"],info["input"],info["stdout"]],"plan")
            enter,eof,send,leave,calib,length,*events=map(int,row[-1].split())
            require(0<enter<=eof<send<=leave and calib>0 and len(events)==length*3,"trace timeline")
            ids = probes[arm]["labels"]
            cursor=enter
            names=[]
            for k in range(0,len(events),3):
                id,begin,end=events[k:k+3]
                require(0 < id <= len(ids) and cursor<=begin<=end<=send,"trace events")
                names.append(ids[id-1])
                cursor=end
            require(names[5:8]==["mech_thin_zeroed","mech_thin_data_mut","mech_thin_len"],"projection edges")
            if i>=0:
                obs[label,arm,i]=events[22]-events[20],send-eof
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("workload interval base_ns current_ns delta_ns lower paired upper".split())
    for label in LABELS:
        for index, name in enumerate(("project","eof-through-publication")):
            a,b=([obs[label,arm,i][index] for i in range(N)] for arm in ARMS)
            require(min(a+b)>0,"clock resolution")
            pairs=list(zip(a,b,strict=True))
            w.writerow([label,name,median(a),median(b),median(y-x for x,y in pairs),
                        *interval([y/x for x,y in pairs],8)])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"build":build,"run":collect,"report":report}[sys.argv[1]](*(Path(x).resolve() for x in sys.argv[2:]))
