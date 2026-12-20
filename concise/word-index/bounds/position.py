"""Descriptive across-visit diagnostics. These summaries never change the score."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys


def summarize(root):
    data = defaultdict(dict)
    fields = "mech_first_paired peer_first_paired".split()
    with (root / "by-visit.csv").open() as f:
        for r in csv.DictReader(f):
            k = tuple(r[col] for col in ("day", "window", "peer", "dataset"))
            visits = data[k]
            if r["visit"] in visits or any(int(r[s+"_n"]) != 128 for s in ("mech_first","peer_first")):
                raise ValueError("incomplete visit or repeated pair")
            visits[r["visit"]] = tuple(float(r[s]) for s in fields)
    if len(data) != 176 or any(len(v) != 8 for v in data.values()):
        raise ValueError("incomplete visit inventory")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("day window peer dataset visits higher_with_mech_first lower_with_mech_first equal median_gap_pp".split())
    for k in sorted(data, key=lambda k: (int(k[0]), *k[1:])):
        gaps = [(a-b)*100 for a,b in data[k].values()]
        out.writerow([*k,len(gaps),sum(g>0 for g in gaps),sum(g<0 for g in gaps),
                      sum(g==0 for g in gaps),median(gaps)])


if __name__ == "__main__":
    summarize(Path(__file__).resolve().parent)
