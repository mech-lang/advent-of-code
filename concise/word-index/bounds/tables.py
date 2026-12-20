"""Render all comparison counts and unresolved bounds from the verified order tables."""
from collections import Counter
from pathlib import Path
import csv
import sys

from score import checked

HERE = Path(__file__).resolve().parent


def rate(rows):
    return f"{sum(verdict == 'win' for _, verdict in rows)}/{len(rows)}"


def report():
    before = checked(HERE.parent / "renewal")
    now = checked(HERE)
    if now.keys() != before.keys():
        raise ValueError("changed set of comparisons")
    print("## Results by day\n")
    print("| Day | Retained peers | Launch | Resident | Both windows | Previous total |")
    print("|---:|---:|---:|---:|---:|---:|")
    for day in [*range(1, 13), None]:
        keys = [k for k in now if day is None or int(k[0]) == day]
        n = len({k[2] for k in keys})
        if len(keys) != 16 * n:
            raise ValueError("incomplete comparison set")
        row = [day or "All", n]
        for window in ("launch", "resident"):
            row.append(rate([now[k] for k in keys if k[3] == window]))
        row.extend(rate([table[k] for k in keys]) for table in (now, before))
        print("|", " | ".join(map(str, row)), "|")
    print("\n## All comparisons without a clear win\n")
    print("Ratios divide Mech time by peer time. The final two columns are simultaneous upper bounds. "
          "Both must be strictly below one before rounding. Input labels A and B denote the two formerly reserved inputs.\n")
    print("| Day | Input | Peer | Window | First | Previous | Now | Median | Individual upper | Grouped upper |")
    print("|---:|---|---|---|---|---|---|---:|---:|---:|")
    inputs = {"original":"Original", "changed":"Changed", "blind-a":"A", "blind-b":"B"}
    for k in sorted(now, key=lambda k: (int(k[0]), k[3], k[2], k[4], list(inputs).index(k[1]))):
        row, verdict = now[k]
        if verdict == "win":
            continue
        day, data, peer, window, order = k
        line = [day, inputs[data], peer, window, "Mech" if order == "mech_first" else "Peer",
                before[k][1], verdict]
        line.extend(f"{float(row[field]):.6f}" for field in ("median", "high", "group_high"))
        print("|", " | ".join(line), "|")
    print("\n## Original input against the closest retained peer\n")
    print("Times are separate medians in microseconds. The last column is the median of "
          "the paired ratios, which can differ from the ratio of medians. Both orders are included. "
          "The closest peer has the smallest time median for that day and window.\n")
    print("| Day | Window | Peer | Mech µs | Peer µs | Paired ratio |")
    print("|---:|---|---|---:|---:|---:|")
    with (HERE / "by-window.csv").open() as source:
        rows = [r for r in csv.DictReader(source) if r["dataset"] == "original"]
    if {(int(r["day"]), r["window"]) for r in rows} != {
        (d,w) for d in range(1,13) for w in ("launch", "resident")
    } or len(rows) != 24:
        raise ValueError("missing or repeated window")
    for r in rows:
        line = [r["day"], r["window"], r["peer"]]
        line.extend(f"{float(r[k])/1000:.3f}" for k in ("mech_ns", "peer_ns"))
        line.append(f"{float(r['paired']):.5f}×")
        print("|", " | ".join(line), "|")
    print("Decisions", Counter(v for _,v in now.values()), file=sys.stderr)


if __name__ == "__main__":
    report()
