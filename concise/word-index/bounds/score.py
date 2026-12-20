"""Account for both tests on every peer, input, window and order."""
from collections import Counter
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def checked(folder):
    table = {}
    with (folder / "by-order.csv").open() as source:
        for r in csv.DictReader(source):
            key = tuple(r[k] for k in ("day", "dataset", "peer", "window", "order"))
            decisions = []
            for prefix in ("", "group_"):
                lo, mid, hi = (float(r[prefix + field]) for field in ("low", "median", "high"))
                result = "win" if hi < 1 else "loss" if lo > 1 else "open"
                if not (0 < lo <= mid <= hi) or r[prefix + "outcome"] != result:
                    raise ValueError(f"inconsistent bounds on {key}")
                decisions.append(result)
            if key in table:
                raise ValueError("duplicate split")
            table[key] = (r, decisions[0] if decisions[0] == decisions[1] else "open")
    if len(table) != 352:
        raise ValueError("incomplete table")
    return table


def main():
    previous, current = checked(ROOT.parent / "renewal"), checked(ROOT)
    if previous.keys() != current.keys():
        raise ValueError("comparison inventory changed")
    counts = Counter((previous[k][1], row[1]) for k, row in current.items())
    print("old to new", sorted(counts.items()), file=sys.stderr)
    report = csv.writer(sys.stdout, lineterminator="\n")
    report.writerow("day dataset peer window order old new paired individual_high grouped_high".split())
    for key in sorted(current, key=lambda k: (int(k[0]), *k[1:])):
        r, verdict = current[key]
        old = previous[key][1]
        if old != "win" or verdict != "win":
            report.writerow([*key, old, verdict, r["median"], r["high"], r["group_high"]])


if __name__ == "__main__":
    main()
