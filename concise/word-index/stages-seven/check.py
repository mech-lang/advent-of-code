"""Reproduce the call profile and verify all paired comparisons and image identities."""
from pathlib import Path
import csv
import json
import sys
import subprocess
from io import StringIO
from contextlib import redirect_stdout
from variants7 import ARMS,KEY
from paired import inputs,inventory,compare,pt,require,read
import probe

ROOT = Path(__file__).resolve().parent


def controls(root, daily):
    reference = inventory(ROOT.parent / "bounds")[KEY]
    controls = {}
    for arm in ARMS:
        path = root / arm / KEY
        data = read(path.parent/"builds.json")["cases"][KEY]
        exe = path/"solver"
        expect = dict(reference,exe=pt.file_digest(exe),prebuilt_host_sha256=pt.file_digest(path/"host.o"))
        require(data == expect and (arm=="base") == (data==reference),"image identity")
        require(pt.file_digest(path/"app/program.o")==reference["obj"],"changed object")
        record = controls[arm] = dict(build=data, outputs={})
        for label,images in inputs().items():
            item = images[KEY]
            text = (daily/label/"input/7").read_bytes()
            require(pt.digest(text)==item["input"],"input")
            res = subprocess.run([exe],input=text,capture_output=True,timeout=10,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            require(res.returncode==0 and not res.stderr and pt.digest(res.stdout)==item["stdout"],"answer")
            record["outputs"][label] = pt.digest(res.stdout)
    print(json.dumps(controls,indent=2))


def verify():
    for line in (ROOT/"PLAN.sha256").read_text().splitlines():
        h, file = line.split("  ",1)
        require(pt.file_digest(ROOT/file)==h,"changed pin")
    out = StringIO()
    with redirect_stdout(out):
        probe.times.report(ROOT)
    require(out.getvalue()==(ROOT/"summary.csv").read_text(),"profile")
    expected = inventory(ROOT.parent/"bounds")[KEY]
    records = read(ROOT/"controls.json")
    require(list(records)==ARMS,"roster")
    builds = {arm:record["build"] for arm,record in records.items()}
    require(builds["base"]==expected and len({b["exe"] for b in builds.values()})==len(ARMS),"control")
    for arm, build in builds.items():
        require(dict(expected,exe=build["exe"],prebuilt_host_sha256=build["prebuilt_host_sha256"])==build,"config")
        require(records[arm]["outputs"]=={k:v[KEY]["stdout"] for k,v in inputs().items()},"outputs")
    rows = list(compare(ROOT/"paired",7,builds))
    require(len(rows)==24,"count")
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("study input window arm base_us candidate_us delta_us low ratio high".split())
    writer.writerows(rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        controls(*(Path(a).resolve() for a in sys.argv[1:]))
    else:
        verify()
