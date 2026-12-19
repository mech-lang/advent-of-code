"""Reconstruct both timing studies from the saved binaries' identities and raw events."""
from collections import defaultdict
from contextlib import redirect_stdout
import csv
import gzip
import io
from pathlib import Path
from statistics import median
import sys

from signal_replay import FAULTS, HERE, measure, programs
from paired import (checks, compare, events, inputs, interval, inventory, pt, read,
                    require, script)

DAYS = (1, 2, 8)
FAMILY = len(DAYS) * 4 * 2 * 2
PRIOR = HERE.parent / "records"
FIELD = HERE.parent / "field"


def pins(path):
    for entry in path.read_text().splitlines():
        sha, name = entry.split("  ")
        require(pt.file_digest(path.parent / name) == sha, "file changed: " + name)


def public_cases(root):
    sources = dict(programs.sources())
    identities = {arm: read(root / (arm + ".json")) for arm in programs.ARMS}
    require(len(sources) == 14 and identities["scanned"] == read(PRIOR / "scanned.json"),
            "programs or control changed")
    compiler = read(root / "builds.json")["compiler"]
    for name, control in identities["scanned"].items():
        image = identities["terminal"][name]
        require(control["source"] == programs.digest(sources[name].encode()) and
                dict(control, compiler=compiler, exe=image["exe"], host=image["host"]) == image,
                "changed public application, imports or configuration")

    with (root / "cases.csv").open() as cases, (root / "faults.csv").open() as failures:
        results, faults = csv.reader(cases), csv.reader(failures)
        require(next(results) == "program arm exe case input exit stdout stderr".split(), "cases")
        require(next(faults) == "program arm exe fault exit stderr".split(), "faults")
        for arm, builds in identities.items():
            require(list(builds) == list(sources), "program set")
            for name, image in builds.items():
                ref = [name, arm, image["exe"]]
                samples = list(programs.checks(name))
                require(len(samples) == 200, "wrong signal sample count")
                for n, data, (status, out, err) in samples:
                    require(next(results, None) == ref + [str(n), pt.digest(data), str(status),
                            pt.digest(out), pt.digest(err)], "wrong signal, status or answer")
                for fault in FAULTS:
                    err = b"Broken pipe\n" if fault == "no-reader" else b"Bad file descriptor\n"
                    require(next(faults, None) == ref + [fault, "1", pt.digest(err)], "fault output")
        require(next(results, None) is None and next(faults, None) is None, "extra results")


def comparison(x, y):
    pairs = list(zip(x, y, strict=True))
    require(len(pairs) == 1024 and all(a > 0 and b > 0 for a,b in pairs), "paired values")
    return (median(x)/1000, median(y)/1000, median(b-a for a,b in pairs)/1000,
            *interval([b/a for a,b in pairs], FAMILY))


def paired_rows(folder, day, arms):
    # First verify all three arms against the original input pins, schedules,
    # binaries, warmups and oracle. The new report uses two different controls.
    require(len(list(compare(folder, day, arms))) == 16, "incomplete study")
    plans = read(folder / "pilot.json")
    ns = {}
    exec(script(day), ns)
    with gzip.open(folder / "samples.ndjson.gz", "rb") as raw:
        for label, plan in plans.items():
            count = 1028 * 3 * len(pt.WINDOWS)
            bins = ns["verify_samples"](plan, events(raw, count, defaultdict(list)), pt.seal(plan))
            for window in pt.WINDOWS:
                for control in ("base", "scanned"):
                    yield (day, label, window, control,
                           *comparison(bins[control, window], bins["terminal", window]))
        require(not raw.read(1), "unclaimed timings")


def admit():
    field, previous, current = (inventory(folder) for folder in (FIELD, PRIOR, HERE))
    checks(HERE, current)
    for key, old in previous.items():
        new = current[key]
        require(dict(old, exe=new["exe"], prebuilt_host_sha256=new["prebuilt_host_sha256"]) == new,
                "different application object or settings for " + key)
        require(field[key]["source"] == new["source"], "source changed since field run")
    require((HERE / "additional.txt").read_bytes() == (PRIOR / "additional.txt").read_bytes(),
            "generated checks")
    public_cases(HERE)
    return field, previous, current


def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    pins(HERE / "plan.sha256")
    field, previous, current = admit()
    with redirect_stdout(io.StringIO()) as out:
        measure.report(HERE)
    require(out.getvalue() == (HERE / "summary.csv").read_text(), "signal summary")
    rows = []
    for day in DAYS:
        key = f"{day:02}-short"
        builds = dict(base=field[key], scanned=previous[key], terminal=current[key])
        rows.extend(paired_rows(HERE / f"day-{day:02}", day, builds))
    require(len(rows) == FAMILY, "comparison count")
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("day case window control control_us terminal_us delta_us lower ratio upper".split())
    w.writerows(rows)


if __name__ == "__main__":
    main()
