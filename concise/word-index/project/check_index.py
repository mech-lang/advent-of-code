"""Replay the block schedule, regenerate the inputs and summarize all variants."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
from statistics import median
import sys
from paired import interval, require

ARMS = {
    "screen": ("before","bits4","bits8","wide1","wide4","eight1","eight2","eight4"),
    "density": ("before","hybrid8","hybrid16","pairs8","pairs16"),
    "exact": ("before","project"),
}


def keys(n,kind):
    state = 10072919
    for i in range(n):
        state = (state*6364136223846793005+1) % (1<<64)
        high = state>>32
        yield (1<<63) + (high%2048, i%32, 0, high%512, (i//32)%2048, state>>62,
                         high%1024, high%(16 if i%2==0 else 2048))[kind]


def schedule(arms):
    for n in (256,513,1024,2048,8191,65535):
        for kind in range(8):
            size=len(set(keys(n,kind)))
            for r in range(-4,48):
                for j in range(len(arms)):
                    x = j if r%2==0 else len(arms)-1-j
                    yield (n,kind,r,arms[((r+4)//2+x)%len(arms)],120000//n,size)


def report(folder, study):
    samples=defaultdict(lambda:defaultdict(list))
    arms=ARMS[study]
    with gzip.open(folder / (study+".csv.gz"),"rt") as f:
        reader=csv.reader(f)
        require(next(reader)=="full kind length round arm repeats time_ns distinct".split(),"index fields")
        for (n,k,r,arm,loops,m),row in zip(schedule(arms),reader,strict=True):
            require(len(row)==8 and row[:6]==["true",str(k),str(n),str(r),arm,str(loops)]
                    and row[-1]==str(m) and int(row[6])>0,"invalid index sample")
            if r>=0:
                samples[n,k][arm].append(int(row[6])/loops)
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow("full n kind arm ns base_ns low paired high us".split())
    for (n,k), group in samples.items():
        a=group["before"]
        for arm in group:
            if arm=="before": continue
            b=group[arm]
            pairs=list(zip(a,b,strict=True))
            require(len(pairs)==48, "measurement count")
            estimates=interval([y/x for x,y in pairs],48*(len(arms)-1))
            w.writerow(["true",n,k,arm,round(median(b),1),round(median(a),1),
                        *(round(value,4) for value in estimates),round(median((y-x)/1e3 for x,y in pairs),3)])


if __name__ == "__main__":
    report(Path(sys.argv[1]),sys.argv[2])
