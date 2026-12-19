"""Recompute the two exploratory loader screens from the retained records."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import median
import sys

from balanced_report import events, interval
from balanced_study import pt
from focus_study import script


def check(folder):
    plans = json.loads((folder / "pilot.json").read_bytes())
    code = script(1)
    evaluator = {}
    exec(code, evaluator)
    pt.require(set(plans) == {"original", "changed", "blind-a", "blind-b"}, "missing input")
    with gzip.open(folder / "samples.ndjson.gz", "rb") as f:
        for dataset, plan in plans.items():
            variants = list(plan["cases"])
            pt.require(plan["dataset"] == dataset and plan["tools"]["protocol.py"] == pt.digest(code),
                       "changed protocol")
            pt.require(variants[0] == "base" and len(variants) == 3, "changed arms")
            n = (plan["rounds"] + plan["warmups"]) * len(variants) * 2
            bins = evaluator["verify_samples"](plan, events(f, n, defaultdict(list)), pt.seal(plan))
            for window in pt.WINDOWS:
                base = bins["base", window]
                result = [dataset, window, round(median(base) / 1000, 1)]
                for arm in variants[1:]:
                    candidate = bins[arm, window]
                    ratios = [y/x for x, y in zip(base, candidate, strict=True)]
                    result += [arm, *(round(x, 3) for x in interval(ratios, 16))]
                print(*result)
        pt.require(not f.read(1), "unexpected records")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
