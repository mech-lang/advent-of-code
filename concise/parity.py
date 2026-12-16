"""Pair the short programs with the retained independent submissions on each day."""
import argparse
from pathlib import Path
import json
from math import sqrt
import secrets
import shutil
from statistics import median

from evidence import verify_archive, verify_replay
from check import ROOT, QUAL, describe, source
from timing import TOOLS, pt, stage


RECORDED = {
    "frontier": (
        "b4c842e7cadcd39e1439b98e8fd588ccf9e6c3c23efe4ff8ada7ed56091188b9",
        "439ad8b58884d8c4307c10cd4078fd858a70e49bd99aec5957c9876f00f48c79",
    ),
    "graph": (
        "a0d4ef39dd0461af52488e645adc16dab10513027337aae9e1d477ebbe7a4ab7",
        "f17ffb3dde60f95714bdfcd85f495ad828a8be29c2ba68e4090ca99c2ed6611b",
    ),
    "first": (
        "d00e5051f45eebedfd435c83e43a1d9f88cd25869b1d3bc7c32df481aae982d9",
        "59fc675304d7c0043a9d0d42eaa39595677e60290d6d4cec4324485d353d4910",
    ),
    "initial": (
        "a3e415351ad1b15123b34f3c998e053f4f98782c7e80ff8328c250e793b74e6d",
        "b46246547fb7d2f9fa717776c58cdfaa1cbbd7592980b9e0d76ad41091cbacc3",
    ),
    "second": (
        "12f2af7e526ef2b7787032180425283a1ee871cb6e6e2f89d01db28d3e95cb91",
        "757a638268f6b97d4531ca875dacc0da3450dcdcc8469fdd5a6b831a37a1bf15",
    ),
}


def retained():
    original = json.loads((QUAL / "plan.json").read_bytes())
    peers = {name: c for name, c in original["cases"].items()
             if c["profile"] == pt.RETAINED and c["lang"] != "Mech"}
    pt.require(len(peers) == 22 and {c["day"] for c in peers.values()} == set(range(1, 13)),
               "incomplete retained cohort")
    return peers


def verify_oracles(plan, fixtures=None):
    """Bind every adapter to the published input and answer pair for its day."""
    golden = {}
    for line in (QUAL / "oracles.txt").read_text().splitlines():
        fields = line.split()
        if fields[0:1] == ["checked"] and fields[2] == "puzzle":
            _, day, _, raw, answer = fields
            pt.require(int(day) not in golden, "duplicate puzzle")
            golden[int(day)] = (raw, answer)
    pt.require(set(golden) == set(range(1, 13)), "missing puzzles")
    for name, case in plan["cases"].items():
        day = case["day"]
        canonical = plan["cases"][f"{day:02}-short"]
        pt.require((case["input"], canonical["stdout"]) == golden[day], name)
        adapter = case.get("adapter", "lines")
        if fixtures:
            data = (fixtures / "answers" / f"g{day:02}").read_text().splitlines()
            typed = [row.split(",") if "," in row else row for row in data]
            pt.require(pt.digest(pt.render(day, typed, adapter)) == case["stdout"], name)
        elif adapter == "lines":
            pt.require(case["stdout"] == canonical["stdout"], name)


def prepare(work, fixtures, rounds, seed=2026121601):
    stage(work, fixtures)
    path = work / "trial"
    plan = json.loads((path / "plan.json").read_bytes())
    plan["rounds"] = rounds
    plan["seed"] = seed
    plan["run_id"] = secrets.token_hex(16)
    for name, case in retained().items():
        d = case["day"]
        solver = fixtures / name / "solver"
        answer = fixtures / "answers" / name
        pt.require(pt.file_digest(solver) == case["exe"] and pt.file_digest(answer) == case["stdout"],
                   f"retained image or answer changed for {name}")
        pt.require(case["input"] == plan["cases"][f"{d:02}-short"]["input"], f"input changed for {name}")
        dest = path / name
        dest.mkdir()
        shutil.copyfile(solver, dest / "solver")
        (dest / "solver").chmod(0o555)
        shutil.copyfile(answer, path / "answers" / name)
        for alias in case["stdin_aliases"]:
            rel = Path(alias)
            pt.require(not rel.is_absolute() and ".." not in rel.parts, "invalid alias")
            (dest / rel).parent.mkdir(exist_ok=True, parents=True)
            (dest / rel).symlink_to("/dev/stdin")
        plan["cases"][name] = case
    verify_oracles(plan, fixtures)
    next(pt.schedule(plan))
    (path / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    (path / "pin").write_text(pt.seal(plan) + "\n")


def report(path, blocks=False):
    plan = json.loads((path / "plan.json").read_bytes())
    pin = (path / "pin").read_text().strip()
    # A copied archive retains its identity even outside the repository.
    name = next((n for n, (seal, _) in RECORDED.items() if seal == pin), None)
    if path.resolve().parent == ROOT / "concise/paired":
        pt.require(name == path.resolve().name, "unrecognized recorded plan")
    if name is not None:
        pt.require(RECORDED[name][1] == pt.file_digest(path / "samples.ndjson"), "changed sample stream")
        if name not in ("graph", "frontier"):
            verify_archive(path, "paired/" + name, plan["cases"])
    if name is None or name in ("graph", "frontier"):
        verify_replay(path, plan)
    peers = retained()
    for name, file in TOOLS.items():
        pt.require(plan["tools"][name] == pt.file_digest(file), f"tool changed: {name}")
    verify_oracles(plan)
    cases = plan["cases"]
    short = {f"{day:02}-short" for day in range(1, 13)}
    pt.require(set(cases) == short | set(peers), "wrong comparison set")
    for name, c in peers.items():
        pt.require(c == cases[name], f"changed peer {name}")
    for name in short:
        case = cases[name]
        d, b = case["day"], case["build"]
        src = source(d)
        saved = path / "sources" / src.relative_to(ROOT)
        actual = describe((saved if saved.is_file() else src).read_bytes())
        pt.require(name == f"{d:02}-short" and b["day"] == d and b["variant"] == "short" and
                   str(src.relative_to(ROOT)) == b["path"] and b["profile"] == case["profile"] == "standard"
                   and b["exe"] == case["exe"] and b["obj"] == b["object_sha256"] and b["backend"] == "cranelift"
                   and b["source"] == case["source"] == actual["sha256"] and 20 <= b["loc"] == actual["lines"] <= 40
                   and b["config"] == pt.file_digest(src.with_name("run.mcfg"))
                   and all(dep.startswith("mech:std/") for dep in b["dependencies"]), name)
        for peer in peers.values():
            if peer["day"] == d:
                pt.require(all(peer[f] == case[f] for f in ("input", "command", "env")), name)
                if peer["adapter"] == "lines":
                    pt.require(peer["stdout"] == case["stdout"], name)
    with (path / "samples.ndjson").open() as rows:
        obs = pt.verify_samples(plan, map(json.loads, rows), pin)
    columns = "day,window,loc,peer,mech_ns,peer_ns,median_ratio,low,paired_ratio,high"
    print(columns + (",block_low,block_paired,block_high" if blocks else ""))
    for name, c in sorted(peers.items()):
        d = c["day"]
        key = f"{d:02}-short"
        for w in pt.WINDOWS:
            a, b = obs[key, w], obs[name, w]
            ratios = [x/y for x, y in zip(a, b, strict=True)]
            limits = pt.interval(ratios, 2 * len(peers))
            if blocks:
                combined = [sqrt(x*y) for x, y in zip(ratios[::2], ratios[1::2], strict=True)]
                limits += pt.interval(combined, 2 * len(peers))
            print(d, w, cases[key]["build"]["loc"], c["key"], median(a), median(b),
                  median(a)/median(b), *limits, sep=",")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=lambda p: Path(p).resolve())
    parser.add_argument("--fixtures", type=lambda p: Path(p).resolve())
    parser.add_argument("--rounds", type=int, default=128)
    parser.add_argument("--seed", type=int, default=2026121601)
    parser.add_argument("--blocks", action="store_true", help="also group mirrored rounds")
    args = parser.parse_args()
    if args.fixtures:
        prepare(args.path, args.fixtures, args.rounds, args.seed)
    else:
        report(args.path, args.blocks)
