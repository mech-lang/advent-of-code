"""Stage a same-compiler comparison on macOS, or validate a recorded comparison offline."""
import argparse
import json
from pathlib import Path
import shutil
from statistics import median
import subprocess as sp
import sys

from evidence import check_replay, verify_archive, verify_replay
from check import ROOT, QUAL, REWRITTEN, source, describe

sys.path.insert(0, str(QUAL))
import protocol as pt

ORIGINAL = "59ee72e2541e26dffd0a7bdf0ad0fc77b9307c942002e2331bfe71c444ed59b3"
TOOLS = {"collect.py": QUAL / "seven-days/confirmation/collect.py",
         "protocol.py": QUAL / "protocol.py", "reader.c": QUAL / "reader.c"}


def stage(work, fixtures):
    path = work / "trial"
    pt.require(path.is_relative_to("/private/tmp") and not path.is_relative_to(ROOT),
               "use a private scratch directory under /private/tmp outside the repository")
    builds = json.loads((work / "builds.json").read_bytes())
    recorded = ROOT / "concise/results/plan.json"
    if recorded.exists():
        prior = json.loads(recorded.read_bytes())["cases"]
        for key, current in builds["cases"].items():
            if current["variant"] == "audit":
                expected = prior[key]["build"]
                pt.require(all(current[k] == expected[k] for k in ("source", "dependencies", "config")),
                           f"audited files differ for {key}")
    path.mkdir(mode=0o700)
    (path / "checks.txt").write_bytes(check_replay(work, builds))
    (path / "answers").mkdir()
    (path / "input").mkdir()
    for name, src in TOOLS.items():
        shutil.copyfile(src, path / name)
    sp.run(["clang", "-dynamiclib", "-O3", "reader.c", "-o", "meter.dylib"], cwd=path, check=True)
    uuid = sp.check_output([sys.executable, "-B", "-c", "import collect; print(collect.shared_cache())"],
                           cwd=path, text=True).strip()
    cases = {}
    for day in range(1, 13):
        shutil.copyfile(fixtures / "input" / str(day), path / "input" / str(day))
    for name, build in builds["cases"].items():
        day = build["day"]
        folder = path / name
        folder.mkdir()
        shutil.copy(work / name / "solver", folder / "solver")
        shutil.copyfile(fixtures / "answers" / f"g{day:02}", path / "answers" / name)
        cases[name] = dict(day=day, key=name, profile=build["profile"], build=build, lang="Mech",
                           command=pt.COMMAND, env=pt.ENV, backend="native", stdin_aliases=[],
                           exe=build["exe"], source=build["source"],
                           input=pt.file_digest(path / "input" / str(day)),
                           stdout=pt.file_digest(path / "answers" / name))
    tools = {name: pt.file_digest(path / name) for name in [*TOOLS, "meter.dylib"]}
    plan = dict(protocol=pt.PROTOCOL, checks=builds["checks"], compiler=builds["compiler"], python=pt.file_digest(sys.executable),
                dyld_uuid=uuid, tools=tools, seed=2026121540, warmups=4, rounds=128, cases=cases)
    (path / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    (path / "pin").write_text(pt.seal(plan) + "\n")
    # The study sandbox permits reads only inside this staging directory under /private/tmp.
    quoted = json.dumps(str(path))
    (path / "case.sb").write_text(f"""(version 1)
(allow default)
(deny network*)
(deny file-write* (require-not (literal "/dev/null")))
(deny file-read* (subpath "/Users"))
(deny file-read-data (require-all (subpath "/private/tmp") (require-not (subpath {quoted}))))
""")


def report(path):
    plan = json.loads((path / "plan.json").read_bytes())
    if path.resolve() == ROOT / "concise/results" or pt.seal(plan) == ORIGINAL:
        pt.require(pt.seal(plan) == ORIGINAL, "changed recorded plan")
        pt.require(pt.file_digest(path / "samples.ndjson") ==
                   "20297814afdfad3248ad86ea4297be79f50fe5531cf1504bba3a106f8809e6c1",
                   "changed recorded sample stream")
        verify_archive(path, "results", plan["cases"])
    else:
        verify_replay(path, plan)
    for name, src in TOOLS.items():
        pt.require(pt.file_digest(src) == plan["tools"][name], f"changed tool {name}")
    keys = {f"{day:02}-short" for day in range(1, 13)}
    pt.require(set(plan["cases"]) in (keys, keys | {f"{d:02}-audit" for d in REWRITTEN}), "incomplete cases")
    pin = (path / "pin").read_text().strip()
    with (path / "samples.ndjson").open() as lines:
        ns = pt.verify_samples(plan, map(json.loads, lines), pin)
    print("day,variant,loc,launch_ms,resident_us")
    for key, case in sorted(plan["cases"].items()):
        day = case["day"]
        b = case["build"]
        pt.require(key == f"{day:02}-{b['variant']}" and b["day"] == day, key)
        pt.require(b["exe"] == case["exe"] and b["source"] == case["source"] and
                   b["obj"] == b["object_sha256"] and b["backend"] == "cranelift", key)
        short = plan["cases"][f"{day:02}-short"]
        pt.require(all(short[f] == case[f] for f in ("input", "stdout", "command", "env")), key)
        if b["variant"] == "short":
            src = source(day)
            # A source can evolve after a run. Check any archived copy against the sealed build.
            relative = src.relative_to(ROOT)
            snapshot = path / "sources" / relative
            measured = snapshot if snapshot.is_file() else src
            pt.require(str(relative) == b["path"] and
                       describe(measured.read_bytes()) == {"sha256": case["source"], "lines": b["loc"]}, key)
            pt.require(pt.file_digest(src.with_name("run.mcfg")) == b["config"], key)
            pt.require(all(dep.startswith("mech:std/") for dep in b["dependencies"]), key)
        launch = median(ns[key, "launch"]) / 1e6
        resident = median(ns[key, "resident"]) / 1e3
        print(f"{day},{b['variant']},{b['loc']},{launch:.7f},{resident:.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--fixtures", type=Path, help="stage this private input and answer directory")
    args = p.parse_args()
    if args.fixtures:
        stage(args.path.resolve(), args.fixtures.resolve())
    else:
        report(args.path)
