"""Validate the two-build Day 2 regression probe separately from the main replay."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import median

from host_replay import inventory, pt, replay
from balanced_report import events, interval
from focus_study import script

HERE = Path(__file__).resolve().parent
arms = {
    "base": replay.confirm(replay.HERE / "daily")["cases"]["02-short"],
    "page": inventory(HERE)["cases"]["02-short"]
}
code = script(2)
protocol = {}
exec(code, protocol)
plans = json.loads((HERE / "regression/pilot.json").read_bytes())
expected = {p["dataset"]: p["cases"]["02-short"] for _, p in replay.schedule(replay.HERE / "daily")}
pt.require(set(plans) == set(expected), "input inventory")
with gzip.open(HERE / "regression/samples.ndjson.gz", "rb") as stream:
    for name, p in plans.items():
        pt.require(p["rounds"] == 1024 and p["warmups"] == 4 and p["dataset"] == name, "schedule")
        pt.require(p["tools"]["protocol.py"] == pt.digest(code), "different protocol")
        pt.require(set(p["cases"]) == set(arms), "arm inventory")
        for arm, build in arms.items():
            entry = p["cases"][arm]
            pt.require(entry["build"] == build and entry["exe"] == build["exe"], "build")
            for key in ("input", "stdout"):
                pt.require(entry[key] == expected[name][key], "workload")
        data = protocol["verify_samples"](p, events(stream, 4112, defaultdict(list)), pt.seal(p))
        for window in pt.WINDOWS:
            old, new = data["base", window], data["page", window]
            ratios = [b/a for a, b in zip(old, new, strict=True)]
            print(name, window, round(median(old)/1000, 1), "page",
                  *(round(v, 3) for v in interval(ratios, 8)))
    pt.require(not stream.read(1), "extra records")
