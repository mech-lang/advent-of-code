"""Build the twelve entries, count their sources and run the independent examples."""
import argparse
import contextlib
import io
import hashlib
import json
from pathlib import Path
import runpy
import subprocess as sp
import sys
from urllib.parse import unquote, urlparse

from evidence import check_digest

ROOT = Path(__file__).resolve().parents[1]
QUAL = ROOT / "benchmarks/post-advent/qualification"
NAMES = "fast both fast fast fast graph part2 compact compact fast both fast".split()
REWRITTEN = {3, 4, 5, 6, 7, 9, 11, 12}


def source(day, variant="short"):
    stem = "short" if variant == "short" and day in REWRITTEN else NAMES[day-1]
    return ROOT / f"day-{day:02}" / (stem + ".mec")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def describe(data):
    return {"sha256": sha(data), "lines": sum(bool(s.strip()) for s in data.decode().splitlines())}


def build(day, variant, args):
    src = source(day, variant)
    cfg = src.with_name("run.mcfg")
    folder = args.work / f"{day:02}-{variant}"
    folder.mkdir()
    binary = folder / "solver"
    flags = ["build", "--backend", "cranelift", "--host", "thin", "--keep-project", "--offline"]
    sp.run([args.mech, *flags, "--workspace-root", args.workspace, "--config", cfg,
            "--out", binary, src], check=True, cwd=ROOT, stdout=sp.DEVNULL)
    project = folder / "solver.project"
    provenance = json.loads((project / "source-provenance.json").read_bytes())
    root, = provenance["roots"]
    if bytes(root["source_utf8_bytes"]) != src.read_bytes():
        raise ValueError(f"source mismatch for {src.name}")
    dependencies = {}
    for doc in provenance["dependencies"]:
        name = doc["canonical_uri"]
        data = bytes(doc["source_utf8_bytes"])
        if not name.startswith("mech:std/"):
            path = Path(unquote(urlparse(name).path)).resolve()
            name = str(path.relative_to(ROOT))
            if data != path.read_bytes() or variant == "short":
                raise ValueError(f"unexpected local dependency {name}")
        dependencies[name] = describe(data)
    codegen = json.loads((project / "thin-bindings.json").read_bytes())["codegen"]
    obj = sha((project / "program.o").read_bytes())
    if (codegen["backend"], codegen["object_sha256"], codegen["profile"]) != ("cranelift", obj, "standard"):
        raise ValueError(f"unexpected codegen for {src.name}")
    binary.chmod(0o555)
    meta = describe(src.read_bytes())
    if variant == "short" and not 20 <= meta["lines"] <= 40:
        raise ValueError(f"length outside target for {src}")
    print(folder.name, meta["lines"], "nonblank lines", flush=True)
    return dict(day=day, variant=variant, path=str(src.relative_to(ROOT)), loc=meta["lines"],
                source=meta["sha256"], dependencies=dependencies, config=sha(cfg.read_bytes()),
                flags=flags, obj=obj, exe=sha(binary.read_bytes()), **codegen)


def exercises(work):
    seven = runpy.run_path(str(QUAL / "seven-days/check.py"))
    for n, name in [(1, "inventory"), (1, "trials"), (2, "colors"), (5, "microwave"),
                    (6, "grid"), (7, "places"), (8, "password"), (10, "robots")]:
        seven["run"](work / f"{n:02}-short/solver", n, seven[name], 40)
    summaries = []
    for n, count in [(3, 71), (4, 116), (12, 32)]:
        run = sp.run([sys.executable, QUAL / "source-review/check.py", str(n),
                      work / f"{n:02}-short/solver"], check=True, stdout=sp.PIPE)
        if len(run.stdout.splitlines()) != count:
            raise ValueError(f"missing tests on day {n}")
        summaries.append(f"Day {n} passed {count} cases")
    for day, verifier in [("09", "verify-compact.py"), ("11", "verify-both.py")]:
        result = sp.run([sys.executable, ROOT / f"day-{day}" / verifier, work / f"{day}-short/solver"],
                        check=True, stdout=sp.PIPE, text=True)
        print(result.stdout, end="")
    print(*summaries, sep="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mech", "workspace", "work"):
        parser.add_argument("--" + name, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--compare", action="store_true", help="also build the local audited versions")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=False)
    compiler = sha(args.mech.read_bytes())
    cases = {}
    for day in range(1, 13):
        versions = ["short", "audit"] if args.compare and day in REWRITTEN else ["short"]
        for variant in versions:
            cases[f"{day:02}-{variant}"] = build(day, variant, args)
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exercises(args.work)
    print(output.getvalue(), end="")
    if compiler != sha(args.mech.read_bytes()):
        raise ValueError("compiler changed during run")
    for key, case in cases.items():
        if sha((args.work / key / "solver").read_bytes()) != case["exe"]:
            raise ValueError(f"binary changed during checks for {key}")
    headers = "".join(f"{key} {b['loc']} nonblank lines\n" for key, b in cases.items())
    log = (headers + output.getvalue()).encode()
    report = dict(compiler=compiler, cases=cases, checks=check_digest(log, cases))
    (args.work / "checks.txt").write_bytes(log)
    (args.work / "builds.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
