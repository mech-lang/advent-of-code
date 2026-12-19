"""Compile identical programs with a single experimental emitter switch."""
import check
import csv
import os
import sys
import re
import subprocess as sp
import json
import runpy
from types import SimpleNamespace
from pathlib import Path
from contextlib import redirect_stdout
from paired import pt,require,read
from transfer_cases import examples,digest

HERE=Path(__file__).resolve().parent
ARMS=["stock","packed"]
KEY="08-short"
TAGS=("direct","tiers")
SELECT="MECH_TEST_LANE_PAIRS"


def describe(arm,name,obj,exe):
    ins=[s for s in sp.check_output(["/usr/bin/otool","-tv",obj],text=True).splitlines()
         if re.match("^[0-9a-f]{16}",s)]
    return [name,arm,pt.file_digest(obj),pt.file_digest(exe),len(ins),
            sum("[sp" in s for s in ins),sum("fsqrt" in s for s in ins),
            sum(bool(re.search(r"fsqrt(\.2d|\s+v\d+\.2d)",s)) for s in ins),
            obj.stat().st_size,exe.stat().st_size]


def select(arm):
    if arm=="stock":
        os.environ.pop(SELECT,None)
    elif arm=="packed":
        os.environ[SELECT]="1"
    else: raise ValueError(arm)


def build(root,workspace):
    compiler=root/"compiler"
    ref=read(HERE.parent/"records"/"builds.json")["cases"][KEY]
    seven=runpy.run_path(str(check.QUAL/"seven-days/check.py"))
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("name arm object exe instructions stack sqrt vector_sqrt obj_bytes exe_bytes".split())
    for arm in ARMS:
        select(arm)
        folder=root/arm
        folder.mkdir()
        with redirect_stdout(sys.stderr):
            meta=check.build(8,"short",SimpleNamespace(work=folder,mech=compiler,workspace=workspace))
        if arm=="stock":
            require(meta==ref,"control not reproduced")
        else:
            require(ref["obj"]!=meta["obj"] and dict(ref,exe=meta["exe"],obj=meta["obj"],
                        object_sha256=meta["obj"])==meta,"wrong application")
        exe=folder/KEY/"solver"
        obj=exe.parent/"solver.project"/"program.o"
        writer.writerow(describe(arm,KEY,obj,exe))
        sys.stdout.flush()
        with redirect_stdout(sys.stderr):
            seven["run"](exe,8,seven["password"],40)
        require(pt.file_digest(exe)==meta["exe"],"modified image")
        (folder/"builds.json").write_text(json.dumps(dict(compiler=pt.file_digest(compiler),
            variant=arm,cases={KEY:meta}),indent=2)+"\n")
        for tag in TAGS:
            source=HERE.parent/"cuts"/(tag+".mec")
            app=folder/tag
            sp.run([compiler,"build","--backend","cranelift","--host","thin","--keep-project",
                    "--offline","--profile","release","--workspace-root",workspace,"--config",
                    check.ROOT/"day-08/run.mcfg","--out",app,source],check=True,stdout=sys.stderr)
            obj=app.with_suffix(".project")/"program.o"
            code=read(obj.parent/"thin-bindings.json")["codegen"]
            require(code["backend"]=="cranelift" and code["object_sha256"]==pt.file_digest(obj),"transfer object")
            writer.writerow(describe(arm,tag,obj,app))
            image=pt.file_digest(app)
            with (folder/(tag+".csv")).open("w") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow("exe input expected output status stderr".split())
                for data,expected in examples():
                    p=sp.run([app],input=data,capture_output=True,timeout=5)
                    w.writerow([image,digest(data),digest(expected),digest(p.stdout),p.returncode,digest(p.stderr)])
                    require(p.returncode==0 and not p.stderr and p.stdout==expected,"transfer result")
                require(pt.file_digest(app)==image,"transfer image changed")


if __name__=="__main__":
    build(*(Path(p).resolve() for p in sys.argv[1:]))
