"""Check all Mech outputs against the prior study, without measuring speed."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "startup"))
import startup_replay as study


def digest(data):
    return sha256(data).hexdigest()


def plans():
    study.use_startup_build()
    result = {}
    for _, plan in study.replay.plans(study.HERE):
        name = plan["dataset"]
        cases = plan["cases"]
        if result.setdefault(name, cases) != cases:
            raise ValueError("manifest changed between visits")
    if set(result) != {"original", "changed", "blind-a", "blind-b"}:
        raise ValueError("incomplete panel")
    return result


def check(work, private, archive):
    builds = json.loads((archive / "builds.json").read_bytes())["cases"]
    if len(builds) != 12:
        raise ValueError("incomplete inventory")
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow("dataset key input expected output image".split())
    for dataset, cases in plans().items():
        for key, build in builds.items():
            original = cases[key]
            folder = work / key
            solver = folder / "solver"
            data = (private / dataset / "input" / str(build["day"])).read_bytes()
            expected = (private / dataset / "answers" / key).read_bytes()
            if (digest(data), digest(expected), build["source"], digest(solver.read_bytes())) != (
                original["input"], original["stdout"], original["source"], build["exe"]
            ):
                raise ValueError((dataset, key, "different input, answer, source or build"))
            proc = subprocess.run(["./solver"], cwd=folder, env=original["env"],
                                  input=data, capture_output=True, timeout=30, check=True)
            if proc.stderr or proc.stdout != expected or digest(solver.read_bytes()) != build["exe"]:
                raise ValueError((dataset, key, "answer or identity failure"))
            table.writerow([dataset, key, digest(data), digest(expected), digest(proc.stdout), build["exe"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("private", type=Path)
    p.add_argument("--scoped", action="store_true")
    args = p.parse_args()
    check(args.work.resolve(), args.private.resolve(), study.HERE if args.scoped else HERE)
