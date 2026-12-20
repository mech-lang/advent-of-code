"""Replay the two-lane checks and every paired observation without private inputs."""
from contextlib import redirect_stdout
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
for directory in ("stages", "cuts", "joins", "dispatch/tools"):
    sys.path.insert(0, str(HERE.parent/directory))

from paired import compare, inventory, pt, read, require
from transfer_cases import examples, digest

spec = importlib.util.spec_from_file_location("pack_probes", HERE/"profile.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
PIN = "82ba37769e8f61184066f5e36d81b6d4489944b5146d432a7bcb3d13436a71c8"
KEY = probe.KEY
ARMS = probe.ARMS


def control(root):
    pin = root/"plan.sha256"
    require(pt.file_digest(pin) == PIN, "plan")
    for line in pin.read_text().splitlines():
        expected, path = line.split("  ")
        require(pt.file_digest(root/path) == expected, "changed " + path)
    ref = inventory(HERE.parent/"records")[KEY]
    builds = [read(root/arm/"builds.json") for arm in ARMS]
    require(builds[0]["compiler"] == builds[1]["compiler"], "compiler identity")
    cases = {}
    for arm, evidence in zip(ARMS, builds, strict=True):
        require(evidence["variant"] == arm and list(evidence["cases"]) == [KEY], "roster")
        case = evidence["cases"][KEY]
        require(dict(ref, exe=case["exe"], obj=case["obj"], object_sha256=case["obj"]) == case,
                "configuration, source, host or object mismatch")
        require((case["exe"] == ref["exe"]) == (case["obj"] == ref["obj"]) == (arm == "stock"),
                "control image or missing intervention")
        cases[arm] = case
    results = (root/"checks.txt").read_text().splitlines()
    for arm, row in zip(ARMS, results, strict=True):
        require(json.loads(row) == dict(day=8, check="password", count=40, exe=cases[arm]["exe"],
                seed=100349, ordered_sha256="b3d9a4bee74bf355b46fbb235d25d78d7b97f9ab7512352722bff3090221b8ce"),
                "generated input receipts")

    traces = read(root/"transfer/ids.json")
    private = read(root/"probes.json")
    require(list(traces) == list(private) == ARMS, "probe roster")
    with (root/"images.csv").open() as log:
        records = csv.DictReader(log)
        for arm in ARMS:
            observed = {}
            for tag in (KEY, "direct", "tiers"):
                image = next(records)
                require(image["name"] == tag and image["arm"] == arm, "object roster")
                require((int(image["vector_sqrt"]) > 0) == (arm == "packed"), "SIMD instruction")
                ids = private[arm] if tag == KEY else traces[arm]
                require(image["object"] == ids["app/program.o"] and image["exe"] == ids["solver"],
                        "probe build")
                require(ids["host.o"] == cases[arm]["prebuilt_host_sha256"], "host build")
                if tag == KEY:
                    require(image["object"] == cases[arm]["obj"] and image["exe"] == cases[arm]["exe"],
                            "application build")
                    continue
                observed[tag] = (image["object"], image["exe"])
                with (root/arm/(tag+".csv")).open() as receipt:
                    checks = csv.reader(receipt)
                    require(next(checks) == "exe input expected output status stderr".split(), "fields")
                    for row, (data, answer) in zip(checks, examples(), strict=True):
                        require(row == [image["exe"], digest(data), digest(answer), digest(answer), "0",
                                        digest(b"")], "transfer oracle")
            require(observed["direct"] == observed["tiers"], "unequal spellings")
        require(next(records, None) is None, "extra program")
    return {"base": cases["stock"], "packed": cases["packed"]}


def reproduce(folder, filename, report):
    sink = io.StringIO()
    with redirect_stdout(sink):
        report(folder)
    require(sink.getvalue().encode() == (folder/filename).read_bytes(), "different "+str(folder/filename))


def verify(root):
    if not __debug__:
        raise RuntimeError("assertions required")
    builds = control(root)
    reproduce(root/"transfer", "summary.csv", probe.transfer)
    reproduce(root, "summary.csv", probe.day.report)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    out.writerows(compare(root/"paired", 8, builds))


if __name__ == "__main__":
    verify(HERE)
