"""Recreate every paired CSV, then exercise rejection with altered copies in memory."""
import contextlib
import copy
import csv
import io
import json

from parity import RECORDED, ROOT, pt, report, source


def expect_failure(label, callback):
    try:
        callback()
    except ValueError:
        print("rejected", label)
    else:
        raise ValueError("accepted " + label)


def audit():
    paired = ROOT / "concise/paired"
    pt.require(set(RECORDED) == {"initial", "first", "second"}, "missing series")
    for name in ("initial", "first", "second"):
        folder = paired / name
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            report(folder)
        pt.require(text.getvalue() == (folder / "comparisons.csv").read_text(), "changed CSV")
        rows = list(csv.DictReader(io.StringIO(text.getvalue())))
        pt.require(len(rows) == 44, "missing pairs")
        wins = resolved = 0
        for day in range(1, 13):
            for window in pt.WINDOWS:
                group = [r for r in rows if int(r["day"]) == day and r["window"] == window]
                pt.require(group and len({r["mech_ns"] for r in group}) == 1, "inconsistent time")
                wins += all(float(r["median_ratio"]) < 1 for r in group)
                resolved += all(float(r["high"]) < 1 for r in group)
        print(name, len(rows), "comparisons,", wins, "lower medians,", resolved, "upper bounds below 1")

    folder = paired / "second"
    plan = json.loads((folder / "plan.json").read_bytes())
    pin = RECORDED["second"][0]
    samples = list(map(json.loads, (folder / "samples.ndjson").read_text().splitlines()))
    for day in range(1, 13):
        case = plan["cases"][f"{day:02}-short"]
        pt.require(pt.file_digest(source(day)) == case["source"], "current Mech source changed")
    first = samples[0]
    verify = lambda rows: pt.verify_samples(plan, rows, pin)
    expect_failure("empty set", lambda: verify([]))
    expect_failure("missing last sample", lambda: verify(samples[:-1]))
    expect_failure("duplicate sample", lambda: verify([first, *samples]))
    for label, column, value in (
        ("zero time", 2, 0),
        ("different duration", 2, first[2] + 1),
        ("wrong output", 3, pt.digest(b"-1\n-2\n")),
        ("wrong solver", 1, samples[1][1]),
    ):
        row = first.copy()
        row[column] = value
        expect_failure(label, lambda: verify([row, *samples[1:]]))
    swapped = copy.deepcopy(plan)
    swapped["cases"]["01-short"]["exe"] = plan["cases"]["02-short"]["exe"]
    expect_failure("changed executable", lambda: pt.verify_samples(swapped, samples, pin))


if __name__ == "__main__":
    audit()
