"""Reconstruct the same 34-program panel with a single new compiler."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "host"
sys.path.insert(0, str(PREVIOUS))
import host_replay as previous
from host_replay import day_one, replay, pt, prior

REVISION = "cac16c2ae4401cce88c5377a20296d68a60fa4a1"
BUILD = "8ec891452b7dd1e3e34c23fe5efb4db5abcac8b6895a4d6f530534200a82142a"
SMALL = "2c4a2dbff01a53af1034a9bc7285e288ab5e81ed4a6518c97054027670be96d0"


def inventory(folder):
    pt.require(pt.file_digest(folder / "builds.json") == BUILD, "different candidate build")
    meta = prior.read(folder / "builds.json")
    replay.check_replay(folder, meta)
    before = previous.inventory(PREVIOUS)["cases"]
    after = meta["cases"]
    pt.require(set(before) == set(after), "different program inventory")
    for key, old in before.items():
        new = after[key]
        pt.require((old["prebuilt_host_sha256"] == previous.NEW) ==
                   (new["prebuilt_host_sha256"] == SMALL), "different inline host cohort")
        pt.require(dict(old, exe=new["exe"], prebuilt_host_sha256=new["prebuilt_host_sha256"]) == new,
                   "application, Mech object or flags changed")
    return meta


def use_startup_build():
    previous.use_host_build()
    original = replay.schedule(PREVIOUS)
    old_ids = {p["run_id"] for _, p in prior.visits(prior.HERE)}
    old_ids.update(prior.read(replay.HERE / d / "id.json")["run"] for d in ("pairs", "daily", "host"))

    def visits(folder):
        meta = inventory(folder)
        run = prior.read(folder / "id.json")
        uid = run["run"]
        pt.require(run["panel"] == "daily" and re.fullmatch("[0-9a-f]{32}", uid), "bad ID")
        pt.require(uid not in old_ids, "reused ID")
        for name, plan in original:
            cases = dict(plan["cases"])
            for key, build in meta["cases"].items():
                cases[key] = dict(cases[key], build=build, exe=build["exe"])
            yield name, dict(plan, revision=REVISION, compiler=meta["compiler"], checks=meta["checks"],
                             cases=cases, run_id=uid)

    replay.plans = visits


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("stage", "run", "check", "day-one"))
    parser.add_argument("folder", type=Path)
    for option in ("build", "trial", "private"):
        parser.add_argument("--" + option, type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    use_startup_build()
    if args.action == "stage":
        replay.stage("daily", folder, args.build, None, args.trial, args.private)
    elif args.action == "run":
        pt.require(folder.is_relative_to("/private/tmp"), "private scratch required")
        replay.collect(folder)
    elif args.action == "check":
        replay.report(folder)
    else:
        day_one.summarize(folder)
