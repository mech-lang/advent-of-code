"""Present the verified order intervals together with both absolute time medians."""
import csv
import math
from pathlib import Path
import sys

from score import checked

ROOT = Path(__file__).resolve().parent
DATA = {"original": "Original", "changed": "Changed", "blind-a": "A", "blind-b": "B"}


def timings(folder):
    orders = checked(folder)
    with (folder / "by-peer.csv").open() as stream:
        for r in csv.DictReader(stream):
            if int(r["rounds"]) != 16384:
                raise ValueError("short peer series")
            for order in ("mech_first", "peer_first"):
                key = r["day"], r["dataset"], r["peer"], r["window"], order
                row, outcome = orders.pop(key)
                a, b = [float(r[f"{order}_{k}_ns"])/1000 for k in ("mech","peer")]
                if not all(x > 0 and math.isfinite(x) for x in (a,b)):
                    raise ValueError("invalid median")
                if int(r[order+"_n"]) != 8192 or float(r[order+"_paired"]) != float(row["median"]):
                    raise ValueError("order mismatch")
                yield (*key, a, b, row["median"], row["low"], row["high"], row["group_low"],
                       row["group_median"], row["group_high"], outcome)
    if orders:
        raise ValueError("missing orders")


def show(folder, markdown):
    rows = sorted(timings(folder), key=lambda r: (int(r[0]), r[2], list(DATA).index(r[1]), r[4], r[3]))
    if not markdown:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow("day input peer window first mech_us peer_us ratio low high group_low group_ratio group_high decision".split())
        out.writerows(rows)
        return
    print("# Mech and each retained submission by launch order\n")
    print("Each row uses 8,192 pairs across all eight panels. Times are separate medians in microseconds. Ratios are medians of Mech time divided by "
          "the other program's time within each pair. Values below one favor Mech. The two upper bounds use individual "
          "pairs and groups of 32. Both must clear parity before rounding. Open means inconclusive. "
          "A and B are familiar inputs. The [CSV](timings.csv) includes both lower bounds.\n")
    last = None
    for day, data, peer, window, first, a, b, ratio, _, high, _, _, grouped, decision in rows:
        if day != last:
            print(f"\n## Day {day}\n")
            print("| Peer | Input | First | Window | Mech µs | Peer µs | Ratio | Upper | Group upper | Result |")
            print("|---|---|---|---|---:|---:|---:|---:|---:|---|")
            last = day
        label = "Mech" if first == "mech_first" else "Peer"
        print(f"| {peer} | {DATA[data]} | {label} | {window} | {a:.4f} | {b:.4f} | "
              f"{float(ratio):.6f} | {float(high):.6f} | {float(grouped):.6f} | {decision} |")


if __name__ == "__main__":
    show(ROOT, "--markdown" in sys.argv)
