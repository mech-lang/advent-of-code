"""Recreate every paired CSV, then exercise rejection with altered copies in memory."""
import contextlib
import copy
import csv
import io
import json
from pathlib import Path
import tempfile

from evidence import check_digest, verify_checks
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
    sequence = ("initial", "first", "second", "graph")
    pt.require(set(RECORDED) == set(sequence), "missing series")
    for name in sequence:
        folder = paired / name
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            report(folder, blocks=(name == "graph"))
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

    graph = paired / "graph"
    recent = json.loads((graph / "plan.json").read_bytes())
    images = {k: c["build"] for k, c in recent["cases"].items() if c["lang"] == "Mech"}
    images["04-short"]["exe"] = images["05-short"]["exe"]
    expect_failure("reassigned summary-only checks",
                   lambda: pt.require(check_digest((graph / "checks.txt").read_bytes(), images) ==
                                      recent["checks"], "changed summary identity"))

    folder = paired / "second"
    plan = json.loads((folder / "plan.json").read_bytes())
    pin = RECORDED["second"][0]
    samples = list(map(json.loads, (folder / "samples.ndjson").read_text().splitlines()))
    for day in range(1, 13):
        case = plan["cases"][f"{day:02}-short"]
        pt.require(pt.file_digest(source(day)) == case["source"], "current Mech source changed")
    with tempfile.TemporaryDirectory() as tmp:
        copy_path = Path(tmp)
        for item in folder.iterdir():
            if item.name != "checks.txt":
                (copy_path / item.name).symlink_to(item)
        expect_failure("missing archive log", lambda: report(copy_path))
        (copy_path / "checks.txt").write_text("passed\n")
        expect_failure("replaced archive log", lambda: report(copy_path))
    checks = (folder / "checks.txt").read_bytes()
    builds = {k: c["build"] for k, c in plan["cases"].items() if c["lang"] == "Mech"}
    wrong = copy.deepcopy(builds)
    wrong["10-short"]["exe"] = builds["01-short"]["exe"]
    expect_failure("placeholder log", lambda: verify_checks(b"passed", builds))
    expect_failure("missing group", lambda: verify_checks(checks.split(b"\n", 1)[1], builds))
    expect_failure("duplicate group", lambda: verify_checks(checks + checks.splitlines(True)[-1], builds))
    expect_failure("wrong test executable", lambda: verify_checks(checks, wrong))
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
