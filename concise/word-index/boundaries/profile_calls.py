"""Classify the interval from the EOF read through the first stdout write."""
import csv
import gzip
import os
from pathlib import Path
from random import Random
from statistics import median
import struct
import subprocess as sp
import sys
from paired import inputs, inventory, read, pt, require

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "records"
KEYS = ("01-short", "02-short", "08-short")
LABELS = ("original", "changed", "blind-a", "blind-b")
N = 128
HEADER = "round slot key workload release image input stdout enter eof send leave calibration calls".split()


def schedule():
    r = Random(87023)
    groups = [(key, name) for key in KEYS for name in LABELS]
    for i in range(-4, N):
        for j, (k, name) in enumerate(r.sample(groups, len(groups))):
            yield i, j, k, name


def identities(root):
    refs = inputs()
    cases = inventory(PRIOR)
    probes = read(root / "images.json")
    require(set(probes) == set(KEYS) and set(refs) == set(LABELS), "input or probe coverage")
    for key, meta in probes.items():
        case = cases[key]
        require((meta["original"], meta["host"], meta["release"]) ==
                (case["obj"], case["prebuilt_host_sha256"], case["exe"]), "release identity")
        require(meta["image"] != case["exe"] and meta["labels"] == sorted(set(meta["labels"])), "trace")
    return refs, probes


def collect(root, daily):
    refs, probes = identities(root)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(HEADER)
    for i, j, key, label in schedule():
        meta = probes[key]
        path = root / key
        image = path / "trace"
        case = refs[label][key]
        text = (daily / label / "input" / str(int(key[:2]))).read_bytes()
        expected = (daily / label / "answers" / key).read_bytes()
        require((pt.digest(text), pt.digest(expected)) == (case["input"], case["stdout"]), "input pins")
        require((pt.file_digest(image), pt.file_digest(path/"solver")) ==
                (meta["image"], meta["release"]), "images changed")
        proc = sp.run(["./trace"], cwd=path, input=text, capture_output=True, timeout=12,
                      start_new_session=True, env={"LC_ALL":"C", "PATH":"/usr/bin:/bin"})
        require(proc.returncode == 0 and proc.stdout == expected, "status or output")
        require(pt.file_digest(image) == meta["image"], "trace identity")
        enter, eof, send, leave, calib, length = struct.unpack_from("<6Q", proc.stderr)
        require(0 < length <= 128 and len(proc.stderr) == 48 + length*24, "incomplete events")
        calls = list(struct.iter_unpack("<3Q", proc.stderr[48:]))
        payload = " ".join(f"{op}/{a}/{b}" for op,a,b in calls)
        writer.writerow((i,j,key,label,meta["release"],meta["image"],pt.digest(text),
                         pt.digest(proc.stdout),enter,eof,send,leave,calib,payload))


def report(root):
    refs, probes = identities(root)
    samples = {}
    with gzip.open(root / "raw.csv.gz","rt") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == HEADER, "fields")
        for (i,j,key,label), row in zip(schedule(), reader, strict=True):
            case, meta = refs[label][key], probes[key]
            require(list(row.values())[:8] == [str(i),str(j),key,label,meta["release"],meta["image"],
                    case["input"],case["stdout"]] and len(row) == len(HEADER), "sample")
            enter, eof, send, leave, calib = [int(row[x]) for x in HEADER[8:13]]
            require(0 < enter <= eof <= send <= leave and calib > 0, "timeline")
            cursor = enter
            events = row["calls"].split()
            require(0 < len(events) <= 128, "event count")
            def include(phase, duration):
                if i >= 0:
                    samples.setdefault((key, label, phase), []).append(duration)
            include("00-total", send-eof)
            include("00-clock", calib/65)
            for step, item in enumerate(events, 1):
                op, a, b = map(int,item.split("/"))
                require(cursor <= a <= b <= leave and 0 < op <= len(meta["labels"]), "bad event")
                name = meta["labels"][op-1].removeprefix("mech_thin_")
                if a >= eof and cursor < send:
                    include(f"{step:02}-gap-to-{name}", min(a,send)-max(cursor,eof))
                if b >= eof and a <= send:
                    include(f"{step:02}-call-{name}", min(b,send)-max(a,eof))
                cursor = b
            require(eof <= cursor <= send, "last application call")
            include("99-publication",send-cursor)
    report = csv.writer(sys.stdout, lineterminator="\n")
    report.writerow("key case phase n median_ns mean_ns".split())
    for k,times in sorted(samples.items()):
        require(len(times) == N, "call path changed")
        report.writerow([*k, N, median(times),sum(times)/N])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"run":collect,"report":report}[sys.argv[1]](*(Path(a).resolve() for a in sys.argv[2:]))
