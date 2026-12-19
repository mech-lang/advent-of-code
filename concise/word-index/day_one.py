"""Order-specific time and difference medians for Day 1 against the retained C entry."""
from contextlib import redirect_stdout
import csv
from statistics import median
import sys

import replay
from balanced_report import interval
from balanced_study import pt


def summarize(root):
    with redirect_stdout(sys.stderr):
        samples, _ = replay.observations(root)
    target = "01/ednl/c"
    with (root / "by-order.csv").open() as f:
        splits = {(r["dataset"], r["window"], r["order"]): r
                  for r in csv.DictReader(f) if r["peer"] == target}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("dataset window order n mech_ns c_ns delta_ns median low high group_low group_high individual grouped verdict".split())
    pt.require(len(splits) == 16, "incomplete Day 1 comparison")
    for key, row in splits.items():
        dataset, window, order = key
        a, b, flags = samples[dataset, 1, window, target]
        pts = [(x, y) for x, y, z in zip(a, b, flags, strict=True) if z == (order == "mech_first")]
        pt.require(len(pts) == 1024, "unbalanced split")
        ratios = [x / y for x, y in pts]
        raw = interval(ratios, 352)
        groups = interval([median(ratios[i:i+32]) for i in range(0, len(ratios), 32)], 352)
        for estimates, prefix in [(raw, ""), (groups, "group_")]:
            pt.require(list(estimates) == [float(row[prefix+f]) for f in ("low", "median", "high")],
                       "mismatched intervals")
        first = row["outcome"]
        second = row["group_outcome"]
        writer.writerow([*key, len(pts), median(x for x, _ in pts), median(y for _, y in pts),
                         median(x-y for x, y in pts), raw[1], raw[0], raw[2], groups[0], groups[2],
                         first, second, first if first == second else "open"])


if __name__ == "__main__":
    summarize(replay.HERE / "daily")
