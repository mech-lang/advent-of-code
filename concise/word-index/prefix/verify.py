"""Check host-only relinks, archived controls, cases, order and raw observations."""
import csv
import sys
from signals import FAULTS, HERE, measure, programs
from paired import checks, inventory, pt, read, require

PRIOR = HERE.parent / "records"


def pins(path):
    for entry in path.read_text().splitlines():
        sha, name = entry.split("  ")
        require(pt.file_digest(path.parent / name) == sha, "file changed: " + name)


def public_cases(root):
    sources = dict(programs.sources())
    identities = {arm: read(root / (arm + ".json")) for arm in programs.ARMS}
    require(len(sources) == 14 and identities["base"] == read(PRIOR / "scanned.json"),
            "programs or control changed")
    images = read(root / "images.json")
    for arm, group in identities.items():
        require(all(info["host"] == images[arm]["02-short"]["host"] for info in group.values()),
                "signal host differs from streaming host")
    for name, control in identities["base"].items():
        image = identities["buffer"][name]
        require(control["source"] == programs.digest(sources[name].encode()) and
                dict(control, exe=image["exe"], host=image["host"]) == image,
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


def admit(root):
    cases = inventory(PRIOR)
    images = read(root / "images.json")
    keys = {f"{i:02}-short" for i in (1, 2, 3, 4, 5, 8, 11)}
    require(set(images) == {"base", "buffer"} and
            all(set(group) == keys for group in images.values()), "host coverage")
    for key in keys:
        prior, new = (images[a][key] for a in programs.ARMS)
        case = cases[key]
        require(prior["exe"] == case["exe"] and prior["host"] == case["prebuilt_host_sha256"]
                and prior["obj"] == new["obj"] == case["obj"], "control or application mismatch")
        require(new["host"] != prior["host"] and new["exe"] != prior["exe"], "missing candidate")
        cases[key] = dict(case, exe=new["exe"], prebuilt_host_sha256=new["host"])
    checks(root, cases)
    public_cases(root)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    pins(HERE / "plan.sha256")
    admit(HERE)
    measure.report(HERE)
