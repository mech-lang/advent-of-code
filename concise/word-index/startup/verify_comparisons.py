"""Verify direct host comparisons and the independent entry diagnostics."""
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
from statistics import median

from startup_replay import HERE, PREVIOUS, inventory, previous, replay, pt
from balanced_report import events, interval
from focus_study import script


def verify():
    original = previous.inventory(PREVIOUS)["cases"]["01-short"]
    selected = inventory(HERE)["cases"]["01-short"]
    previous.use_host_build()
    expected = {p["dataset"]: p["cases"]["01-short"] for _, p in replay.schedule(PREVIOUS)}
    root = HERE / "profile"
    code = script(1)
    protocol = {}
    exec(code, protocol)
    for arm_set, names in [
        ("A", ["base", "system", "size"]), ("B", ["base", "local"]),
        ("C", ["base", "scoped"]), ("D", ["base", "scoped"]),
    ]:
        folder = root / ("compare-" + arm_set)
        plans = json.loads((folder / "pilot.json").read_bytes())
        pt.require(set(plans) == set(expected), "missing input")
        print(arm_set)
        with gzip.open(folder / "samples.ndjson.gz", "rb") as raw:
            for dataset, plan in plans.items():
                pt.require(plan["rounds"] == 1024 and plan["warmups"] == 4 and plan["dataset"] == dataset, "visit")
                pt.require(plan["tools"]["protocol.py"] == pt.digest(code), "unexpected reader")
                pt.require(set(plan["cases"]) == set(names), "arm count")
                for name in names:
                    trial = plan["cases"][name]
                    build = trial["build"]
                    if name == "base":
                        pt.require(build == original, "stale control")
                    elif name == "scoped":
                        pt.require(build == selected, "stale release")
                    else:
                        pt.require(dict(original, exe=trial["exe"],
                            prebuilt_host_sha256=build["prebuilt_host_sha256"]) == build, "different program")
                        screen = root / (("first" if arm_set == "A" else "fourth") + ".csv.gz")
                        with gzip.open(screen, "rt") as records:
                            images = {r["image"] for r in csv.DictReader(records)
                                      if r["arm"] == name and r["day"] == "01-short"}
                        pt.require(images == {build["exe"]}, "stale exploratory build")
                    pt.require(build["exe"] == trial["exe"], "different binary")
                    for field in ("input", "stdout"):
                        pt.require(trial[field] == expected[dataset][field], "workload drift")
                n = 1028 * len(names) * 2
                data = protocol["verify_samples"](plan, events(raw, n, defaultdict(list)), pt.seal(plan))
                for w in pt.WINDOWS:
                    base = data["base", w]
                    for name in names[1:]:
                        pairs = list(zip(base, data[name, w], strict=True))
                        lo, mid, hi = interval([y/x for x, y in pairs], 8*(len(names)-1))
                        print(dataset, w, name, *(round(x, 6) for x in (lo, mid, hi)),
                              "delta_us", round(median(y-x for x, y in pairs)/1000, 3))
            pt.require(not raw.read(1), "extra data")


if __name__ == "__main__":
    verify()
