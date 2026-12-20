"""Measure the incremental change in the wide-key path inside the same scheduled runs."""
from pathlib import Path
import sys,csv
from statistics import median
from extent import bench,ROOT,identities
from paired import interval,require
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO


def compare(label,kind,metric,a,b,family,writer):
    pairs=list(zip(a,b,strict=True))
    writer.writerow([label,kind,metric,median(a),median(b),median(y-x for x,y in pairs),
                     *interval([b/a for a,b in pairs],family)])


def main():
    identities(ROOT)
    out=StringIO()
    with redirect_stdout(out):
        bench.report(ROOT)
    require(out.getvalue()==(ROOT/"summary.csv").read_text(),"public data")
    data=defaultdict(list)
    with (ROOT/"times.csv").open() as f:
        for row in csv.DictReader(f):
            if int(row["round"])>=0:
                for metric in ("elapsed_ns","peak_bytes"):
                    data[row["size"],row["kind"],metric,row["arm"]].append(int(row[metric]))
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("size workload metric spare reserve delta low ratio high".split())
    for (n,k),_ in bench.data(ROOT):
        for metric in ("elapsed_ns","peak_bytes"):
            a,b=[data[str(n),k,metric,t] for t in ("spare","reserve")]
            require(len(a)==len(b)==bench.N,"pair count")
            compare(n,k,metric,a,b,20,writer)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    main()
