"""Diagnostic bracket around main for the index build and common-host build."""
import csv
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from time import perf_counter_ns

from host_replay import inventory, replay, pt
import main_cost as bracket

HERE = Path(__file__).resolve().parent
HOST_SOURCE = "86ce77d1f5770e3f38a011d54fa3a84060565ba3ef94f6855edc7be6f6c7c48a"
ORIGINAL_TIMED = "fbfaac221711fdad20bdbae26217a840f7e192fff3618512fd11f62ea97242a4"


def instrument(template, scratch):
    pt.require(pt.file_digest(template / "src/process.rs") == HOST_SOURCE, "wrong runtime")
    timer = runpy.run_path(str(replay.prior.HERE / "startup/build.py"))["timer"]
    host = bracket.host
    host.host = scratch / "template"
    shutil.copytree(template, host.host, ignore=shutil.ignore_patterns("target"))
    proc = host.host / "src/process.rs"
    proc.write_text(timer(proc.read_text()))
    return host.compile("small", scratch)


def objects():
    return {"old": replay.confirm(replay.HERE / "daily")["cases"][replay.M],
            "new": inventory(HERE)["cases"][replay.M]}


def collect(scratch, template, old_host, old_build, new_build, private):
    pt.require(scratch.is_relative_to("/private/tmp") and not scratch.exists(), "new scratch only")
    scratch.mkdir(mode=0o700)
    pt.require(pt.file_digest(old_host) == bracket.HOST, "wrong reference host")
    hosts = {"old": old_host.read_bytes(), "new": instrument(template, scratch)}
    code = objects()
    bracket.host.days = {"01": "small"}
    for arm, build in (("old", old_build), ("new", new_build)):
        wd = scratch / arm / replay.M
        wd.mkdir(parents=True)
        bracket.host.link("01", wd, hosts[arm], build)
        pt.require(pt.file_digest(wd / "app/program.o") == code[arm]["obj"], "object")
    pt.require(pt.file_digest(scratch / "old" / replay.M / "solver") == ORIGINAL_TIMED, "old executable")
    data = {}
    ids = bracket.cases()
    for label, meta in ids.items():
        folder = private / "daily" / label
        raw = (folder / "input/1").read_bytes()
        expected = (folder / "answers" / replay.M).read_bytes()
        pt.require(sha256(raw).hexdigest() == meta["input"] and
                   sha256(expected).hexdigest() == meta["stdout"], "changed workload")
        data[label] = raw, expected
    env = {"LC_ALL": "C", "PATH": "/usr/bin:/bin", "TMPDIR": ".", "HOME": "."}
    with (scratch / "inside.csv").open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(bracket.FIELDS)
        for r, label, i, arm in bracket.orders():
            wd = scratch / arm / replay.M
            image = pt.file_digest(wd / "solver")
            raw, expected = data[label]
            start = perf_counter_ns()
            p = subprocess.run(["./solver"], cwd=wd, env=env, input=raw, capture_output=True, check=True)
            elapsed = perf_counter_ns() - start
            t = int.from_bytes(p.stderr, "little")
            pt.require(len(p.stderr) == 8 and 0 < t < elapsed and p.stdout == expected, "run")
            writer.writerow((r, label, i, arm, code[arm]["obj"], sha256(hosts[arm]).hexdigest(),
                             image, ids[label]["input"], ids[label]["stdout"], t, elapsed))


def check(file):
    from statistics import median
    from balanced_report import interval
    builds, ids = objects(), bracket.cases()
    stamps = {"old": (bracket.HOST, ORIGINAL_TIMED)}
    samples = {k: {} for k in ids}
    with file.open() as f:
        rows = csv.DictReader(f)
        pt.require(rows.fieldnames == bracket.FIELDS, "header")
        for row, order in zip(rows, bracket.orders(), strict=True):
            r, label, i, arm = order
            pt.require([row[k] for k in bracket.FIELDS[:4]] == list(map(str, order)), "order")
            stamp = row["host"], row["image"]
            pt.require(stamps.setdefault(arm, stamp) == stamp, "changed image")
            pt.require(row["object"] == builds[arm]["obj"] and row["input"] == ids[label]["input"]
                       and row["answer"] == ids[label]["stdout"], "workload")
            ns = int(row["main_ns"])
            pt.require(0 < ns < int(row["process_ns"]), "time")
            if r >= 0:
                samples[label].setdefault(r, {})[arm] = ns
    pt.require(stamps["new"] != stamps["old"], "same version")
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("dataset pairs old_ns new_ns delta_ns low median high".split())
    for k in sorted(samples):
        rows = list(samples[k].values())
        pt.require(len(rows) == bracket.ROUNDS, "missing pairs")
        w.writerow((k, len(rows), median(t["old"] for t in rows), median(t["new"] for t in rows),
                    median(t["new"] - t["old"] for t in rows),
                    *interval([t["new"] / t["old"] for t in rows], len(ids))))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        check(Path(sys.argv[1]))
    else:
        collect(*(Path(s).resolve() for s in sys.argv[1:]))
