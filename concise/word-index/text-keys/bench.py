"""Balanced orders for three versions of distinct UTF-8 extraction on a shared M1."""
from pathlib import Path
from statistics import median
from itertools import permutations
import csv,os,random,subprocess as sp,sys,tempfile,time
from link import ARMS,ROOT
from program_check import reference,collisions,wires
from paired import interval,pt,read,require

N=96
FIELDS="size kind round slot arm input stdout exe elapsed_ns peak_bytes".split()


def data(root):
    r=random.Random(int((root/"seed.txt").read_text(),16)+1)
    for n in (4096,65536):
        items=[f"{v:06x}" for v in range(n)]
        r.shuffle(items)
        col=collisions()
        for name,values in (
            ("constant",["one"]*n),("unique",items),
            ("mixed",r.choices(items[:1024],k=n)),
            ("collide",r.choices(col,k=n)),
            ("wide",items[:-1]+["八十万"])):
            payload=wires(values)
            rc,out,err=reference("tag-set",payload)
            require(rc==0 and not err,"reference")
            yield (n,name),(payload,out)


def plan(cases):
    r=random.Random(7334481)
    orders=list(permutations(ARMS))
    for start in range(-6,N,6):
        roster={key:r.sample(orders,6) for key in cases}
        for offset in range(6):
            for key in r.sample(list(cases),len(cases)):
                for slot,arm in enumerate(roster[key][offset]):
                    yield (*key,start+offset,slot,arm)


def expected(root):
    return {a:read(root/(a+".json"))["tag-set"]["exe"] for a in ARMS}


def run(root):
    require(sys.platform=="darwin","requires Darwin peak RSS")
    cases=dict(data(root))
    hashes=expected(root)
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(FIELDS)
    with tempfile.TemporaryDirectory(dir=root) as td:
        paths={}
        for key,(payload,_) in cases.items():
            path=Path(td)/f"{key[0]}-{key[1]}"
            path.write_bytes(payload)
            path.chmod(0o444)
            paths[key]=path
        for n,k,r,pos,arm in plan(cases):
            binary=root/arm/"tag-set"
            source=paths[n,k]
            payload,want=cases[n,k]
            require(pt.file_digest(binary)==hashes[arm] and source.read_bytes()==payload,"changed file")
            with source.open("rb") as inp,tempfile.TemporaryFile(dir=td) as out,tempfile.TemporaryFile(dir=td) as err:
                start=time.perf_counter_ns()
                child=sp.Popen(["./tag-set"],executable=binary,stdin=inp,stdout=out,stderr=err,cwd=td,
                               env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
                pid,code,stats=os.wait4(child.pid,0)
                elapsed=time.perf_counter_ns()-start
                child.returncode=os.waitstatus_to_exitcode(code)
                out.seek(0)
                err.seek(0)
                got=out.read()
                require(pid==child.pid and child.returncode==0 and got==want and not err.read(),"bad output")
            require(pt.file_digest(binary)==hashes[arm] and source.read_bytes()==payload,"changed file")
            require(elapsed>0 and stats.ru_maxrss>0,"invalid reading")
            writer.writerow([n,k,r,pos,arm,pt.digest(payload),pt.digest(got),hashes[arm],elapsed,stats.ru_maxrss])


def report(root):
    cases={key:(pt.digest(p),pt.digest(out)) for key,(p,out) in data(root)}
    variants=expected(root)
    readings={}
    with (root/"times.csv").open() as f:
        rows=csv.reader(f)
        require(next(rows)==FIELDS,"header")
        for row,scheduled in zip(rows,plan(cases),strict=True):
            n,k,r,slot,arm=scheduled
            require(len(row)==len(FIELDS) and row[:8]==[*map(str,scheduled),*cases[n,k],variants[arm]],"identity")
            values=tuple(map(int,row[8:]))
            require(min(values)>0 and (n,k,r,arm) not in readings,"invalid observation")
            readings[n,k,r,arm]=values
    require(len(readings)==3060,"coverage")
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("size kind metric arm base new paired_delta low ratio high".split())
    for n,k in cases:
        for i,metric in enumerate(FIELDS[-2:]):
            base=[readings[n,k,r,"base"][i] for r in range(N)]
            for arm in ARMS[1:]:
                new=[readings[n,k,r,arm][i] for r in range(N)]
                pairs=list(zip(base,new,strict=True))
                w.writerow([n,k,metric,arm,median(base),median(new),median(b-a for a,b in pairs),
                            *interval([b/a for a,b in pairs],40)])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"run":run,"report":report}[sys.argv[1]](Path(sys.argv[2]).resolve())
