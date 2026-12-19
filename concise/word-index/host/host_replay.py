"""Reuse the complete pinned panel with the small host replaced for every user."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import replay
import day_one
from replay import pt, prior

REVISION = "38b929d6c65e6bde5f3302c3e591a8d6e6852946"
BUILD = "fa4a2333d346b035ee4a627231f13ef2c074fb6e2205bfc711c380294381ea36"
OLD = "6d8f88a49630eaeba810cb4b0ad5444a951ae41ba276280c5dfdae688d12b033"
NEW = "32096b4dc227d5daa11479223fc32378b53b3ca6c1b586127ed4f5a356d401bd"


def inventory(folder):
    pt.require(pt.file_digest(folder / "builds.json") == BUILD, "wrong candidate build")
    meta = prior.read(folder / "builds.json")
    replay.check_replay(folder, meta)
    before = replay.confirm(replay.HERE / "daily")["cases"]
    after = meta["cases"]
    pt.require(set(before) == set(after), "different programs")
    # Each production executable must agree with the actual earlier test image.
    with gzip.open(replay.HERE / "screen/loader.csv.gz", "rt") as f:
        images = {(r["day"], r["image"]) for r in csv.DictReader(f) if r["arm"] == "page"}
    pt.require(len(images) == 5, "wrong screen inventory")
    for k, old in before.items():
        new = after[k]
        if old["prebuilt_host_sha256"] == OLD:
            pt.require((k, new["exe"]) in images, "different test image")
            images.remove((k, new["exe"]))
            old = dict(old, exe=new["exe"], prebuilt_host_sha256=NEW)
        pt.require(old == new, "changed program object, source or flags")
    pt.require(not images, "missing host replacement")
    return meta


def use_host_build():
    # Reconstruct and validate the prior visits before configuring the new
    # inventory. The staging, collection, verification and scoring functions
    # use this same plan provider. None of their checks or timers change.
    original = replay.schedule(replay.HERE / "daily")

    def visits(folder):
        meta = inventory(folder)
        run = prior.read(folder / "id.json")
        uid = run["run"]
        pt.require(run["panel"] == "daily" and re.fullmatch("[0-9a-f]{32}", uid), "bad ID")
        old_ids = {p["run_id"] for _, p in prior.visits(prior.HERE)}
        old_ids.update(prior.read(replay.HERE / d / "id.json")["run"] for d in ("pairs", "daily"))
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
    use_host_build()
    if args.action == "stage":
        replay.stage("daily", folder, args.build, None, args.trial, args.private)
    elif args.action == "run":
        pt.require(folder.is_relative_to("/private/tmp"), "private scratch required")
        replay.collect(folder)
    elif args.action == "check":
        replay.report(folder)
    else:
        day_one.summarize(folder)
