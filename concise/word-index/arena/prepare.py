"""Stage the independent public classifier under the existing diagnostic link adapter."""
from pathlib import Path
import json
import subprocess
import sys

from hashlib import sha256

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def stage(compiler, workspace, puzzles, root):
    build = root / "08-short"
    build.mkdir(parents=True)
    exe = build / "solver"
    source = puzzles / "concise/word-index/cuts/direct.mec"
    subprocess.run([compiler,"build","--offline","--keep-project","--workspace-root",workspace,
        "--config",puzzles/"day-08/run.mcfg","--out",exe,"--profile","release","--backend",
        "cranelift","--host","thin",source],check=True)
    project = build / "solver.project"
    meta = json.loads((project/"thin-bindings.json").read_bytes())["codegen"]
    obj = digest(project/"program.o")
    if obj != meta["object_sha256"] or meta["backend"] != "cranelift":
        raise ValueError("unexpected application object")
    info = dict(meta, obj=obj, exe=digest(exe))
    (root/"builds.json").write_text(json.dumps({"cases":{"08-short":info}}))

if __name__ == "__main__":
    stage(*(Path(p).resolve() for p in sys.argv[1:]))
