"""Measure time inside main. These separately linked images are never ranked."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
import subprocess
import sys

import replay
from balanced_report import interval
from balanced_study import pt

sys.path.insert(0, str(replay.prior.HERE / "dispatch"))
import host

HOST = "7848916065ecd9054d934de7311c98fd90969fc7bdaf2c1040edfefad23d0eeb"
OLD_IMAGE = "89a2ef0c37190511e4ba019d347efe3853cd83094b8d6fbe4b4a0b7ff742443e"
ROUNDS = 1024
FIELDS = "round dataset slot arm object host image input answer main_ns process_ns".split()


def cases():
    ids = {}
    for _, p in replay.prior.visits(replay.prior.HERE):
        ids[p["dataset"]] = p["cases"][replay.M]
    pt.require(len(ids) == 4, "wrong input inventory")
    return ids


def orders():
    rng = Random(3177102)
    datasets = sorted(cases())
    for r in range(-4, ROUNDS, 2):
        rng.shuffle(datasets)
        for dataset in datasets:
            arms = rng.sample(["old", "new"], 2)
            for j in range(2):
                for i, arm in enumerate(arms if not j else arms[::-1]):
                    yield r + j, dataset, i, arm


def objects():
    out = {"new": replay.confirm(replay.HERE / "daily")["cases"][replay.M]}
    out["old"] = next(iter(cases().values()))["build"]
    return out


def collect(work, old, new, instrumented, private):
    from time import perf_counter_ns
    pt.require(work.is_relative_to("/private/tmp") and not work.exists(), "need new scratch")
    work.mkdir(mode=0o700)
    host.days = {"01": "small"}
    obj = objects()
    pt.require(pt.file_digest(instrumented) == HOST, "wrong instrumented host")
    for arm, images in [("old", old), ("new", new)]:
        wd = work / arm / replay.M
        wd.mkdir(parents=True)
        host.link("01", wd, instrumented.read_bytes(), images)
        pt.require(pt.file_digest(wd / "app/program.o") == obj[arm]["obj"], "wrong application")
    pt.require(pt.file_digest(work / "old" / replay.M / "solver") == OLD_IMAGE, "unmatched relink")
    datasets = {}
    for label, data in cases().items():
        folder = private / "daily" / label
        raw = (folder / "input/1").read_bytes()
        answer = (folder / "answers" / replay.M).read_bytes()
        pt.require(sha256(raw).hexdigest() == data["input"] and
                   sha256(answer).hexdigest() == data["stdout"], "changed workload")
        datasets[label] = (data, raw, answer)
    env = {"LC_ALL": "C", "PATH": "/usr/bin:/bin", "TMPDIR": ".", "HOME": "."}
    with (work / "main.csv").open("x") as f:
        stream = csv.writer(f, lineterminator="\n")
        stream.writerow(FIELDS)
        for r, dataset, slot, arm in orders():
            folder = work / arm / replay.M
            image = pt.file_digest(folder / "solver")
            data, raw, answer = datasets[dataset]
            start = perf_counter_ns()
            p = subprocess.run(["./solver"], cwd=folder, env=env, input=raw, capture_output=True, check=True)
            elapsed = perf_counter_ns() - start
            cost = int.from_bytes(p.stderr, "little")
            pt.require(len(p.stderr) == 8 and 0 < cost < elapsed and p.stdout == answer, "bad execution")
            stream.writerow((r, dataset, slot, arm, obj[arm]["obj"], HOST, image,
                             data["input"], data["stdout"], cost, elapsed))


def summarize(raw):
    obj = objects()
    ids = cases()
    images = {"old": OLD_IMAGE}
    pairs = {k: {} for k in ids}
    with raw.open() as f:
        rows = csv.DictReader(f)
        pt.require(rows.fieldnames == FIELDS, "schema")
        for row, order in zip(rows, orders(), strict=True):
            r, dataset, slot, arm = order
            pt.require([row[k] for k in FIELDS[:4]] == list(map(str, order)), "order")
            pt.require(row["host"] == HOST and row["object"] == obj[arm]["obj"], "wrong code")
            pt.require(row["image"] == images.setdefault(arm, row["image"]), "different build")
            pt.require(row["input"] == ids[dataset]["input"] and
                       row["answer"] == ids[dataset]["stdout"], "workload")
            t = int(row["main_ns"])
            pt.require(0 < t < int(row["process_ns"]), "time")
            if r >= 0:
                pairs[dataset].setdefault(r, {})[arm] = t
    pt.require(len(set(images.values())) == 2, "identical builds")
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("dataset pairs old_ns new_ns delta_ns low median high".split())
    for dataset in sorted(ids):
        rows = list(pairs[dataset].values())
        pt.require(len(rows) == ROUNDS, "missing pairs")
        w.writerow((dataset, len(rows), median(v["old"] for v in rows), median(v["new"] for v in rows),
                    median(v["new"] - v["old"] for v in rows),
                    *interval([v["new"] / v["old"] for v in rows], len(ids))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--collect", nargs=4, type=Path, metavar=("OLD", "NEW", "HOST", "PRIVATE"))
    opts = parser.parse_args()
    if opts.collect:
        collect(opts.file.resolve(), *(v.resolve() for v in opts.collect))
    else:
        summarize(opts.file)
